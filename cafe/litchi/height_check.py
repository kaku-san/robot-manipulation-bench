"""Post-hoc CPU check. Vary just cup height on C09 and C10. Never include in benchmark."""
import csv,sys
from dataclasses import replace
from pathlib import Path
import mujoco
from nine import run,fixtures
from moving.environment import Moving
from collections import Counter

step=Moving.step
def move(self, action):
    if self.start_time is not None:
        self.sim.model._model.opt.solver=mujoco.mjtSolver.mjSOL_NEWTON
    return step(self,action)

apply=run.Guard.apply
def measure(self,t,raw,p,R,width,*args):
    action,mode=apply(self,t,raw,p,R,width,*args)
    if mode=='fine_align':
        stats['fine']+=1
        stats['height']+=int(abs(p[2]-self.band())>4)
        stats['high']+=int(p[2]-self.band()>4)
    return action,mode

if __name__=='__main__':
    assert mujoco.__version__=='4.1.0'
    Moving.step=move
    run.Guard.apply=measure
    original=fixtures.CASES
    rows=[]
    for i in (19,20):
        for height in (87,89,90,91,93,95):
            stats=Counter()
            fixtures.CASES=original[:i]+(replace(original[i],height=height),)+original[i+1:]
            try:
                r=run.trial(i,'local')
            finally:
                fixtures.CASES=original
            rows.append(dict(scene=original[i].id,height_mm=height,grasp=r['grasp'],strict=r['strict'],
                             alignment_rejections=stats['fine'],vertical_rejections=stats['height'],
                             too_high=stats['high'],actions=r['actions']))
            print(original[i].id,height,r['grasp'],r['strict'],stats,flush=True)
    with Path(sys.argv[1]).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
