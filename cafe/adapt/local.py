"""Mechanical screening in real MuJoCo physics, no VLA or supervisor.
Each trial gets a common approach and sustained conditional placement request.
Never feed evaluator outputs into the controller. Apply the live score unchanged.
"""
from .guard import Guard,Fingers
from force.servo import GripServo
from moving.environment import spawn
from moving.race import targets
from cafetest.direct import xyz_hand,rgbd
from types import SimpleNamespace
from cafe import Score,HEIGHT
from land.race import measure_contact
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np,sys,json,itertools,os,argparse

def execute(job):
    i,law,wait,design=job
    e=spawn(i)
    try:
        robot=SimpleNamespace(env=e);tr=Guard(law,design)
        score=Score(e);o=e.initial_obs;f=Fingers(e.sim)
        servo=GripServo(e,f);zero=e.robots[0].ee_force.copy()
        latched=False;before=0;recontact=False;clean12=False
        trace=[]
        for t in range(400):
            tr.pads=f.sample(e.sim.data);tr.normal=servo.sense()
            tr.frame_tick=t;tr.sense(t,e.robots[0].ee_force-zero)
            if t%2==0:
                rgb,pts=rgbd(e);tr.surface(rgb,pts);tr.observe(pts,t)
            p,R=xyz_hand(robot)
            w=float(np.subtract(*o['robot0_gripper_qpos'])*1e3)
            if t==wait:
                x,y=tr.xy;z=tr.h;dx,dy=tr.dest.mean(axis=0)
                # Keep the same nominal planner request across finger heights.
                seq=targets(robot,[[18,x,y,z+45,0,0,0,'open'],
                    [11,x,y,z-24,0,0,0,'open'],[320,x,y,z-24,0,0,0,'close']])
            if t<wait:raw=np.r_[np.zeros(6),-1.]
            elif tr.state in ('carry','set_down','release','withdraw'):
                raw=np.array([0.,.3,0.,0.,0.,0.,-1.])
            else:raw=next(seq,np.r_[np.zeros(6),1.])
            tr.live_request=t>=wait
            u,mode=tr.apply(t,raw,p,R,w,tr.live_request)
            servo.target=tr.target;o=e.step(u)[0];score.check(t+1,u)
            tilt,contact=measure_contact(e,score)
            if any(v['event']=='clearance_verified' for v in tr.events) and contact:recontact=True
            trace.append([t,mode,*np.round(p,2),round(w,2),tr.target,round(tilt,2),contact,round(float((e.xyz()[2]-HEIGHT)*1000),2),score.stable])
            if t<240:clean12=score.result()['clean']
            if score.stable>=10 or score.dropped:break
        result=score.result()
        names={v['event'] for v in tr.events}
        verified=bool(result['clean'] and {'place_requested','release','clearance_verified'}<=names)
        best=0;run=0
        for v in trace:
            run=run+1 if v[9]>25 and v[7]<15 and v[8]==2 else 0
            best=max(run,best)
        return dict(scene=('B' if i<3 else 'C')+str(i%3),law=law,delay_ticks=wait,design=list(design),
            held=int('hold_passed' in names),zone=int('zone_entered' in names),
            verified=int(verified),untouched=int(verified and not recontact),
            clean12=int(clean12),clean20=int(result['clean']),level_ticks=best,
            lost_grip=int('lost_grip' in names),recontact=int(recontact),
            loss=result['lost'],tip=int(result['tipped']),ticks=t+1,grams=tr.mass,scan=getattr(tr,'profile_scan',[]),signals=tr.diag,events=tr.events,trace=trace)
    finally:e.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('designs',nargs='+')
    p.add_argument('--delays',default='0')
    p.add_argument('--laws',default='fixed,adaptive')
    p.add_argument('--scenes',default='012345');p.add_argument('--workers',default=3,type=int)
    a=p.parse_args()
    root=Path('../work/adapt')/a.tag;root.mkdir(exist_ok=True,parents=True)
    jobs=itertools.product(map(int,a.scenes),a.laws.split(','),map(int,a.delays.split(',')),[v.split('/') for v in a.designs])
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for j,r in enumerate(pool.map(execute,jobs)):
            (root/f'{j:03}.json').write_text(json.dumps(r,default=lambda x:x.item()))
            print(j,r['scene'],r['law'],r['delay_ticks'],'/'.join(r['design']),*[r[k] for k in ('held','zone','clean20','verified','untouched','level_ticks','ticks')],flush=True)
if __name__=='__main__':main()
