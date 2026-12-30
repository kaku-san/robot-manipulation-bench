"""Record live frames and poses from the LitchiCore benchmark."""
from pathlib import Path
import gc, hashlib, io, json, os, sys, time
import numpy as np
from litchi import runner as gpu
from litchi.plan import blocks
from .film import record

path = Path('/records')
advance = gpu.engine.advance
poses = []


def observe(m, d):
    advance(m, d)
    if gpu.ticks % 5 == 4:
        obj = d.body('item')
        poses.append([d.time,*obj.xpos,*obj.xquat])


def attempt(i, arm, series):
    gpu.ticks = 0
    poses.clear()
    stem = f'{series}-{i:03d}-{arm}'
    print('START',stem,flush=True)
    start = time.perf_counter()
    result = record(i, arm, path, stem, adaptive=series!='replay')
    assert gpu.ticks == 25*result['steps'] == 5*len(poses)
    buf = io.BytesIO()
    np.savez_compressed(buf, pose=np.asarray(poses,dtype='<f8'))
    payload = buf.getvalue()
    (path/(stem+'.npz')).write_bytes(payload)
    result.update(physics_ticks=gpu.ticks,elapsed=round(time.perf_counter()-start,3),
                  renderer=os.environ['MUJOCO_GL'],pose_sha256=hashlib.sha256(payload).hexdigest())
    text = json.dumps(result,allow_nan=False)
    (path/(stem+'.json')).write_text(text+'\n')
    print('RESULT',text,flush=True)
    gc.collect()
    return result


if __name__=='__main__':
    gpu.wp.config.quiet = True
    gpu.wp.init()
    print(gpu.wp.get_device('cuda:0').name,gpu.mujoco.__version__,gpu.wp.__version__)
    gpu.Moving.step = gpu.gpu_step
    gpu.engine.advance = observe
    if sys.argv[1]=='probe':
        for i in (18,19):
            attempt(i,'local','probe')
    else:
        assert sys.argv[1:3]==['batch','scored']
        for b in map(int,sys.argv[3:]):
            results = []
            for i,arm in blocks()[b]:
                r = attempt(i,arm,'trial')
                results.append(r)
                if len(results)>2:
                    assert (r['initial'],r['image'])==(results[-3]['initial'],results[-3]['image'])
            assert sum(a['kind']=='bottle' for a in results)==5
            (path/f'scored-{b:02d}.json').write_text(json.dumps(results,allow_nan=False)+'\n')
            print('CHECKPOINT',b,flush=True)
            if b in (0,1,2,3):
                for i,arm in blocks()[b][:2]:
                    attempt(i,arm,'replay')
