#!/usr/bin/env python3
"""Start chroot/XFCE and keep the service session open.

The child process and mounts live while this process holds the service session.
Logs are read from /tmp/a7root/var/log every few seconds. Ctrl-C stops the
session (and likely the child); power-cycle the camera afterwards.
"""
import importlib.util
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import config

REPO = config.REPO
sys.path.insert(0, str(REPO / "src" / "looks"))
import looktool  # noqa: F401

_spec = importlib.util.spec_from_file_location(
    "looktool.devicession", REPO / "src" / "looks" / "looktool" / "devicesession.py"
)
_module = importlib.util.module_from_spec(_spec)
sys.modules["looktool.devicession"] = _module
_spec.loader.exec_module(_module)
Camera = _module.Camera

RESULT = "a7c2.probe.result"
WORKER = "libJit.so"
LOGS = [
    "a7c2-boot.log",
    "a7c2-started.txt",
    "a7c2-net.txt",
    "xvfb.log",
    "xfce.log",
    "x11vnc.log",
    "dbus.log",
    "xwin.txt",
    "xdpy.txt",
    "ps.txt",
    "xterm.txt",
    "xtest-marker.txt",
    "xwin2.txt",
    "xdpy2.txt",
    "ps2.txt",
    "xfce-term2.log",
    "xsetroot2.txt",
    "x11vnc2.log",
    "icewm.log",
]


def temp_read(session, name):
    return session.read("/tmp/jiritsu/" + name, True)


def parse_start(raw):
    if len(raw) != 24 or raw[:8] != b"A7CHR001":
        raise ValueError("bad chroot result")
    version, status, pid = struct.unpack_from("<I q I", raw, 8)
    if version != 1:
        raise ValueError("bad chroot version")
    return status, pid


def main() -> int:
    worker = sys.argv[1] if len(sys.argv) > 1 else "start_chroot"
    blob = (config.BUILD / (worker + ".so")).read_bytes()
    out = config.RESULTS / ("hold-" + time.strftime("%Y%m%d-%H%M%S"))
    out.mkdir(parents=True, exist_ok=False)
    print("output:", out.resolve(), flush=True)

    with Camera() as cam:
        print("identity:", cam.identity, flush=True)
        if cam.read("/etc/ld.so.preload", True):
            raise RuntimeError("existing /etc/ld.so.preload")
        for temp in sorted(cam.core.NATIVE_PATHS):
            if temp_read(cam.link, temp) is not None:
                raise RuntimeError("existing /tmp/jiritsu state: " + temp)

        cam.link.temp(WORKER, blob)
        raw = None
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            raw = temp_read(cam.link, RESULT)
            if raw is not None:
                break
            time.sleep(0.1)
        if raw is None:
            raise RuntimeError("no chroot result")
        status, pid = parse_start(raw)
        print("chroot status:", status, "child pid:", pid, flush=True)
        cam.link.temp(RESULT, remove=True)

        seen = {}
        print("holding service session; Ctrl-C or power-off to stop", flush=True)
        try:
            while True:
                for name in LOGS:
                    try:
                        data = cam.read("/tmp/a7root/var/log/" + name, missing=True)
                    except Exception as exc:
                        print(f"read {name}: {exc}", flush=True)
                        continue
                    if data is None:
                        continue
                    text = data.decode("utf-8", "replace")
                    if seen.get(name) != text:
                        seen[name] = text
                        (out / name).write_text(text, encoding="utf-8")
                        print(f"--- {name} ---", flush=True)
                        print("\n".join(text.splitlines()[-50:]), flush=True)
                time.sleep(3)
        except KeyboardInterrupt:
            print("stopping on Ctrl-C", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
