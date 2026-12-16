"""ACE Music v0.1.2 on a dedicated Colab session. Importing has no side effects."""
from pathlib import Path
import hashlib
import json
import math
import os
import platform
import re
import shutil
import socket
import subprocess as sp
import tarfile
import urllib.request
import uuid

RELEASE = "https://github.com/ACE-Music/ACE-Music-V1-Flash/releases/download/v0.1.2/acemusic-linux-x86_64.tar.gz"
PIN = "6e7826040cf6b85bb810f7f261d9a38a6b4dfa59ba76ff07538d1d09a931f714"
FORMATS = ("wav", "mp3", "flac")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def valid_text(x, limit):
    return isinstance(x, str) and 0 < len(x.strip()) <= limit and "\x00" not in x


def validate(job):
    require(type(job) is dict, "invalid_job")
    mode = job.get("mode")
    require(mode in ("generate", "cover", "retake"), "unknown_mode")
    allowed = {"mode", "format", "seed"}
    if mode == "retake":
        allowed.update(("song_id", "at"))
        require(isinstance(job.get("song_id"), str)
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,127}", job["song_id"]), "invalid_song")
        require(type(job.get("at")) in (int, float) and 0 < job["at"] < 600, "invalid_cut")
    else:
        allowed.update(("description", "duration", "lyrics", "abc"))
        require(valid_text(job.get("description"), 4000)
                and not job["description"].lstrip().startswith("-"), "invalid_description")
        if "lyrics" in job:
            require(valid_text(job["lyrics"], 16000), "invalid_lyrics")
        if "duration" in job:
            require(type(job["duration"]) is int and 1 <= job["duration"] <= 600, "invalid_duration")
        require(type(job.get("abc", False)) is bool, "invalid_abc")
        if mode == "cover":
            allowed.update(("source_sha256", "source_format"))
            require(job.get("source_format") in FORMATS
                    and isinstance(job.get("source_sha256"), str)
                    and re.fullmatch("[a-f0-9]{64}", job["source_sha256"]), "invalid_source")
    require(not set(job) - allowed, "unsupported_options")
    require(job.get("format", "flac") in FORMATS, "invalid_format")
    if "seed" in job:
        require(type(job["seed"]) is int and 0 <= job["seed"] < 2**32, "invalid_seed")
    return mode


def command(job, directory, *, original_seconds=None):
    mode = validate(job)
    output = directory / ("song." + job.get("format", "flac"))
    if mode == "retake":
        require(type(original_seconds) in (float, int) and math.isfinite(original_seconds)
                and job["at"] < original_seconds, "check_original_duration")
        args = ["retake", job["song_id"], "--at", str(job["at"])]
    else:
        args = ["run", job["description"]]
        if "lyrics" in job:
            args.extend(["--lyrics-file", str(directory / "lyrics.txt")])
        if "duration" in job:
            args.extend(["--duration", str(job["duration"])])
        if job.get("abc"):
            args.append("--abc")
        if mode == "cover":
            source = directory / ("source." + job["source_format"])
            require(not source.is_symlink() and source.is_file()
                    and sha(source) == job["source_sha256"], "source_mismatch")
            args.extend(["--cover", str(source)])
    if "seed" in job:
        args.extend(["--seed", str(job["seed"])])
    return [*args, "-o", str(output), "--json"]


def default_runtime_spec(specs):
    """Return the eligible standard T4 key. Authorization is handled by the host."""
    for spec in specs:
        key = spec.get("key") or {}
        if (spec.get("eligible") is True and key.get("variant") == "VARIANT_GPU"
                and key.get("accelerator") == "T4" and key.get("shape") == "SHAPE_STANDARD"):
            return dict(key)
    raise ValueError("standard_t4_unavailable")


