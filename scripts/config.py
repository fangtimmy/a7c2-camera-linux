"""Shared paths for the A7C2 read-only probe workspace.

Set A7C2_REPO only if you want to use an external research checkout.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The repository vendors the minimal looktool/camera_runtime/PMCA code under
# src/. Set A7C2_REPO only if you want to use an external research checkout.
REPO = Path(os.environ.get("A7C2_REPO", str(ROOT))).resolve()
BUILD = ROOT / "build"
RESULTS = ROOT / "results"
FIRMWARE = ROOT / "firmware"
