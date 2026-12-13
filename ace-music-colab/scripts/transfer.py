"""Private Colab file transfer. Credentials enter through a non-echoing prompt."""
import argparse
import base64
import getpass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

LIMIT = 256 * 1024 * 1024
CHUNK = 8 * 1024 * 1024
EXT = {"flac", "wav", "mp3"}
ROOT = r"/content/ace-[a-z0-9_-]{6,48}"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inspect_audio(path):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= LIMIT:
        raise ValueError("invalid_file")
    meta = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,channels,sample_rate:format=duration,format_name",
        "-of", "json", str(path.absolute())], timeout=25, stderr=subprocess.DEVNULL))
    streams = meta["streams"]
    fmt = meta["format"]
    seconds = float(fmt["duration"])
    if (len(streams) != 1 or streams[0]["codec_type"] != "audio"
            or fmt["format_name"] not in EXT or not 0 < seconds <= 620
            or not math.isfinite(seconds)):
        raise ValueError("unsupported_audio")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i",
                    str(path.absolute()), "-map", "0:a:0", "-f", "null", "-"],
                   check=True, timeout=100, stderr=subprocess.DEVNULL)
    return dict(sha256=digest(path), seconds=seconds, bytes=path.stat().st_size,
                format=fmt["format_name"], channels=streams[0]["channels"],
                rate=int(streams[0]["sample_rate"]))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("redirect_denied")


def connection(info):
    address = urllib.parse.urlsplit(info["url"])
    if (address.scheme != "https" or not (address.hostname or "").endswith(".r.colab.dev")
            or address.port not in (None, 443) or address.username is not None
            or address.query or address.fragment or address.path not in ("", "/")):
        raise ValueError("invalid_origin")
    client = urllib.request.build_opener(NoRedirect)
    def request(endpoint, data=None):
        req = urllib.request.Request("https://" + address.netloc + endpoint,
                                     method="GET" if data is None else "PUT")
        req.add_unredirected_header("X-Colab-Runtime-Proxy-Token", info["token"])
        if data is not None:
            req.add_header("Content-Type", "application/json")
            req.data = json.dumps(data).encode("ascii")
        return client.open(req, timeout=100)
    return request


def transfer(action, path, remote, expected, request, *, upload_approved=False):
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("invalid_checksum")
    if action == "put":
        if upload_approved is not True:
            raise ValueError("upload_approval_required")
        if not re.fullmatch(ROOT + r"/[a-z0-9-]{6,48}/source\.(flac|wav|mp3)", remote):
            raise ValueError("invalid_upload_path")
        meta = inspect_audio(path)
        if meta["seconds"] > 600:
            raise ValueError("source_too_long")
        if meta["sha256"] != expected or not remote.endswith("." + meta["format"]):
            raise ValueError("source_changed")
        size = meta["bytes"]
        with path.open("rb") as f:
            for index, offset in enumerate(range(0, size, CHUNK), 1):
                buf = f.read(min(CHUNK, size-offset))
                data = dict(type="file", format="base64", content=base64.b64encode(buf).decode("ascii"))
                if size > CHUNK:
                    data["chunk"] = -1 if offset + len(buf) == size else index
                with request("/api/contents" + remote, data) as res:
                    if res.status not in (200, 201):
                        raise ValueError("upload_failed")
        return dict(state="VERIFY_REMOTE", **meta)
    if action != "get" or not re.fullmatch(ROOT + r"/[a-z0-9-]{6,48}/song\.(wav|mp3|flac)", remote):
        raise ValueError("invalid_download_path")
    if path.exists() or path.is_symlink():
        raise FileExistsError("occupied")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / Path(remote).name
        with request("/files" + remote) as res, candidate.open("xb") as out:
            if res.status != 200:
                raise ValueError("bad_response")
            while block := res.read(1024 * 1024):
                if out.tell() + len(block) > LIMIT:
                    raise ValueError("too_large")
                out.write(block)
        if digest(candidate) != expected:
            raise ValueError("checksum_mismatch")
        meta = inspect_audio(candidate)
        if path.suffix.lower() != "." + meta["format"] or not remote.endswith("."+meta["format"]):
            raise ValueError("format_mismatch")
        if os.name == "nt":
            os.rename(candidate, path)  # Windows rejects a destination already in use.
        else:
            os.link(candidate, path)
    return dict(state="DELIVERED", **meta)


def main():
    p = argparse.ArgumentParser(description="ACE Music (https://acemusic.ai) - Colab audio transfer")
    p.add_argument("action", choices=["inspect", "get", "put"])
    p.add_argument("path", type=Path)
    p.add_argument("remote", nargs="?")
    p.add_argument("sha256", nargs="?")
    p.add_argument("--approved-upload", action="store_true")
    args = p.parse_args()
    if args.action == "put" and not args.approved_upload:
        raise ValueError("upload_approval_required")
    if args.action == "get" and not args.path.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("outside_workspace")
    if args.action == "inspect":
        print(json.dumps(inspect_audio(args.path)))
        return
    if not args.remote or not args.sha256 or not sys.stdin.isatty():
        raise ValueError("use_private_tty_and_checksum")
    data = json.loads(getpass.getpass("Colab connectionInfo (hidden): "))
    print(json.dumps(transfer(args.action, args.path, args.remote, args.sha256, connection(data),
                              upload_approved=args.approved_upload)))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        reason = "HTTP_" + str(exc.code) if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__
        if type(exc) is ValueError and re.fullmatch("[a-z_]+", str(exc)):
            reason = str(exc)
        print(json.dumps(dict(state="BLOCKED", reason=reason)))
        sys.exit(1)