def probe():
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "linux_x64_required")
    for name in ["uv", "ffprobe", "ffmpeg", "nvidia-smi"]:
        require(shutil.which(name), "missing_" + name)
    data = sp.check_output(["nvidia-smi", "--query-gpu=name,memory.free,compute_cap,driver_version",
                            "--format=csv,noheader,nounits"], text=True, timeout=20)
    gpu, free, capability, driver = map(str.strip, data.splitlines()[0].split(","))
    return dict(gpu=gpu, free_mib=int(free), capability=float(capability),
                driver=driver, disk_gib=shutil.disk_usage("/content").free >> 30)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Studio:
    def __init__(self, root, port):
        self.root = Path(root)
        require(re.fullmatch(r"/content/ace-[a-z0-9_-]{6,48}", str(self.root))
                and self.root.resolve() == self.root, "invalid_root")
        require(type(port) is int and 1024 <= port <= 65535, "invalid_port")
        self.port = port
        self.cli = self.root / "acemusic"
        self.models = self.root / "models"
        self.env = {k: v for k, v in os.environ.items() if k in (
            "PATH", "LD_LIBRARY_PATH", "LANG", "CUDA_VISIBLE_DEVICES", "CUDA_HOME",
            "NVIDIA_VISIBLE_DEVICES", "CUDA_PATH")}
        self.env.update(HOME=str(self.root), ACEMUSIC_HOST=f"http://127.0.0.1:{port}",
                        XDG_CACHE_HOME=str(self.root / "cache"))

    @classmethod
    def create(cls, *, authorized=False):
        require(authorized is True, "approval_required")
        hw = probe()
        # From v0.1.2 the LM runs FP16 below 8.0; vLLM 0.34.0 itself needs 7.5 (Turing, T4).
        require(hw["capability"] >= 7.5, "check_pre_turing_compatibility")
        require(hw["free_mib"] >= 14000 and hw["disk_gib"] >= 40, "resource_review")
        root = Path("/content/ace-" + uuid.uuid4().hex)
        root.mkdir(mode=0o700)
        return cls(root, free_port())

    def install(self):
        archive = self.root / "cli.tar.gz"
        with urllib.request.urlopen(RELEASE, timeout=90) as src:
            buf = src.read(6000000)
        require(hashlib.sha256(buf).hexdigest() == PIN, "release_checksum")
        archive.write_bytes(buf)
        with tarfile.open(archive) as bundle:
            member, = [m for m in bundle if m.isfile() and Path(m.name).name == "acemusic"]
            with self.cli.open("xb") as f:
                f.write(bundle.extractfile(member).read())
        self.cli.chmod(0o700)
        (self.root / "cli.sha256").write_text(sha(self.cli))
        return self.call("hardware", ["hardware", "--json"])["recommended"]

    def call(self, name, args):
        require(re.fullmatch("[a-z0-9-]{1,70}", name), "invalid_step")
        require(not self.cli.is_symlink() and sha(self.cli) == (self.root/"cli.sha256").read_text(), "cli_changed")
        log = self.root / (name + ".log")
        with log.open("w", encoding="utf-8") as stderr:
            proc = sp.run([str(self.cli), *args], cwd=self.root, env=self.env,
                          text=True, stdout=sp.PIPE, stderr=stderr)
        if proc.returncode:
            raise RuntimeError(f"{name}_exit_{proc.returncode}")
        if not proc.stdout.strip():
            return {}
        try:
            result = json.loads(proc.stdout)
        except json.JSONDecodeError:
            result = json.loads(proc.stdout.splitlines()[-1])
        return result

    def prepare(self, step):
        require(step in ("setup", "download"), "invalid_step")
        result = self.call(step, [step, "--source", "huggingface", "--models", str(self.models), "--json"])
        if step == "setup":
            require(result.get("ready") is True, "setup_incomplete")
        else:
            require(result.get("remaining_bytes") == 0 and result.get("bytes", 0) > 0,
                    "download_incomplete")
        return dict(step=step, status="OK")

    def start(self):
        with socket.socket() as test:
            require(test.connect_ex(("127.0.0.1", self.port)) != 0, "port_busy")
        self.call("start", ["service", "start", "--port", str(self.port), "--models",
                            str(self.models), "--out", str(self.root/"library"), "--json"])
        status = self.call("status", ["ps", "--json"])
        require(status.get("running") and status.get("readiness") == "ready"
                and status.get("host") == self.env["ACEMUSIC_HOST"], "service_not_ready")
        (self.root/"owned-service").write_text(str(self.port))
        return dict(status="STARTED", port=self.port)

    def cover_status(self, folder=None, *, authorized=False):
        args = ["sheetsage2", "--json"]
        if folder is not None:
            require(authorized is True, "approval_required")
            folder = Path(folder)
            require(folder.resolve() == folder and folder.is_relative_to("/content")
                    and all((folder / item).is_dir() for item in
                            ("SheetSage2", "MERT-v2-FullSong", ".venv")), "invalid_transcriber")
            args.append(str(folder))
        return self.call("sheetsage", args).get("ready") is True

    def original(self, song_id):
        validate(dict(mode="retake", song_id=song_id, at=1))
        info = self.call("original", ["show", song_id, "--json"])
        require(info.get("id") == song_id and info.get("status") == "complete"
                and info.get("uploaded") is False, "original_not_found")
        seconds = info.get("seconds")
        require(type(seconds) in (int, float) and 0 < seconds <= 620, "invalid_original")
        return seconds

    def stop(self):
        flag = self.root/"owned-service"
        require(flag.read_text() == str(self.port), "unknown_service")
        self.call("stop", ["service", "stop", "--json"])
        flag.unlink()
        return dict(status="STOPPED")

    def folder(self, job_id):
        require(re.fullmatch("[a-z0-9-]{6,48}", job_id), "invalid_job_id")
        folder = self.root / job_id
        require(folder.resolve() == folder, "invalid_folder")
        return folder

    def reserve(self, job_id):
        folder = self.folder(job_id)
        folder.mkdir(mode=0o700)
        return str(folder)

    def submit(self, job_id, job, *, authorized=False):
        require(authorized is True, "approval_required")
        mode = validate(job)
        folder = self.folder(job_id)
        require((self.root/"owned-service").read_text() == str(self.port), "service_not_owned")
        if mode == "cover":
            require(self.cover_status() and self.call("status", ["ps", "--json"]).get("sheetsage2")
                    is True, "transcriber_not_ready")
        duration = self.original(job["song_id"]) if mode == "retake" else None
        args = command(job, folder, original_seconds=duration)
        output = Path(args[-2])
        require(not output.exists() and not output.is_symlink(), "output_exists")
        with (folder/"submitted.json").open("x") as f:
            json.dump(job, f, ensure_ascii=False)
        if "lyrics" in job:
            with (folder/"lyrics.txt").open("x", encoding="utf-8") as f:
                f.write(job["lyrics"])
        result = self.call("render-" + job_id, args)
        (folder/"result.json").write_text(json.dumps(result))
        return self.receipt(job_id)

    def receipt(self, job_id):
        folder = self.folder(job_id)
        job = json.loads((folder/"submitted.json").read_text())
        validate(job)
        path = folder / ("song." + job.get("format", "flac"))
        require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 256*1024**2, "bad_file")
        duration = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path)], text=True, timeout=20))
        require(0 < duration <= 620, "bad_audio")
        sp.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                "-map", "0:a:0", "-f", "null", "-"], check=True, timeout=120, stderr=sp.DEVNULL)
        result = json.loads((folder/"result.json").read_text())
        return dict(state="RENDERED", job_id=job_id, ids=sorted(song_ids(result)),
                    path=str(path), seconds=duration, bytes=path.stat().st_size, sha256=sha(path))


def song_ids(data):
    if not isinstance(data, dict):
        return set()
    found = {v for k, v in data.items() if k in ("id", "song_id") and isinstance(v, str)
             and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,127}", v)}
    for k in ("song", "result"):
        found.update(song_ids(data.get(k)))
    return found
