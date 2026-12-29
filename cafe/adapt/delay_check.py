"""Post-hoc local timing diagnostic on the six development scenes only.
Keep the same camera rule. Delay its activation while the moving support continues.
No agent, learned model, network, wall pacing or evaluation with unseen scenes.
"""
from .audit import OUT,write,NAMES
from .guard import Guard,Fingers
from .plan import local
from .race import measure_contact
from .scenes import spawn
from .analyze import num
from force.servo import GripServo
from cafe import Score
from cafetest.direct import xyz_hand,rgbd
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
import numpy as np,itertools

CTRL={'previous':('base','base','sense','base'),
      'intercept':('mixed','base','sense','base'),
      'geometry':('mixed','neckfit','sense','base'),
      'test_lift':('mixed','neckfit','glide','base'),
      'full':('mixed','neckfit','glide','hybrid')}

def test(params):
    i,law,version,delay=params
    env=spawn(i)
    try:
        tr=Guard(law,CTRL[version])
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
        return dict(scene=NAMES[i],grip=law,version=version,delay_s=delay/20,steps=t+1,first_close_s=first/20 if first is not None else None,
           lift=int(sc['lifted']),hold=int('hold_passed' in ev),zone=int('zone_entered' in ev),lost_grip=int('lost_grip' in ev),
           clean12=int(clean12),clean20=int(sc['clean']),strict=int(strict))
    finally:env.close()
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        args=[(i,l,v,d) for i,l,v in itertools.product(range(6),('fixed','adaptive'),CTRL) for d in ([0,96] if v=='full' else [0])]
        for j,r in enumerate(pool.map(test,args)):
            rows.append(r)
            if j%12==11:print(len(rows),'of',len(args),flush=True)
    write(OUT/'delay_check.csv',rows)
    for v,d in [*[(s,0) for s in CTRL],('full',96)]:
        b=[r for r in rows if r['version']==v and r['delay_s']==d/20]
        print(v,d,len(b),*[sum(r[m]for r in b)for m in ['lift','hold','zone','lost_grip','clean12','clean20','strict']])
