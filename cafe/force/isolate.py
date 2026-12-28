"""Offline two-second hold test, never part of the 78 scores.

Rebuild each trial to its FIRST verified pickup including the recorded finger
efforts. At that same point, compare three grip laws while holding still.
Report ineligible starts. Uses no robot model and no delivery controller.
"""
import argparse,io,zipfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.spatial.transform import Rotation
from cafe import HEIGHT,Score
from cafetest.direct import xyz_hand
from moving.environment import spawn
from tracking.report import SCENES,table
from .compare import OUT
from .guard import TOP,limit,Guard,Fingers
from .race import measure_contact
from .servo import GripServo
from .stability import inspect,field

def branch(data,kind):
    r,trace,aux,_,actions=data
    evt=next(e for e in r['events'] if e['event']=='verified')
    k=evt['step']-1
    env=spawn(list(SCENES).index(r['case']),False)
    try:
        tr=Guard()
        reader=Fingers(env.sim)
        grip=GripServo(env,reader)
        robot=SimpleNamespace(env=env)
        score=Score(env)
        for j,u in enumerate(actions[:k]):
            grip.target=r['effort'][j][0]
            obs=env.step(u)[0]
        anchor,_=xyz_hand(robot)
        xyz=(env.xyz()-[0,0,HEIGHT])*1000
        tilt,f=measure_contact(env,score)
        dh=np.linalg.norm(anchor-trace[k-1,4:7])
        dy=np.linalg.norm(xyz-trace[k-1,7:10])
        dt=abs(float(tilt-aux[k-1,0]))
        span=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
        dw=abs(span-aux[k,2])
        ok=dh<=2 and dy<=2 and dt<=3 and dw<=2 and f==2 and xyz[2]>25 and tilt<15
        record=dict(trial=r['code']+'-'+r['case'],branch=kind,attempt=evt['attempt'],
                hand_error_mm=field(dh),item_error_mm=field(dy),tilt_error_deg=field(dt),
                span_error_mm=field(dw),eligible=int(ok),level_ticks=None,level_2s=None,
                peak_motion_mm=None,still_2s=None,first_break=None)
        if not ok:return record
        tr.state='carry'
        tr.h=aux[k,9]
        tr.target=r['effort'][k-1][0]
        reference=np.mean(reader.sample(env.sim.data))-anchor[2]
        longest=0;peak=0.;failure='none'
        for i in range(40):
            p,R=xyz_hand(robot)
            tr.pads=reader.sample(env.sim.data)
            tr.normal=grip.sense()
            tr.change=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)-span
            tr.drop=reference-(np.mean(tr.pads)-p[2]) if None not in tr.pads else None
            if kind=='adaptive':tr.target=tr.effort('still',True)
            elif kind=='fixed':tr.target=4.5 if tr.h>110 else 3.3
            else:tr.target=None
            grip.target=tr.target
            e=Rotation.from_matrix(TOP@R.T).as_rotvec()
            u=np.r_[limit((anchor[:2]-p[:2])/50,.09),np.clip((anchor[2]-p[2])/50,-.15,.15),
                    np.clip(e/.5,-.45,.45),1.]
            obs=env.step(u)[0]
            now=(env.xyz()-[0,0,HEIGHT])*1000
            tilt,f=measure_contact(env,score)
            peak=max(peak,np.linalg.norm(xyz-now))
            causes=[name for name,bad in [('contact',f!=2),('tilt',tilt>=15),('height',now[2]<=25)] if bad]
            if causes:
                failure='+'.join(causes)
                break
            longest+=1
        record.update(level_ticks=longest,level_2s=int(longest==40),
                      peak_motion_mm=field(peak),still_2s=int(longest==40 and peak<=5),first_break=failure)
        return record
    finally:env.close()

def run(source,dest):
    rows=[]
    def process(data):
        r=data[0]
        if not any(e['event']=='verified' for e in r['events']):return
        start=len(rows)
        for kind in ('adaptive','fixed','stock'):
            rows.append(branch(data,kind))
        trio=rows[start:]
        assert all(row['eligible']==trio[0]['eligible'] for row in trio)
        print(rows[-1]['trial'],trio[0]['eligible'],[v['level_ticks'] for v in trio],flush=True)
        table(dest,rows)
    if source.is_dir():
        for f in sorted(source.glob('*.npz')):process(inspect(f))
    else:
        with zipfile.ZipFile(source) as archive:
            for name in sorted(archive.namelist()):
                process(inspect(io.BytesIO(archive.read(name))))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=OUT/'runs.zip')
    p.add_argument('--dest',type=Path,default=OUT/'squeeze.csv')
    args=p.parse_args();run(args.source,args.dest)
