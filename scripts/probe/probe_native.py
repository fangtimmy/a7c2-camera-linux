#!/usr/bin/env python3
"""One-shot read-only hardware probe through a staged AArch64 worker.

Safety:
- Only writes /tmp/jiritsu/libJit.so and /tmp/jiritsu/a7c2.probe.result.
- The worker only opens/reads the compiled-in /proc and /sys paths.
- No firmware, settings, mount, memory or preload writes.
- Unknown/missing result stops without retry.
- Removes both temporary files and re-mounts the camera volumes afterwards.
"""
import hashlib
import importlib.util
import os
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

REPO = config.REPO
sys.path.insert(0, str(REPO / "src" / "looks"))

import looktool  # noqa: F401  (package context for the direct module load)

_spec = importlib.util.spec_from_file_location(
    "looktool.devicession", REPO / "src" / "looks" / "looktool" / "devicesession.py"
)
_module = importlib.util.module_from_spec(_spec)
sys.modules["looktool.devicession"] = _module
_spec.loader.exec_module(_module)
Camera = _module.Camera

BLOB = config.BUILD / "probe_hw.so"
RESULT = "a7c2.probe.result"
WORKER = "libJit.so"
MAGIC = b"A7HW0001"


def safe_name(path: str) -> str:
    return path.strip("/").replace("/", "__") or "root"


def temp_read(session, name: str):
    return session.read("/tmp/jiritsu/" + name, True)


def parse(raw: bytes):
    if len(raw) < 12 or raw[:8] != MAGIC:
        raise ValueError("unexpected result header")
    count = struct.unpack_from("<I", raw, 8)[0]
    if count > 256:
        raise ValueError("unexpected result count")
    at = 12
    rows = []
    for _ in range(count):
        if at + 16 > len(raw):
            raise ValueError("truncated result record")
        plen, dlen, status = struct.unpack_from("<IIq", raw, at)
        at += 16
        if plen > 1024 or at + plen + dlen > len(raw):
            raise ValueError("invalid result record length")
        path = raw[at : at + plen].decode("ascii", "replace")
        at += plen
        data = raw[at : at + dlen]
        at += dlen
        rows.append((path, status, data))
    if at != len(raw):
        raise ValueError("trailing result bytes")
    return rows


def restore_owner(path: Path):
    uid = os.environ.get("SUDO_UID")
    gid = os.environ.get("SUDO_GID")
    if not uid or not gid:
        return
    for item in [path, *path.rglob("*")]:
        try:
            os.chown(item, int(uid), int(gid))
        except OSError:
            pass


def remount_camera_volumes():
    try:
        listing = subprocess.run(["diskutil", "list"], capture_output=True, text=True, timeout=20).stdout
    except Exception as exc:
        print("diskutil list failed:", exc, flush=True)
        return
    targets = []
    for line in listing.splitlines():
        if "PMHOME" in line or "Untitled" in line:
            match = re.search(r"(disk\d+s\d+)", line)
            if match:
                targets.append(match.group(1))
    for disk in sorted(set(targets)):
        result = subprocess.run(["diskutil", "mount", "/dev/" + disk], capture_output=True, text=True, timeout=30)
        text = (result.stdout + result.stderr).strip()
        print(f"remount {disk}: {text or 'ok'}", flush=True)


def main() -> int:
    blob = BLOB.read_bytes()
    if len(blob) > 65536:
        raise SystemExit("worker exceeds staging limit")
    if blob[:4] != b"\x7fELF":
        raise SystemExit("worker is not an ELF")
    print("worker:", len(blob), "bytes", hashlib.sha256(blob).hexdigest(), flush=True)

    out = config.RESULTS / ("native-" + time.strftime("%Y%m%d-%H%M%S"))
    out.mkdir(parents=True, exist_ok=False)
    print("output:", out.resolve(), flush=True)

    try:
        with Camera() as cam:
            print("identity:", cam.identity, flush=True)

            # Refuse if any prior project temporary state or preload exists.
            if cam.read("/etc/ld.so.preload", True):
                raise RuntimeError("existing /etc/ld.so.preload; stopped before staging")
            for name in sorted(cam.core.NATIVE_PATHS):
                if temp_read(cam.link, name) is not None:
                    raise RuntimeError("existing /tmp/jiritsu state: " + name)

            print("--- staging one read-only worker, no firmware writes ---", flush=True)
            cam.link.temp(WORKER, blob)

            raw = None
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                raw = temp_read(cam.link, RESULT)
                if raw is not None:
                    break
                time.sleep(0.1)
            if raw is None:
                raise RuntimeError("no result file; stopped without retry")

            (out / "probe_hw.result").write_bytes(raw)
            rows = parse(raw)
            print(f"result: {len(raw)} bytes, {len(rows)} records", flush=True)

            ok = err = 0
            for path, status, data in rows:
                if status < 0:
                    err += 1
                    print(f"ERROR {path}: status {status}", flush=True)
                    (out / (safe_name(path) + ".error.txt")).write_text(f"status {status}\n", encoding="utf-8")
                    continue
                ok += 1
                (out / safe_name(path)).write_bytes(data)
                print(f"OK    {path}  {len(data)} bytes", flush=True)
            print(f"done: ok={ok} error={err}", flush=True)

            # Result is verified and saved. Clean our two temporary files.
            if temp_read(cam.link, WORKER) is not None:
                print("worker was not unlinked; removing it after verified result", flush=True)
                cam.link.temp(WORKER, remove=True)
            cam.link.temp(RESULT, remove=True)
            for name in (WORKER, RESULT):
                if temp_read(cam.link, name) is not None:
                    raise RuntimeError("temporary cleanup incomplete: " + name)
            print("temporary files cleaned", flush=True)
    finally:
        remount_camera_volumes()
        restore_owner(out)

    print("service session closed; no firmware/settings writes performed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
