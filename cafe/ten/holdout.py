"""Independent test of the frozen cup-height change. Exclude from the 100-scene comparison."""
from dataclasses import replace
import json
import numpy as np
from nine import run, fixtures
from . import runner as bench
from .film import record

# First twenty fresh cups, alternating both carriage directions. Never select by score.
def new_cases():
    samples = list(fixtures.CASES)
    old = {(s.x,s.y) for s in samples}
    selected = []
    for i,c in enumerate(fixtures.sample(seed=10102026),18):
        if c.kind=='coffee' and (c.x,c.y) not in old and len(selected)<20:
            samples[i] = replace(c,id='H%02d'%(len(selected)+1))
            selected.append(i)
    assert len(selected)==20
    return tuple(samples),selected


def audit(i,series):
    original, step = run.Guard.apply, bench.gpu.engine.advance
    samples = []
    impacts = {}
    height = fixtures.CASES[i].height
    def apply(self,t,raw,p,R,width,*args):
        goal = self.band()
        action,mode = original(self,t,raw,p,R,width,*args)
        samples.append([t,mode,round(float(self.h),3),round(float(p[2]),3),round(float(goal),3),
                        round(float(p[2]-goal),3)])
        return action,mode
    def contact(m,d):
        step(m,d)
        if 'rim_tick' in impacts:return
        obj = d.body('item')
        for c in d.contact[:d.ncon]:
            a,b = m.geom(c.geom1).name,m.geom(c.geom2).name
            if 'finger' in a:a,b=b,a
            if not a.startswith('wall') or 'finger' not in b:continue
            z = 1000.*np.dot(c.pos-obj.xpos,obj.xmat.reshape(3,3)[:,2])
            impacts.setdefault('wall_tick',bench.gpu.ticks+1)
            if z >= height-4:
                impacts['rim_tick'] = bench.gpu.ticks+1
                break
    run.Guard.apply,bench.gpu.engine.advance = apply, contact
    try:
        bench.attempt(i,'local',series)
    finally:
        run.Guard.apply,bench.gpu.engine.advance = original,step
    return dict(series=series,scene=fixtures.CASES[i].id,height=height,**impacts,samples=samples)

if __name__=='__main__':
    def paired_record(i,arm,path,stem,adaptive):
        return record(i,arm,path,stem,adaptive=stem.startswith('revised-'))
    bench.record=paired_record
    bench.gpu.wp.config.quiet=True
    bench.gpu.wp.init()
    bench.gpu.Moving.step=bench.gpu.gpu_step
    bench.gpu.engine.advance=bench.observe
    run.CASES, selected = new_cases()
    fixtures.CASES = run.CASES
    for i in selected:
        for series in ('prior','revised'):
            result = audit(i,series)
            (bench.path/f'audit-{series}-{i:03d}.json').write_text(json.dumps(result)+'\n')
