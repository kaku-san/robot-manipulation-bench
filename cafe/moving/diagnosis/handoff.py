"""Compare the first change of Versal plans against briefly braking the arm.
Replay simulation only. No model calls or true object coordinates in the brake.
Run from the directory containing cafe.py and moving/ with PYTHONPATH=.
"""
from pathlib import Path
import os, csv, json
for v in ('NUMBA_DISABLE_JIT','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[v]='1'
import numpy as np
import mujoco
from concurrent.futures import ProcessPoolExecutor
from moving.environment import spawn
from moving.report import ITEMS
from benchmark.geometry import _tcp
from cafe import HEIGHT

ROOT=Path('moving/results')
OUT=Path(__file__).resolve().parent
def stale(start_hand_mm,live_hand_mm,first_translation,age_ticks):
    # Only use pose and command, with no object, goal or score.
    offset=start_hand_mm-live_hand_mm
    n=np.linalg.norm(offset)
    m=np.linalg.norm(first_translation)
    return bool(age_ticks>=10 and n>50 and m>1e-6 and offset@first_translation > 0.5*n*m)
def where(env):
    return np.r_[_tcp(env)[0],env.xyz()]*1000-[0,0,HEIGHT*1000,0,0,HEIGHT*1000]
def gap(p):
    return float(np.linalg.norm(p[:2]-p[3:5]))
def one(key):
    z=json.loads((ROOT/'inference.json').read_text())[key][1]
    a,b=z['step'],z['used']
    with np.load(ROOT/'commands.npz') as f:
        u=f[key+'_actions'];logged=f[key+'_trace'][:,4:10]
    out=dict(trial=key,photo_tick=a,swap_tick=b,age_ticks=b-a,age_seconds=(b-a)*.05,
             moved_while_waiting_mm=np.linalg.norm(logged[a-1,:3]-logged[b-1,:3]),
             closer_to_old_pose_after_half_s_mm=(np.linalg.norm(logged[b-1,:3]-logged[a-1,:3])
                                      -np.linalg.norm(logged[b+9,:3]-logged[a-1,:3])),
             original_gap_before_mm=gap(logged[b-1]),original_gap_after_mm=gap(logged[b+9]))
    for mode in ['base','brake']:
        env=spawn(list(ITEMS).index(key[2:]),False)
        try:
            poses=[]
            for j in range(b+10):
                cmd=u[j].copy()
                if j==b:
                    past=poses[a-1][:3]
                    live=poses[b-1][:3]
                    trigger=stale(past,live,cmd[:3],b-a)
                    if mode=='brake':out['brake_applied']=trigger
                    out[mode+'_gap_before_mm']=gap(poses[b-1])
                if j>=b and mode=='brake' and trigger:
                    cmd[:6]=0. # hold only the arm. The finger commands are unchanged.
                env.step(cmd);poses.append(where(env))
            out[mode+'_gap_after_mm']=gap(poses[-1])
            out[mode+'_pre_max_pos_diff_mm']=np.max(np.abs(poses[:b]-logged[:b]))
            if mode=='base':out['post_max_pos_diff_mm']=np.max(np.abs(poses[b:]-logged[b:b+10]))
        finally:env.close()
    assert abs(out['base_gap_before_mm']-out['brake_gap_before_mm'])<.001
    return {k:round(float(v),5) if isinstance(v,(float,np.floating)) else v for k,v in out.items()}
if __name__=='__main__':
    assert mujoco.__version__=='3.3.2'
    tasks=[k+'-'+c for k in 'EFGHIJLM' for c in ITEMS]
    with ProcessPoolExecutor(max_workers=3) as pool,(OUT/'handoffs.csv').open('w',newline='') as handle:
        for i,row in enumerate(pool.map(one,tasks)):
            if not i:
                w=csv.DictWriter(handle,fieldnames=list(row),lineterminator='\n')
                w.writeheader()
            w.writerow(row); handle.flush()
            print(row['trial'],row['brake_applied'],row['base_gap_after_mm'],row['brake_gap_after_mm'])
