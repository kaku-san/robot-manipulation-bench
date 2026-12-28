"""Independent trajectory checks for the point where a transfer stopped."""
from collections import Counter
from .audit import OUT,table,load_npz,SCHEDULE
from pathlib import Path
import argparse,zipfile,io
import numpy as np

def check(f):
    r,dec,q,t,x,u,p,w,mode=load_npz(f)
    ev=r['events'];final=r['final'];tracked=r['tracked']
    def when(event):
        return next((e['step']-1 for e in ev if e['event']==event),None)
    def sec(i):return round(i/20,3) if i is not None else None
    at=when('place_requested');opened=when('release');clear=when('clearance_verified')
    close=next((i for i,z in enumerate(u) if z[-1]>0),None)
    arrived=when('zone_entered')
    first=dec[0]['used'] if dec else None
    loss=when('lost_grip')
    verified=when('verified')
    old=when('hold_passed')
    grace=any(v[9] for v in r['landing'])
    clean=final['clean']
    # Last point in a sequence of nested tests, so rows partition attempts.
    if clean and tracked and (clear is None or opened is None):outcome='Clean score, unverified release'
    elif clean:outcome='Clean transfer'
    elif final['placed']:outcome='Placed with loss or tip'
    elif not final['lifted']:outcome='No lift'
    elif not tracked:outcome='Lift only, no controller'
    elif verified is None:outcome='Lift never verified'
    elif old is None:outcome='Did not pass stationary hold'
    elif arrived is None:outcome='Did not enter landing zone'
    elif at is None:outcome='Entered zone, no set-down'
    elif opened is None:outcome='Set-down, no opening'
    elif clear is None:outcome='Opened, clearance unconfirmed'
    else:outcome='Cleared, no stable placement'
    # Avoid classifying an old, latched OPEN as a fresh supervisor call.
    mem_start=next((i for i,l in enumerate(r['landing']) if l[9]),None)
    carried_open=sum(v[10] and m=='transport' for v,m in zip(r['landing'],mode))
    arrival_distance=round(float(np.linalg.norm(x[arrived,11:13]-r['landing'][arrived][:2])),2) if arrived is not None else None
    tts=np.array([d['used']-d['seen'] for d in dec])
    retouch=np.where(x[clear+1:,1]>0)[0]+clear+1 if clear is not None else []
    return dict(trial=r['code']+'-'+r['case'],law=r['law'],live_commands=len(dec),
         first_applied_s=sec(first),first_close_s=sec(close),first_input_after_close=int(first>=close) if close is not None and first is not None else None,
         input_age_median_ms=float(np.median(tts)*50) if len(dec) else None,
         verified_s=sec(verified),held_s=sec(old),first_loss_s=sec(loss),
         arrived_s=sec(arrived),first_distance_mm=arrival_distance,
         move_ticks_asking_open=carried_open,first_grace_s=sec(mem_start),open_grace=int(grace),
         lower_s=sec(at),opened_s=sec(opened),clear_s=sec(clear),final_contacts=int(x[-1,1]),
         touch_ticks_after_clearance=len(retouch) if clear is not None else None,
         last_touch_s=sec(int(retouch[-1])) if len(retouch) else None,
         verified_clean_without_recontact=int(clean and clear is not None and not len(retouch)) if tracked else None,
         max_settled=int(t[:,12].max()),remaining_beads=final['contents']-final['lost'] if r['case'][0]=='C' else None,
         tipped=int(final['tipped']),dropped=int(final['dropped']),lost=final['lost'],
         clean12=int(r['primary']['clean']),clean20=int(clean),outcome=outcome)

def run(folder):
    with zipfile.ZipFile(folder/'runs.zip') as z:
        out=[check(io.BytesIO(z.read(f'runs/{i:02}.npz'))) for i in range(1,len(SCHEDULE)+1)]
    assert [(r['trial'],r['law']) for r in out]==[(c+'-'+s,law) for c,s,law in SCHEDULE]
    table(folder/'diagnosis.csv',out)
    counts={law:Counter(r['outcome'] for r in out if r['law']==law) for law in ('control','fixed','adaptive')}
    table(folder/'stages.csv',[dict(outcome=k,**{law:counts[law][k] for law in counts}) for k in sorted(set(r['outcome'] for r in out))])
    print(counts)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--dest',type=Path,default=OUT)
    run(p.parse_args().dest)
