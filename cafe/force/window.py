"""Check whether a pending release request would have reached the set-down
gate. Frozen sensor stream only. Stop at the first different action.
This cannot establish placement, grip clearance or a new policy score.
"""
from pathlib import Path
from argparse import ArgumentParser
from tracking.report import table
from .stability import inspect
from .compare import OUT
import io,zipfile,json
import numpy as np

def run(folder,source=None):
    if source:
        payload=(Path(source)/'05.npz').read_bytes()
    else:
        with zipfile.ZipFile(folder/'runs.zip') as runs:payload=runs.read('runs/05.npz')
    with np.load(io.BytesIO(payload),allow_pickle=False) as f:
        r=json.loads(f['report'].item())
        plan=json.loads(f['decisions'].item())
        command=f['requested']
        modes=f['mode']
        t=f['trace']
        x=f['aux']
    assert (r['code'],r['case'])==('A','C1')
    end=plan[-1]['used']+sum(w[0] for w in plan[-1]['command'])
    assert end<len(t) and command[end-1,-1]<0 and np.all(command[end:,-1]>0)
    assert np.all(command[end:,:6]==0)
    assert not any(e['event']=='place_requested' for e in r['events'])
    zone=next(i for i,f in enumerate(r['effort']) if f[6])
    print('Open expired at',end/20,'s. First eligible position',zone/20)
    rows=[]
    for grace in (0,4,6,7,8,10):
        count=0
        for i in range(end-1,min(len(t),end+12)):
            still_open=i<end+grace
            eligible=bool(r['effort'][i][6])
            valid=modes[i]=='transport' and all(r['history'][i][:3]) and not r['motion'][i][1]
            count=count+1 if still_open and eligible and valid else 0
            rows.append(dict(trial='A-C1',pending_ms=50*grace,time_s=i/20,open=int(still_open),
                inside=int(eligible),bilateral_and_moving=int(valid),ticks=count,
                would_start_lowering=int(count==2),hand_y_mm=round(x[i,12],1),
                item_y_before_mm=round(t[i-1,8],1)))
            if count==2:break
        print(grace*50,'ms', 'lower at '+str(i/20) if count==2 else 'no set-down')
    table(folder/'window.csv',rows)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    p.add_argument('--source',type=Path)
    args=p.parse_args()
    run(args.folder,args.source)
