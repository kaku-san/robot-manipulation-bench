"""Offline counterfactual on recorded control deltas. No model re-inference.
Run at the simulation project root with the benchmark Python environment.
"""
import os
os.environ['NUMBA_DISABLE_JIT']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['VECLIB_MAXIMUM_THREADS']='1'
from pathlib import Path
import json, numpy as np, sys, csv
from concurrent.futures import ProcessPoolExecutor
from moving.environment import spawn
from moving.report import NAMES,ITEMS
from benchmark.geometry import _tcp
from cafe import HEIGHT, Score
from four.scenes import CASES
import mujoco
root=Path("moving/results")
out=Path(__file__).resolve().parent
def replay(k,a,t,gate):
    i=list(ITEMS).index(k[2:])
    case=CASES[i]
    sim=spawn(i,False)
    score=Score(sim)
    finger=open_now=True
    edited=0
    actions=[];meta=[]
    first_tilt=first_spill=first_grasp=first_lift=first_hit=first_both_up=None
    first_change=None
    try:
        hand=lambda:(_tcp(sim)[0].copy()-[0.,0.,HEIGHT])*1000
        for j,row in enumerate(a):
            u=row.copy()
            if gate:
                # Oracle, diagnostic only. Delay new closing until the hand is close
                # and alongside the item. After that, preserve the recorded grip.
                if u[6]<=0:
                    open_now=True
                elif open_now:
                    offset=hand()-(sim.xyz()-[0.,0.,HEIGHT])*1000
                    if np.linalg.norm(offset[:2])<=30 and 0<=offset[2]<=case.height:
                        open_now=False
                    else:
                        u[6]=-1.
                        edited+=1
                        if first_change is None:first_change=j+1
            obs=sim.step(u)[0]
            score.check(j+1,u)
            coords=np.r_[hand(),(sim.xyz()-[0.,0.,HEIGHT])*1000]
            err=np.max(np.abs(coords-t[j,4:10]))
            tilt=float(np.rad2deg(np.arccos(np.clip(score.rotation()[2,2],-1,1))))
            model=sim.sim.model
            item=model.body_name2id("item")
            names=set()
            for c in sim.sim.data.contact[:sim.sim.data.ncon]:
                a1,b1=c.geom1,c.geom2
                if item not in (model.geom_bodyid[a1],model.geom_bodyid[b1]): continue
                other=b1 if model.geom_bodyid[a1]==item else a1
                names.add(model.geom_id2name(other) or '')
            fingers=sum(any("finger"+str(i) in n for n in names) for i in [1,2])
            if fingers>=1 and first_hit is None:first_hit=j+1
            if score.grasped and first_grasp is None:first_grasp=j+1
            if score.carried and first_lift is None:first_lift=j+1
            if score.tipped and first_tilt is None:first_tilt=j+1
            if score.lost and first_spill is None:first_spill=j+1
            if fingers==2 and coords[5]>25 and tilt<15 and first_both_up is None:first_both_up=j+1
            meta.append([*coords,tilt,fingers,err, len(score.lost), np.subtract(*obs["robot0_gripper_qpos"])*1000, u[6]])
            if score.dropped or score.stable>=10:break
        audit=np.array(meta)
        drift=np.flatnonzero(audit[:,8]>1)
        return dict(trial=k,mode='delay' if gate else 'as_recorded',first_edit=first_change,edits=edited,
                    touch=first_hit,both=first_grasp,lift=first_lift,tip=first_tilt,spill=first_spill,level_lift=first_both_up,
                    close=score.first_close,steps=len(meta),lost=len(score.lost),max_angle=round(score.tilt,2),
                    placed=score.result()['placed'],clean=score.result()['clean'],
                    first_diff_above_1mm=int(drift[0])+1 if len(drift) else None), audit
    finally:sim.close()

def run(k):
    with np.load(root/'commands.npz') as f:
        a=f[k+'_actions'];t=f[k+'_trace']
    ret=[replay(k,a,t,False)]
    if k[0]!='B':
        ret.append(replay(k,a,t,True))
    return ret
def main():
    assert mujoco.__version__=='3.3.2'
    keys=[x+'-'+c for x in 'BCDEFGHIJLM' for c in ITEMS]
    cache={}; rows=[]
    with ProcessPoolExecutor(max_workers=4) as p, (out/'replay.csv').open('w',newline='') as f:
        for z in p.map(run,keys):
            for row,trace in z:
                cache[row['trial']+'_'+row['mode']]=trace
                if not rows:
                    w=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n')
                    w.writeheader()
                w.writerow(row);f.flush();rows.append(row)
            print(z[0][0]['trial'],len(rows), flush=True)
    np.savez_compressed(out/'replay.npz',**cache)
if __name__=='__main__':main()
