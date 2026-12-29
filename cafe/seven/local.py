"""Local development only. Four stages, alternate grips and one-tick close pulses."""
from pathlib import Path
from adapt.audit import write,NAMES
OUT=Path(__file__).parent/'results'
from .guard import Guard,Fingers
from adapt.plan import local
from adapt.race import measure_contact
from adapt.scenes import spawn
import sys
from force.servo import GripServo
from cafe import Score
from cafetest.direct import xyz_hand,rgbd
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np,itertools

CTRL={'base':(0,'shoulder'),'A':(1,'shoulder'),'neck':(2,'neck'),'body':(2,'body'),'lower':(2,'lower'),'B':(2,'profile'),'C':(3,'profile'),'D':(4,'profile')}

def test(params):
    i,law,version,pulse=params;delay=0
    env=spawn(i)
    try:
        tr=Guard(law,*CTRL[version]);pulsed=False
        robot=SimpleNamespace(env=env);score=Score(env)
        obs=env.initial_obs;pads=Fingers(env.sim)
        zero=env.robots[0].ee_force.copy()
        servo=GripServo(env,pads)
        touched=False;first=None;clean12=False
        for t in range(400):
            tr.frame_tick=t
            tr.sense(t,env.robots[0].ee_force-zero)
            tr.pads=pads.sample(env.sim.data);tr.normal=servo.sense()
            if t%2==0:
                rgb,pts=rgbd(env)
                tr.surface(rgb,pts);tr.observe(pts,t)
            tr.estimate(t)
            p,R=xyz_hand(robot)
            active=t>=delay
            cmd=local(t,tr,p,R) if active else np.r_[np.zeros(6),-1.]
            if pulse and tr.state=='approach' and cmd[6]>0:
                if pulsed:cmd[6]=-1
                pulsed=True
            tr.live_request=active
            gap=1000.*float(np.subtract(*obs['robot0_gripper_qpos']))
            a,m=tr.apply(t,cmd,p,R,gap,active)
            if a[6]>0 and first is None:first=t
            servo.target=tr.target
            obs=env.step(a)[0]
            score.check(t+1,a)
            if t<240:clean12=score.result()['clean']
            if any(e['event']=='clearance_verified' and e['step']<t+1 for e in tr.events):
                touched|=measure_contact(env,score)[1]>0
            if score.stable>=10 or score.dropped:break
        sc=score.result()
        ev={e['event']for e in tr.events}
        strict=sc['clean'] and 'clearance_verified' in ev and not touched
        if first is not None:assert first>=delay
        return dict(scene=NAMES[i],grip=law,version=version,pulse=int(pulse),steps=t+1,first_close_s=first/20 if first is not None else None,
           lift=int(sc['lifted']),hold=int('hold_passed' in ev),zone=int('zone_entered' in ev),lost_grip=int('lost_grip' in ev),
           weighed=int('weigh' in ev),warnings=sum(e['event'] in ('slip_warning','slip_forecast') for e in tr.events),retained=int('close_retained' in ev),band=next((e["band"] for e in tr.events if e["event"]=="aligned"),None) if version=="D-bounded" else round(float(tr.band()),1),clean12=int(clean12),clean20=int(sc['clean']),strict=int(strict))
    finally:env.close()
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        args=[(i,l,v,d) for v,(stage,shape) in CTRL.items() for i in range(3 if v in ('neck','body','lower') else 6) for l in ('fixed','adaptive') for d in ([0,1] if v in ('B','C','D') else [0])]
        for j,r in enumerate(pool.map(test,args)):
            rows.append(r)
            print(j+1,len(args),r['version'],r['scene'],r['grip'],r['pulse'],r['strict'],r['warnings'],flush=True)
    write(OUT/'local.csv',rows)
    for v,d in dict.fromkeys((s,d)for i,l,s,d in args):
        b=[r for r in rows if r['version']==v and r['pulse']==d]
        print(v,d,len(b),*[sum(r[m]for r in b)for m in ['lift','hold','zone','lost_grip','clean12','clean20','strict']])
