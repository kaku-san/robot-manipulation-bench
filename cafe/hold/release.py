"""Inspect direct Astra, tall blue bottle. Two offline replays, excluded from scoring.
The only change is eight more ticks of the last open command before withdrawing.
Use the same MuJoCo environment as hold.isolate. Reads the Phase 2 archive.
"""
from pathlib import Path
from types import SimpleNamespace
from argparse import ArgumentParser
import numpy as np, json, io, zipfile
from moving.environment import spawn
from .race import measure_contact
from cafe import Score, HEIGHT
from .compare import OUT
from .stability import field, write

def run(folder):
    with zipfile.ZipFile(folder/'runs.zip') as f, np.load(io.BytesIO(f.read('runs/02.npz')),allow_pickle=False) as z:
        acts=z['actions']
        t=z['trace']
        x=z['aux']
        r=json.loads(z['report'].item())
        d=json.loads(z['decisions'].item())
        assert (r['code'],r['case'])==('A','B1')
        check=int(np.where(z['mode']=='withdraw')[0][0])
        opening=next(a['step']-1 for a in r['events'] if a['event']=='release')
        request=next(i for i in range(d[-1]['used'],check) if z['requested'][i,6]<0 and z['requested'][i-1,6]>0)
        assert np.all(acts[opening:check,6]<0)
        arm_target=np.array(d[-1]['command'][-1][1:3])
        print('First planned reopening, actual release, withdrawal (ticks)',request,opening,check)
        print('Target',arm_target,'hand at release',t[opening-1,4:6].round(1))
    rows=[]
    for k in range(request-1,min(len(t),check+40)):
        rows.append(dict(run='recorded',tick=k+1,withdraw_start_tick=check,opened_at_tick=opening,
            y_mm=field(t[k,8]),base_mm=field(t[k,9]),contact_fingers=int(x[k,1]),
            tilt_deg=field(x[k,0]),pre_withdraw_peak_error_mm=None))
    for delay in [0,8]:
        env=spawn(1,False)
        score=Score(env)
        peak=0.
        try:
            replay=np.concatenate([acts[:check],np.repeat(acts[check-1:check],delay,axis=0),acts[check:]])[:400]
            for k,cmd in enumerate(replay):
                env.step(cmd)
                score.check(k+1,cmd)
                tilt,n=measure_contact(env,score)
                xyz=(env.xyz()-[0,0,HEIGHT])*1000
                if k<check:peak=max(peak,np.linalg.norm(t[k,7:10]-xyz))
                if request-1<=k<check+delay+40:
                    rows.append(dict(run='local_extra_'+str(delay),tick=k+1,withdraw_start_tick=check+delay,
                        opened_at_tick=opening,y_mm=field(xyz[1]),base_mm=field(xyz[2]),contact_fingers=n,
                        tilt_deg=field(tilt),pre_withdraw_peak_error_mm=field(peak) if k>=check-1 else None))
                if score.stable>=10:break
            print('Extra ticks',delay,'max deviation through release',field(peak),'tipped',score.tipped)
        finally:env.close()
    write(folder,'withdrawal.csv',' '.join(rows[0]),rows)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    run(p.parse_args().folder)
