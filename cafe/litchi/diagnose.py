"""Local CPU sensitivity check on selected cup scenes. Excluded from all scores."""
import csv, json, sys
from pathlib import Path
from collections import Counter
import numpy as np
import mujoco
from nine import run
from moving.environment import Moving
prior=Moving.step
def change(self, action):
    if self.start_time is not None:
        self.sim.model._model.opt.solver=mujoco.mjtSolver.mjSOL_NEWTON
    return prior(self,action)
mode=sys.argv[1]
if mode=='newton':Moving.step=change
assert mode in ('newton','pgs')
samples=[]
original=run.Guard.apply
def measure(self,t,raw,p,R,width,*args):
    act,label=original(self,t,raw,p,R,width,*args)
    if self.xy is not None and self.state=='approach':
        xy=self.estimate(t)
        if xy is not None:
            gap=np.linalg.norm(xy+self.v*2-p[:2])
            samples.append([t,label,float(gap),float(p[2]-self.band()),float(width),float(act[6])])
    return act,label
run.Guard.apply=measure
dest=Path(sys.argv[2])
dest.mkdir(parents=True,exist_ok=True)
for i in [19,24,20,23]:
    samples.clear()
    result=run.trial(i,'local')
    details=dict(version=mujoco.__version__,solver=mode,outcome=result,alignment=list(samples))
    (dest/f'{mujoco.__version__}-{mode}-{i}.json').write_text(json.dumps(details)+'\n')
    print(i,result['grasp'],Counter(s[1] for s in samples),samples[-1:],flush=True)
