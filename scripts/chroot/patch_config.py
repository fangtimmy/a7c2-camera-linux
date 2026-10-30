#!/usr/bin/env python3
import importlib.util, struct, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts')); import config
REPO=config.REPO
sys.path.insert(0,str(REPO/'src'/'looks'))
import looktool
spec=importlib.util.spec_from_file_location('looktool.devicession', REPO/'src'/'looks'/'looktool'/'devicesession.py')
mod=importlib.util.module_from_spec(spec); sys.modules['looktool.devicession']=mod; spec.loader.exec_module(mod)
Camera=mod.Camera
def main():
    blob=(config.BUILD/'patch_config.so').read_bytes()
    with Camera() as cam:
        print('identity:',cam.identity,flush=True)
        for t in sorted(cam.core.NATIVE_PATHS):
            if cam.link.read('/tmp/jiritsu/'+t,True) is not None: raise SystemExit('existing '+t)
        cam.link.temp('libJit.so',blob)
        raw=None; deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            raw=cam.link.read('/tmp/jiritsu/a7c2.probe.result',True)
            if raw is not None: break
            time.sleep(.1)
        if raw is None: raise SystemExit('no result')
        print('result:',raw[:8],struct.unpack_from('<I q I',raw,8))
        cam.link.temp('a7c2.probe.result',remove=True)
        for t in ('libJit.so','a7c2.probe.result'):
            if cam.link.read('/tmp/jiritsu/'+t,True) is not None: raise SystemExit('cleanup '+t)
    print('patched; power cycle camera before starting XFCE')
if __name__=='__main__': raise SystemExit(main())
