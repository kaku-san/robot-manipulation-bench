"""Compare paired runs at identical grip settings, with and without supervision."""
from .audit import OUT,SOURCE,SCHEDULE,load_npz,table
import io,zipfile
from pathlib import Path
import numpy as np

def trace(a,b):
    r,d,q,t,x,u,p,w,m=a
    s,v,_,j,y,h,_,z,k=b
    n=min(len(t),len(j))
    assert r['law']==s['law'] and r['initial']==s['initial'] and r['code'][0]==s['code'][0]
    def first(mask):
        return next((int(i) for i in np.flatnonzero(mask)),None)
    i=first(np.any(u[:n]!=h[:n],axis=1))
    change=first(np.linalg.norm(t[:n,7:10]-j[:n,7:10],axis=1)>.01)
    diff=first(np.any(w[:n]!=z[:n],axis=1))
    def time(i):return None if i is None else i/20
    def check(row):return int(row['final']['clean'] and any(e['event']=='clearance_verified' for e in row['events']))
    return dict(policy=r['code'][0],scene=r['case'],law=r['law'],overlap_ticks=n,
       first_request_difference_s=time(diff),identical_applied_ticks=i if i is not None else n,
       first_action_difference_s=time(i),first_item_difference_s=time(change),
       solo_mode_at_difference=m[i] if i is not None else '',supervised_mode_at_difference=k[i] if i is not None else '',
       first_supervisor_open_s=next((time(a['used']) for a in v if a['command']['grip']=='OPEN'),None),
       solo_clean=int(r['final']['clean']),supervised_clean=int(s['final']['clean']),
       solo_verified_clean=check(r),supervised_verified_clean=check(s))
def compare(folder):
    pairs=[]
    with zipfile.ZipFile(folder/'runs.zip') as z:
        for c,s,law in SCHEDULE:
            if not c.endswith('2'):continue
            runs=[load_npz(io.BytesIO(z.read('runs/%02d.npz'%(SCHEDULE.index((c[0]+j,s,law))+1)))) for j in '23']
            pairs.append(trace(*runs))
    assert len(pairs)==36
    table(folder/'supervision.csv',pairs)

if __name__=='__main__':compare(OUT)
