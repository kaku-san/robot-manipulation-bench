"""CPU-only paired café runner. Run with python -m nine.run from cafe/."""
import argparse
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from cafe import Score
from cafetest.direct import rgbd, xyz_hand
from force.servo import GripServo
from seven.guard import Guard, Fingers
from seven.plan import local
from seven.race import measure_contact
from .fixtures import CASES, manifest, spawn

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'results'
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def frozen():
    refs = json.loads((ROOT.parent/'eight/results/plan.json').read_text())['files']
    checks = {k: v for k,v in refs.items() if k.endswith('.py') and (ROOT.parent/k).exists()}
    required = ['cafe.py','seven/guard.py','seven/plan.py','moving/environment.py','seven/race.py','force/servo.py','eight/scenes.py','cafetest/direct.py']
    if not all(k in checks for k in required):
        raise RuntimeError('Freeze list missing a dependency')
    for k,v in checks.items():
        if digest(ROOT.parent/k) != v:
            raise RuntimeError(f'Phase 8 hash mismatch for {k}')
    return checks

def trial(i, arm):
    if arm == 'local':
        tr = Guard('fixed')
    else:
        from .skills import trained
        tr = trained(arm)
    np.random.seed(59000+i)
    env = spawn(i)
    try:
        obs = env.initial_obs
        robot,score = SimpleNamespace(env=env),Score(env)
        pads = Fingers(env.sim)
        servo = GripServo(env,pads)
        zero = env.robots[0].ee_force.copy()
        trace = []
        clean12 = False
        init = hashlib.sha256(env.sim.data.qpos.tobytes()+env.sim.data.qvel.tobytes()).hexdigest()
        commands = hashlib.sha256()
        for t in range(400):
            tr.frame_tick = t
            tr.sense(t,env.robots[0].ee_force-zero)
            tr.pads = pads.sample(env.sim.data)
            tr.normal = servo.sense()
            if t%2 == 0:
                rgb,points = rgbd(env)
                if t == 0:
                    image = hashlib.sha256(rgb.tobytes()+points.tobytes()).hexdigest()
                tr.surface(rgb,points)
                tr.observe(points,t)
            tr.estimate(t)
            p,rot = xyz_hand(robot)
            cmd = local(t,tr,p,rot)
            tr.live_request = True
            gap = float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
            action,mode = tr.apply(t,cmd,p,rot,gap,True)
            servo.target = tr.target
            commands.update(np.asarray(action,dtype='<f8').tobytes())
            obs = env.step(action)[0]
            score.check(t+1,action)
            _,contact = measure_contact(env,score)
            trace.append(contact)
            if t<240:
                clean12 = score.result()['clean']
            if score.stable>=10 or score.dropped:
                break
        if abs(env.sim.data.time-env.start_time-len(trace)/20)>1e-5:
            raise RuntimeError('Incorrect simulation clock')
        sc = score.result()
        events = {}
        for event in tr.events:
            events.setdefault(event['event'],event['step'])
        clear = events.get('clearance_verified')
        if clear is not None:
            assert events['place_requested']<events['release']<clear
        recontact = clear is not None and any(trace[clear:])
        return dict(index=i,scene=CASES[i].id,kind=CASES[i].kind,split='anchor' if i<18 else 'new',
                    arm=arm,initial=init,image=image,actions=commands.hexdigest(),steps=t+1,
                    grasp=int(sc['grasped']),lift=int(sc['lifted']),hold=int('hold_passed' in events),
                    arrived=int('zone_entered' in events),release=int('release' in events),
                    clear=int(clear is not None),recontact=int(recontact),placed=int(sc['placed']),
                    tipped=int(sc['tipped']),dropped=int(sc['dropped']),spill=sc['lost'],
                    clean12=int(clean12),clean20=int(sc['clean']),
                    strict=int(sc['clean'] and clear is not None and not recontact),
                    max_tilt=sc['peak_tilt_deg'],interventions=getattr(tr,'changes',0),
                    events=events)
    finally:
        env.close()

def run(args):
    if os.environ.get('SPEED_CFG','0 0 12 50 1e-8') != '0 0 12 50 1e-8':
        raise ValueError('Use registered physics settings')
    checks = frozen()
    if args.arm!='local':
        checks.update({v:digest(ROOT/v) for v in ('skills.py','results/weights.json')})
    checks.update({v:digest(ROOT/v) for v in ('fixtures.py','run.py')})
    out = args.output/args.arm
    out.mkdir(parents=True,exist_ok=True)
    stamp = out/'input.json'
    content = json.dumps(dict(files=checks,scenes=manifest()),indent=2)+'\n'
    if stamp.exists() and stamp.read_text()!=content:
        raise ValueError('Inputs changed. Choose another output directory.')
    stamp.write_text(content)
    jobs = [i for i in range(len(CASES)) if not (out/f'{i:03}.json').exists()]
    if args.limit:
        jobs = jobs[:args.limit]
    with ProcessPoolExecutor(args.workers) as pool:
        for f in as_completed([pool.submit(trial,i,args.arm) for i in jobs]):
            r = f.result()
            fp = out/('%03d.json'%r['index'])
            temp = fp.with_suffix('.part')
            temp.write_text(json.dumps(r,allow_nan=False)+'\n')
            temp.replace(fp)
            print(args.arm,r['index'],r['scene'],r['steps'],flush=True)

if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--workers',type=int,default=2,choices=range(1,6))
    p.add_argument('--arm',choices=['local','skills'],required=True)
    p.add_argument('--output',type=Path,default=ROOT/'.runs')
    p.add_argument('--limit',type=int)
    run(p.parse_args())
