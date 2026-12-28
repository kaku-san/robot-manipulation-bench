"""Separate release diagnostic, not a fresh policy run or benchmark score.

Replay Phase 2 A-B1 to the first actual opening. Check both the new location
gate and the effect of contact-based withdrawal IF that opening were allowed.
The location gate is deliberately bypassed for the second question only.
"""
import io, zipfile, json
from types import SimpleNamespace
from pathlib import Path
from argparse import ArgumentParser
import numpy as np
from cafe import Score,HEIGHT
from cafetest.direct import xyz_hand
from moving.environment import spawn
from tracking.report import table
from .guard import Guard,Fingers
from .compare import BASE, OUT
from .race import measure_contact

def probe(baseline,folder):
    with zipfile.ZipFile(baseline/'runs.zip') as z, np.load(io.BytesIO(z.read('runs/02.npz')),allow_pickle=False) as f:
        r=json.loads(f['report'].item())
        assert (r['code'],r['case'])==('A','B1')
        t,x,u,mode=f['trace'],f['aux'],f['actions'],f['mode']
        seq=json.loads(f['decisions'].item())
        release=next(e['step']-1 for e in r['events'] if e['event']=='release')
        proof=max(e['step']-1 for e in r['events'] if e['event']=='verified' and e['step']-1<release)
        planned=np.array(next(w[1:3] for w in [d for d in seq if d['used']<=release][-1]['command'] if w[-1]=='open' and w[2]>0))
    miss=np.linalg.norm(planned-t[release-1,4:6])
    print('Distance to requested release in mm',round(miss,1),'25 mm gate',miss<=25)
    rows=[]
    for rule in ('old','verify_clearance'):
        env=spawn(1,False)
        try:
            ref=SimpleNamespace(env=env)
            g=Guard();pads=Fingers(env.sim)
            score=Score(env)
            peak=0.
            for i in range(release):
                obs=env.step(u[i])[0]
                score.check(i+1,u[i])
                peak=max(peak,np.linalg.norm(1000*(env.xyz()-[0,0,HEIGHT])-t[i,7:10]))
            g.state='release';g.since=release;g.span=x[proof,2]
            # Recover the original contact height from the probe, without
            # inferring any new command from item coordinates.
            check=next(e for e in r['events'] if e['step']==proof+1 and e['event']=='verified')
            g.low=x[proof,13]-check['rise']
            first=None
            for i in range(release,min(release+60,len(t))):
                p,R=xyz_hand(ref);g.pads=pads.sample(env.sim.data)
                width=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
                if rule=='old':cmd,m=u[i],mode[i]
                else:cmd,m=g.apply(i,u[i],p,R,width,True)
                if m=='withdraw' and first is None:first=i
                obs=env.step(cmd)[0];score.check(i+1,cmd)
                tilt,n=measure_contact(env,score)
                rows.append(dict(branch=rule,tick=i+1,gap_to_requested_mm=round(miss,2),
                    max_pre_open_error_mm=round(peak,2),mode=m,width_before_mm=round(width,3),
                    finger_contacts_before=sum(v is not None for v in g.pads),target_contacts_after=n,
                    tilt_after_deg=round(tilt,2),height_after_mm=round((env.xyz()[2]-HEIGHT)*1000,2),
                    settled_ticks=score.stable))
            print(rule,'peak prior error mm',round(peak,3),'first withdrawal',None if first is None else first+1,
                  'contacts at withdrawal',next((a['finger_contacts_before'] for a in rows if a['branch']==rule and a['mode']=='withdraw'),None),
                  'last tilt',rows[-1]['tilt_after_deg'],'tipped',score.tipped)
        finally:env.close()
    table(folder/'clearance.csv',rows)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--baseline',type=Path,default=BASE)
    p.add_argument('--folder',type=Path,default=OUT)
    a=p.parse_args();probe(a.baseline,a.folder)
