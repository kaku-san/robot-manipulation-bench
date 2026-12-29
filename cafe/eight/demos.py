"""Reconstruct training observations using the actual executed actions and grip effort."""
from pathlib import Path
import csv,hashlib,io,json,os,sys,zipfile
import numpy as np
from .scenes import CASES,spawn
from cafe import Score,HEIGHT
from force.servo import GripServo
from seven.guard import Fingers
from seven.race import measure_contact
from benchmark.geometry import _tcp,_camera
from scipy.spatial.transform import Rotation
from four.scenes import GOALS
from types import SimpleNamespace
from cafetest.direct import xyz_hand
from concurrent.futures import ProcessPoolExecutor
ROOT=Path('../work/eight')
def replay(key,idx,blob,render=False):
    assert idx<12
    with np.load(io.BytesIO(blob),allow_pickle=False) as z:
        a=z['actions'];r=json.loads(z['report'].item());trace=z['trace']
    assert r['final']['clean'] and CASES[idx].id==r['case']
    clear=next(e['step'] for e in r['events'] if e['event']=='clearance_verified')
    env=spawn(idx,render=render)
    try:
        servo=GripServo(env,Fingers(env.sim))
        score=Score(env);q=SimpleNamespace(env=env);obs=env.initial_obs
        state=[];target=[];images=[];peak=0;hit=False
        origin,basis,_=_camera(env.sim,"agentview")
        origin=origin.copy();basis=basis.copy()
        limits=np.asarray(env.robots[0].controller.output_max)
        def pack(p,R,g):
            return np.r_[basis.T@(p-origin),(basis.T@R).ravel(),g].astype(np.float32)
        changes=np.where(np.diff(a[:,6]>0))[0]+1
        wanted=set([0]+[max(0,int(j)-k)for j in changes for k in [0,4,12]])
        wanted.update(range(8,len(a)-9,26))
        for t,cmd in enumerate(a):
            if render and t in wanted and t+10<=len(a):
                d=env.view(obs)
                d.update({n:obs[n].copy() for n in ('robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')})
                d['frame']=t;images.append(d)
            p,R=_tcp(env);g=obs['robot0_gripper_qpos'];v=cmd[:6]*limits
            state.append(pack(p,R,np.clip((g[0]-g[1])/.08,0,1)))
            target.append(pack(p+v[:3],Rotation.from_rotvec(v[3:]).as_matrix()@R,float(cmd[6]<0)))
            servo.target=r['effort'][t][0]
            obs=env.step(cmd.copy())[0]
            score.check(t+1,cmd)
            if t>=clear:hit |= measure_contact(env,score)[1]>0
            actual=np.r_[xyz_hand(q)[0],(env.xyz()-[0,0,HEIGHT])*1000]
            peak=max(peak,float(np.max(abs(actual-trace[t,4:10]))))
        ok=bool(score.result()['clean'] and not hit and peak<10.)
        if ok and render:
            data={k:np.stack([im[k] for im in images]) for k in images[0]}
            np.savez_compressed(ROOT/'examples'/(key+'.npz'),**data,state=state,action=target,osc=a.astype('f'),text=GOALS[CASES[idx].kind])
        return dict(episode=key,scene=r['case'],kind=CASES[idx].kind,replayed=ok,clean=bool(score.result()["clean"]),retouch=bool(hit),max_mm=round(peak,6),steps=len(a),windows=len(images),finger_changes=len(changes))
    finally:env.close()
def task(v):
    k=v['run'];i=[case.id for case in CASES].index(v['scene'])
    blob=(Path('../work/seven')/k[0]/'runs'/('%02d.npz'%int(k[1:]))).read_bytes()
    return replay(k,i,blob,'--render' in sys.argv)
def main():
    rs=[r for r in csv.DictReader(open('seven/results/trials.csv')) if r['strict']=='1']
    (ROOT/'examples').mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=5)as pool:
        for rec in pool.map(task,rs[:3] if '--test' in sys.argv else rs): print(json.dumps(rec),flush=True)
if __name__=='__main__':main()
