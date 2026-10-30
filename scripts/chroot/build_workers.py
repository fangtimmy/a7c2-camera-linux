#!/usr/bin/env python3
"""Compile the AArch64 workers used by this project."""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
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

header = ROOT / "scripts" / "probe" / "probe_hw.h"
jobs = [
    ("probe_hw.so", ROOT / "scripts" / "probe" / "probe_hw.c"),
    ("xtest_chroot.so", HERE / "xtest_chroot.c"),
    ("start_chroot.so", HERE / "start_chroot.c"),
    ("patch_config.so", HERE / "patch_config.c"),
]
config.BUILD.mkdir(parents=True, exist_ok=True)
for name, source in jobs:
    out = config.BUILD / name
    info = nativebuild.compile_worker(source, header, out, zig, fingerprints=False)
    print(name, info)
print("build dir:", config.BUILD)
