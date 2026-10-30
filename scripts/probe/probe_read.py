#!/usr/bin/env python3
"""Read-only hardware probe for ILCE-7CM2 service mode.

Only Camera.read() is used: no camera writes, no memory dump, no settings save.
"""
import importlib.util
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

REPO = config.REPO
sys.path.insert(0, str(REPO / "src" / "looks"))

_spec = importlib.util.spec_from_file_location(
    "looktool.devicession", REPO / "src" / "looks" / "looktool" / "devicesession.py"
)
_module = importlib.util.module_from_spec(_spec)
sys.modules["looktool.devicession"] = _module
_spec.loader.exec_module(_module)
Camera = _module.Camera

FILES = [
    "/proc/version",
    "/proc/cmdline",
    "/proc/cpuinfo",
    "/proc/meminfo",
    "/proc/mounts",
    "/proc/partitions",
    "/proc/devices",
    "/proc/interrupts",
    "/proc/iomem",
    "/proc/self/status",
    "/proc/self/maps",
    "/proc/1/cmdline",
    "/proc/1/status",
    "/etc/os-release",
    "/etc/hostname",
    "/sys/firmware/devicetree/base/model",
    "/sys/firmware/devicetree/base/compatible",
    "/sys/firmware/devicetree/base/serial-number",
    "/sys/class/thermal/thermal_zone0/temp",
    "/sys/class/thermal/thermal_zone1/temp",
    "/sys/devices/system/cpu/online",
    "/sys/devices/system/cpu/possible",
    "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq",
    "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq",
    "/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_min_freq",
]


def safe_name(path: str) -> str:
    return path.strip("/").replace("/", "__") or "root"


def main() -> int:
    out = config.RESULTS / ("read-" + time.strftime("%Y%m%d-%H%M%S"))
    out.mkdir(parents=True, exist_ok=False)
    print("output:", out.resolve(), flush=True)

    with Camera() as cam:
        print("identity:", cam.identity, flush=True)
        print("--- read-only probe, no camera writes ---", flush=True)
        ok = miss = err = 0
        for path in FILES:
            try:
                data = cam.read(path, missing=True)
            except Exception as exc:
                err += 1
                print(f"ERROR {path}: {exc}", flush=True)
                (out / (safe_name(path) + ".error.txt")).write_text(str(exc), encoding="utf-8")
                continue
            if data is None:
                miss += 1
                print(f"MISS  {path}", flush=True)
                continue
            ok += 1
            (out / safe_name(path)).write_bytes(data)
            print(f"OK    {path}  {len(data)} bytes", flush=True)
        print(f"done: ok={ok} miss={miss} error={err}", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
