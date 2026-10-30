#!/usr/bin/env python3
"""Read-only firmware dump from ILCE-7CM2 2.01.

Reads only regular files through the camera's Jiritsu file service. No
firmware, settings, calibration, mount, memory or preload writes. The camera
session is stopped and its volumes are re-mounted afterwards.

Keep the dumped binaries private: Sony firmware remains Sony's copyrighted
material. This script is for the owner's local analysis only.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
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

TARGETS = [
    ("cpapp-b.bin", "/cp/cpapp-b.bin", 18090880),
    ("im.elf", "/usr/bin/im.elf", None),
    ("libJiritsu.so", "/usr/lib/libJiritsu.so", None),
    ("appFw.so", "/usr/lib/appFw.so", 99960744),
]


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


def write_manifest(path: Path, manifest: dict):
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def restore_owner(path: Path):
    """When run via sudo, hand the output back to the invoking user."""
    uid = os.environ.get("SUDO_UID")
    gid = os.environ.get("SUDO_GID")
    if not uid or not gid:
        return
    for item in [path, *path.rglob("*")]:
        try:
            os.chown(item, int(uid), int(gid))
        except OSError:
            pass


def main() -> int:
    out = config.FIRMWARE / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema": "a7c2-firmware-dump/1",
        "camera": "ILCE-7CM2",
        "firmware": "2.01",
        "created": datetime.now(timezone.utc).isoformat(),
        "no_camera_writes": True,
        "files": [],
    }
    manifest_path = out / "manifest.json"
    write_manifest(manifest_path, manifest)
    print("output:", out.resolve(), flush=True)

    try:
        with Camera() as cam:
            print("identity:", cam.identity, flush=True)
            # A 100 MB service read needs more than the default 180 s budget.
            cam.link.backend.budget = 900

            # Jiritsu reads procfs by stat size and returns 0 bytes; kernel
            # and boot_id are captured by the native probe instead.
            manifest["note"] = (
                "Jiritsu returns 0 bytes for procfs; see results/SUMMARY-native.txt "
                "for kernel version and boot_id."
            )

            for name, path, expected in TARGETS:
                print(f"reading {path} ...", flush=True)
                started = time.monotonic()
                data = cam.read(path)
                elapsed = time.monotonic() - started
                digest = hashlib.sha256(data).hexdigest()
                (out / name).write_bytes(data)
                row = {
                    "name": name,
                    "camera_path": path,
                    "bytes": len(data),
                    "sha256": digest,
                    "expected_bytes": expected,
                    "elapsed_seconds": round(elapsed, 3),
                }
                manifest["files"].append(row)
                write_manifest(manifest_path, manifest)
                warning = ""
                if expected is not None and len(data) != expected:
                    warning = f"  WARNING expected {expected} bytes"
                print(f"saved {name}: {len(data)} bytes  {digest}  {elapsed:.1f}s{warning}", flush=True)

            print("dump complete", flush=True)
    except BaseException as exc:
        print("STOPPED:", exc, flush=True)
        print("Do not blindly retry. Keep the partial dump and unplug/replug the camera.", flush=True)
        raise
    finally:
        remount_camera_volumes()
        restore_owner(out)

    print("no camera writes performed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
