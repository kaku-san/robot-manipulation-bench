"""After scoring, count warning opportunities in the 500 ms before each lost grip.
The recorded controller is never changed. Last step missing contacts are allowed.
"""
from pathlib import Path
import collections,sys,io,json,zipfile,numpy as np
from .audit import read,write,OUT,LIVE
def main(partial=False):
    root=LIVE if partial else OUT
    trials=read(root/'trials.csv')
    alerts=[]
    for row in trials:
        if not int(row['lost_grip']):continue
        k=row['run'][0];f=row['run'][1:].lstrip('0').zfill(2)+'.npz'
        if partial:src=LIVE/k/'runs'/f
        else:
            with zipfile.ZipFile(OUT/(k+'.zip')) as z:src=io.BytesIO(z.read('runs/'+f))
        with np.load(src,allow_pickle=False) as z:
            r=json.loads(z['report'].item())
        events=r['events']
        for loss in events:
            if loss['event']!='lost_grip':continue
            ev=[h for h in events if h['attempt']==loss['attempt'] and h['step']<=loss['step']]
            t=loss['step']-1
            v=next(e['step']-1 for e in ev if e['event']=='verified')
            x=np.asarray(r['motion'],dtype=float)
            f=np.asarray(r['effort'],dtype=float)
            data=np.column_stack([x[:,3],x[:,4],np.minimum(f[:,1],f[:,2])])
            indicators=collections.Counter()
            for j in range(max(v+4,t-10),t):
                h=data[j-3:j+1]
                if not np.isfinite(h).all():continue
                velocity=(h[2:].mean(0)-h[:2].mean(0))/2
                d,w,p=h[-1]+2*velocity
                patch=d>2.35 and velocity[0]>.12
                width=abs(w)>1.65 and abs(velocity[1])>.12
                force=p<1.3 and velocity[2]<-.22
                indicators.update(valid=1,patch=int(patch),width=int(width),pressure=int(force),two=int(sum([patch,width,force])>=2),
                   active=int(x[j-1,1]>0))
            def within(label):return int(any(h['event']==label and 0<loss['step']-h['step']<=10 for h in ev))
            alerts.append(dict(run=row['run'],scene=row['scene'],kind=row['kind'],grip=row['grip'],attempt=loss['attempt'],loss_tick=t,
                **{k:indicators[k] for k in ('valid','active','patch','width','pressure','two')},
                actual_forecast=within('slip_forecast'),actual_brake=within('slip_warning')))
    if alerts:write(root/'alerts.csv',alerts)
    for kind in ('bottle','cup'):
        z=[a for a in alerts if a['kind']==kind]
        print(kind,len(z),{c:sum(a[c]>0 for a in z)for c in ('valid','active','patch','width','pressure','two','actual_forecast','actual_brake')})
if __name__=='__main__':main('--partial'in sys.argv)
