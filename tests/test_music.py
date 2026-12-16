import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

SKILL = Path(__file__).resolve().parents[1] / "ace-music-colab"
sys.path.insert(0, str(SKILL / "scripts"))
import colab_job as j
import transfer as t


class Response(io.BytesIO):
    status = 200


class Music(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.source = self.dir / "source.wav"
        with wave.open(str(self.source), "wb") as f:
            f.setparams((1, 2, 8000, 0, "NONE", "none"))
            f.writeframes(b"\x20\x01\xf0\xff" * 4000)
        self.sha = j.sha(self.source)
        self.path = "/content/ace-sample1/music-1/song.wav"
        self.job = dict(description="雨夜鋼琴", mode="generate", seed=0, duration=30)
        self.api = object.__new__(j.Studio)
        self.api.port = 22222
        self.api.root = self.dir
        self.api.models = self.dir / "models"

    def test_lyrics_are_data(self):
        args = j.command(dict(self.job, lyrics="晚安\n$(date)", abc=True), self.dir)
        self.assertIn("--lyrics-file", args)
        self.assertNotIn("$(date)", " ".join(args))
        self.assertIn("--abc", args)
        self.assertEqual(args[0:2], ["run", "雨夜鋼琴"])

    def test_cover(self):
        job = dict(self.job, mode="cover", source_format="wav", source_sha256=self.sha)
        args = j.command(job, self.dir)
        self.assertEqual(args[args.index("--cover")+1], str(self.source))
        self.source.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "source_mismatch"):
            j.command(job, self.dir)

    def test_retake(self):
        job = dict(mode="retake", song_id="music-21", at=8.5)
        args = j.command(job, self.dir, original_seconds=10)
        self.assertEqual(args[:4], ["retake", "music-21", "--at", "8.5"])
        for bad in [dict(at=10), dict(at=-1), dict(at=float("nan")), dict(lyrics="hi"),
                    dict(song_id="--help"), dict(end=9)]:
            with self.assertRaises(ValueError):
                j.command(job | bad, self.dir, original_seconds=10)
        with self.assertRaises(ValueError):
            j.command(job, self.dir)

    def test_mp3_and_flac(self):
        for fmt in ("flac", "mp3", "wav"):
            args = j.command(self.job | dict(format=fmt), self.dir)
            self.assertEqual(Path(args[-2]).name, "song." + fmt)

    def test_cover_preflight(self):
        d = Path(self.api.reserve("cover-1"))
        (self.dir / "owned-service").write_text("22222")
        job = dict(self.job, mode="cover", source_format="wav", source_sha256=self.sha)
        with patch.object(self.api, "call", return_value={"ready": False}) as call:
            with self.assertRaisesRegex(ValueError, "transcriber_not_ready"):
                self.api.submit("cover-1", job, authorized=True)
            self.assertEqual(call.call_count, 1)
            self.assertFalse((d/"submitted.json").exists())
        with self.assertRaisesRegex(ValueError, "approval_required"):
            self.api.cover_status("/content/other")

    def test_original_identity(self):
        info = dict(id="original", seconds=29.96, status="complete", uploaded=False)
        with patch.object(self.api, "call", return_value=info):
            self.assertEqual(self.api.original("original"), 29.96)
            with self.assertRaisesRegex(ValueError, "original_not_found"):
                self.api.original("orig")
            info["uploaded"] = True
            with self.assertRaisesRegex(ValueError, "original_not_found"):
                self.api.original("original")

    def test_prepare(self):
        with patch.object(self.api, "call", return_value={"ready":True}):
            self.assertEqual(self.api.prepare("setup")["status"], "OK")
            with self.assertRaisesRegex(ValueError, "download_incomplete"):
                self.api.prepare("download")
        with patch.object(self.api, "call", return_value={"remaining_bytes":0,"bytes":10554616846}):
            self.assertEqual(self.api.prepare("download")["status"], "OK")

    def test_cover_and_retake_submission(self):
        (self.dir / "owned-service").write_text("22222")
        def answer(name, args):
            if name == "sheetsage":
                return {"ready":True}
            if name == "status":
                return {"sheetsage2":True}
            if name == "original":
                return dict(id="original", seconds=29.96, status="complete", uploaded=False)
            return {"id":"new-song"}
        with patch.object(self.api, "call", side_effect=answer) as cli, patch.object(self.api, "receipt"):
            folder = Path(self.api.reserve("cover-2"))
            shutil.copyfile(self.source, folder/"source.wav")
            self.api.submit("cover-2", self.job | dict(mode="cover", source_format="wav",
                                                      source_sha256=self.sha), authorized=True)
            self.assertIn("--cover",cli.call_args.args[1])
            self.api.reserve("remake-2")
            self.api.submit("remake-2", dict(mode="retake", song_id="original", at=12), authorized=True)
            self.assertEqual(cli.call_args.args[1][:4],["retake","original","--at","12"])

    def test_setup_rejects_wrong_host(self):
        self.api.env = {"ACEMUSIC_HOST":"http://127.0.0.1:22222"}
        with patch.object(j.socket, "socket") as sock, patch.object(self.api, "call") as call:
            sock.return_value.__enter__.return_value.connect_ex.return_value = 1
            call.side_effect = [{}, dict(running=True, readiness="ready", host="wrong")]
            with self.assertRaisesRegex(ValueError, "service_not_ready"):
                self.api.start()
            self.assertFalse((self.dir/"owned-service").exists())

    def test_bounds(self):
        for bad in [dict(seed=True), dict(seed=-1), dict(duration=0), dict(duration=601),
                    dict(mode="train"), dict(description="--help"), dict(description=""),
                    dict(format="../bad"), dict(shell="pwd"), dict(duration="10")]:
            with self.assertRaises(ValueError):
                j.validate(self.job | bad)
        self.assertEqual("generate", j.validate(self.job | dict(duration=600)))

    def test_denied(self):
        with patch.object(j, "probe") as probe, patch.object(self.api, "call") as call:
            with self.assertRaisesRegex(ValueError, "approval_required"):
                j.Studio.create()
            with self.assertRaisesRegex(ValueError, "approval_required"):
                self.api.submit("music-1", self.job)
            probe.assert_not_called()
            call.assert_not_called()

    def test_select_standard_t4_by_default(self):
        shape = dict(variant="VARIANT_GPU", shape="SHAPE_STANDARD")
        options = [dict(key=shape | dict(accelerator=gpu), eligible=True)
                   for gpu in ("L4", "A100", "T4")]
        self.assertEqual(j.default_runtime_spec(options), options[-1]["key"])

    def test_no_implicit_accelerator_or_memory_upgrade(self):
        key = dict(accelerator="T4", variant="VARIANT_GPU", shape="SHAPE_STANDARD")
        options = [
            dict(key=key, eligible=False),
            dict(key=key),
            dict(key=key | dict(shape="SHAPE_HIGHMEM"), eligible=True),
            dict(key=key | dict(accelerator="L4"), eligible=True),
            dict(key=key | dict(accelerator="A100"), eligible=True),
        ]
        with self.assertRaisesRegex(ValueError, "standard_t4_unavailable"):
            j.default_runtime_spec(options)

    def test_turing_minimum(self):
        with patch.object(j, "probe", return_value=dict(capability=7.0, free_mib=16000, disk_gib=100)):
            with self.assertRaisesRegex(ValueError, "pre_turing"):
                j.Studio.create(authorized=True)
        t4 = dict(capability=7.5, free_mib=14913, disk_gib=235)
        with patch.object(j, "probe", return_value=t4), patch.object(j.Path, "mkdir") as mkdir:
            studio = j.Studio.create(authorized=True)
            mkdir.assert_called_once_with(mode=0o700)
            self.assertTrue(str(studio.root).startswith("/content/ace-"))

    def test_path_restrictions(self):
        with self.assertRaises(ValueError):
            self.api.reserve("../escape")
        with self.assertRaises(ValueError):
            t.connection(dict(url="https://example.org", token="invalid"))
        for bad in ["/etc/passwd", self.path.replace("music-1", "..")]:
            with self.assertRaises(ValueError):
                t.transfer("get", self.source, bad, self.sha, None)

    def test_upload_denial(self):
        def reject(*args):
            self.fail("network reached")
        with self.assertRaisesRegex(ValueError, "upload_approval_required"):
            t.transfer("put", self.source, self.path.replace("song.", "source."), self.sha, reject)

    def test_retry_guard_after_failure(self):
        self.api.reserve("job-01")
        (self.dir / "owned-service").write_text("22222")
        with patch.object(self.api, "call", side_effect=RuntimeError("interrupted")) as call:
            with self.assertRaises(RuntimeError):
                self.api.submit("job-01", self.job, authorized=True)
            with self.assertRaises(FileExistsError):
                self.api.submit("job-01", self.job, authorized=True)
            self.assertEqual(call.call_count, 1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools")
    def test_complete_and_resume(self):
        folder = Path(self.api.reserve("job-01"))
        (self.dir / "owned-service").write_text("22222")
        def fake(name, args):
            shutil.copyfile(self.source, args[-2])
            return {"song": {"id": "abcXYZ"}}
        with patch.object(self.api, "call", side_effect=fake) as call:
            receipt = self.api.submit("job-01", self.job | dict(format="wav"), authorized=True)
            self.assertEqual(self.api.receipt("job-01"), receipt)
            self.assertEqual(call.call_count, 1)
            self.assertEqual(receipt["ids"], ["abcXYZ"])
            self.assertEqual(receipt["sha256"], self.sha)
            (folder / "song.wav").write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "bad_file"):
                self.api.receipt("job-01")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools")
    def test_download_corruption_and_rollback(self):
        dest = self.dir / "result.wav"
        get = lambda path: Response(self.source.read_bytes())
        with self.assertRaisesRegex(ValueError, "checksum_mismatch"):
            t.transfer("get", dest, self.path, self.sha, lambda _: Response(b"wrong"))
        self.assertFalse(dest.exists())
        self.assertEqual(len(list(self.dir.iterdir())), 1)
        result = t.transfer("get", dest, self.path, self.sha, get)
        self.assertEqual(result["state"], "DELIVERED")
        with self.assertRaises(FileExistsError):
            t.transfer("get", dest, self.path, self.sha, get)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools")
    def test_upload_chunks(self):
        calls = []
        def put(path, data):
            calls.append(data["chunk"])
            return Response()
        with patch.object(t, "CHUNK", 8000):
            result = t.transfer("put", self.source, self.path.replace("song.", "source."), self.sha, put, upload_approved=True)
        self.assertEqual(calls, [1, 2, -1])
        self.assertEqual(result["state"], "VERIFY_REMOTE")


if __name__ == "__main__":
    unittest.main()
