#!/usr/bin/env python3
"""Compile the read-only hardware worker for AArch64."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

sys.path.insert(0, str(config.REPO / "src" / "looks"))
from looktool import nativebuild

zig = os.environ.get("ZIG")
if not zig:
    try:
        import ziglang
        zig = str(Path(ziglang.__file__).parent / "zig")
    except ImportError:
        zig = shutil.which("zig")
if not zig or not Path(zig).exists():
    raise SystemExit("Zig not found. Install ziglang==0.13.0 or set ZIG.")

info = nativebuild.compile_worker(
    config.ROOT / "scripts" / "probe" / "probe_hw.c",
    config.ROOT / "scripts" / "probe" / "probe_hw.h",
    config.BUILD / "probe_hw.so",
    zig,
    fingerprints=False,
)
print(info)
print("output:", config.BUILD / "probe_hw.so")
