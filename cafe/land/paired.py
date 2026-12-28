"""Local post-lift diagnostic. Separate from official live trial results.

Use the first scheduled member of each pair, including its failed starts.
Recreate its first verified pickup twice, then give both controllers the
same generic +y travel and sustained gated OPEN request. No new VLA calls.
Do not score mismatched starts. The original deadline still applies.
"""
import argparse, io, zipfile, json
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from tracking.report import SCENES,table
from force.servo import GripServo
from .audit import OUT,SCHEDULE
from .guard import Guard,Fingers
from .race import measure_contact
from cafe import Score,HEIGHT
from moving.environment import spawn
from cafetest.direct import xyz_hand,rgbd

def branch(order,b,law):
    with np.load(io.BytesIO(b),allow_pickle=False) as z:
        r=json.loads(z['report'].item());t=z['trace'];x=z['aux'];u=z['actions']
    c,s,arm=SCHEDULE[order-1]
    assert (c,s,arm)==(r['code'],r['case'],r['law'])
    row=dict(order=order,trial=c+'-'+s,source_grip=arm,branch=law,
        eligible=0,reason='no verified lift',tick=None,hand_mm=None,item_mm=None,
        tilt_error=None,gap_error_mm=None,before=None,level_2s=None,
        hold=None,lowered=None,opened=None,clear=None,placed=None,clean12=None,clean20=None,lost=None)
    evt=next((e for e in r['events'] if e['event']=='verified'),None)
    if not evt:return row
    k=evt['step']-1
    env=spawn(list(SCENES).index(s),True)
    try:
        g=Guard(law);pads=Fingers(env.sim);servo=GripServo(env,pads)
        ref=SimpleNamespace(env=env);score=Score(env)
        for i in range(k):
            servo.target=r['effort'][i][0]
            obs=env.step(u[i])[0];score.check(i+1,u[i])
        pos,_=xyz_hand(ref);item=(env.xyz()-[0,0,HEIGHT])*1000
        gap=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
        tilt,contact=measure_contact(env,score)
        dh=np.linalg.norm(pos-t[k-1,4:7]);di=np.linalg.norm(item-t[k-1,7:10])
        dt=abs(tilt-x[k-1,0]);dg=abs(gap-x[k,2])
        row.update(tick=k+1,hand_mm=round(float(dh),4),item_mm=round(float(di),4),
            tilt_error=round(float(dt),4),gap_error_mm=round(float(dg),4),
            before=json.dumps(np.round(np.r_[pos,item,gap,tilt],5).tolist()))
        reasons=[m for test,m in [(dh>2 or di>2 or dt>3 or dg>2,'replay mismatch'),
             (contact!=2 or None in pads.sample(env.sim.data),'no bilateral contact'),
             (tilt>=15 or item[2]<=25,'not level and lifted'),
             (score.tipped or score.lost or score.dropped,'already dirty')] if test]
        if reasons:
            row['reason']=', '.join(reasons)
            return row
        g.state='carry';g.verified=True;g.h=x[k,9]
        g.radius=next(e['radius'] for e in r['events'] if e['event']=='aligned' and e['attempt']==evt['attempt'])
        g.low=pos[2]-evt['rise'];g.anchor=pos.copy()
        g.span=gap;g.reference=np.mean(pads.sample(env.sim.data))-pos[2]
        g.held=g.run_ticks=g.bad=g.clear=0;g.stage=-1;g.begin=k
        g.target=r['effort'][k-1][0];g.closings=evt['attempt']
        level=0
        for i in range(k,400):
            g.frame_tick=i
            if (i-k)%2==0:g.surface(*rgbd(env))
            g.pads=pads.sample(env.sim.data);g.normal=servo.sense()
            p,R=xyz_hand(ref);width=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
            # Constant instruction, no coordinates from the scoring object.
            a,mode=g.apply(i,np.array([0.,.2,0.,0.,0.,0.,-1.]),p,R,width,True)
            servo.target=g.target
            obs=env.step(a)[0];score.check(i+1,a)
            tilt,contact=measure_contact(env,score)
            if contact==2 and tilt<15 and env.xyz()[2]>HEIGHT+.025 and level==i-k:level+=1
            if g.state in ('retreat','stop') or score.dropped or score.stable>=10:break
        ev={e['event'] for e in g.events}
        final=score.result()
        row.update(eligible=1,reason='included',level_2s=int(level>=40),hold=int('hold_passed' in ev),
             lowered=int('place_requested' in ev),opened=int('release' in ev),clear=int('clearance_verified' in ev),
             placed=int(final['placed']),clean12=int(final['clean'] and i<240),clean20=int(final['clean']),lost=final['lost'])
        return row
    finally:env.close()

def run(source,output,lo,hi):
    from contextlib import nullcontext
    seq=[];seen=set()
    with (zipfile.ZipFile(source) if source.is_file() else nullcontext()) as z:
        for n,(c,s,a) in enumerate(SCHEDULE,1):
            if (c,s) in seen or a=='control':continue
            seen.add((c,s))
            if not lo<=n<=hi:continue
            b=z.read(f'runs/{n:02}.npz') if z else (source/f'{n:02}.npz').read_bytes()
            pair=[branch(n,b,law) for law in ('fixed','adaptive')]
            assert pair[0]['before']==pair[1]['before'] and pair[0]['eligible']==pair[1]['eligible']
            print(n,c,s,pair[0]['reason'],[r['clean20'] for r in pair],flush=True)
            seq.extend(pair);table(output,seq)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=OUT/'runs.zip')
    p.add_argument('--dest',type=Path,default=OUT/'postlift.csv')
    p.add_argument('--lo',type=int,default=1);p.add_argument('--hi',type=int,default=120)
    a=p.parse_args();run(a.source,a.dest,a.lo,a.hi)
