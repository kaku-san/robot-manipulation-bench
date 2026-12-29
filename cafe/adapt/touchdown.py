"""Post-hoc release diagnostics, never used as a new score or controller input.
Read all recordings without filtering by success. Times follow the 20 Hz action grid.
"""
from .audit import OUT,LIVE,CARRY,read,write
import zipfile,io,sys,json,numpy as np
from contextlib import ExitStack
def effect(phase,key,stream,record):
    with np.load(stream,allow_pickle=False) as z:
        x=z['aux'];t=z['trace'];u=z['actions']
        r=json.loads(z['report'].item());f=r['final']
        raw,req,m=z['raw'],z['requested'],z['mode']
    assert (r['case'],r['code'],r['law'])==(record['scene'],record['setup'],record['grip'])
    assert f['clean']==bool(int(record['clean20']))
    contacts=np.flatnonzero(x[:,1]>0)
    unheld=int(contacts[-1])+1 if len(contacts) else len(t)
    open_tick=np.flatnonzero((u[1:,6]<0)&(u[:-1,6]>=0))+1
    stable=np.flatnonzero(t[:,12]>0)
    def mm(j):return round(float(t[j,9]),3)
    last=unheld<len(t)
    if f['clean']:assert last and len(contacts) and len(stable)
    a=dict(phase=phase,run=key,**{k:record[k]for k in ('scene','setup','grip','clean20','strict')},
        peak_tilt_deg=round(float(x[:,0].max()),3),peak_height_mm=round(float(t[:,9].max()),3),
        last_open_request_s=int(open_tick[-1])/20 if len(open_tick) else None,
        last_open_height_mm=mm(open_tick[-1]) if len(open_tick) else None,
        last_touch_s=int(contacts[-1])/20 if len(contacts) else None,
        last_touch_mm=mm(contacts[-1]) if len(contacts) else None,
        first_clear_s=unheld/20 if last else None,
        first_clear_mm=mm(unheld) if last else None,first_clear_tilt_deg=round(float(x[unheld,0]),3)if last else None,
        final_stable_start_s=(len(t)-10)/20 if f['placed']else None)
    for name,action in [('raw',raw),('requested',req),('issued',u)]:
        closed=action[:,6]>0
        ticks=np.flatnonzero(closed)
        a[name+'_first_close_s']=int(ticks[0])/20 if len(ticks) else None
        a[name+'_close_steps']=int(closed.sum())
    a['alignment_steps']=int(np.sum(m=='align_z'))
    a['follow_steps']=int(np.sum(m=='follow'))
    a['attempted_while_aligning']=int(np.sum((m=='align_z')&(req[:,6]>0)))
    a['grasp']=int(f['grasped'])
    a['lift']=int(f['lifted'])
    return a
def run(partial=False):
    dst=LIVE if partial else OUT
    rows=read(dst/'trials.csv');before=read(CARRY/'trials.csv')
    with ExitStack() as stack:
        archives={k:stack.enter_context(zipfile.ZipFile(OUT/(k+'.zip'))) for k in 'PNX'} if not partial else {}
        z=stack.enter_context(zipfile.ZipFile(CARRY/'runs.zip'))
        previous={(r['controller'],r['arm'],r['scene']):r for r in before}
        result=[]
        for r in rows:
            key=r['run'];p=f'runs/{int(key[1:]):02}.npz'
            if r['matched']=='1':
                b=previous[r['setup'],r['grip'],r['scene']]
                prior=dict(r,clean20=b['s20_clean'],strict=next(j['p5_strict'] for j in read(dst/'pairs.csv')if j['run']==key))
                result.append(effect(5,'old'+b['order'],io.BytesIO(z.read('runs/%02d.npz'%int(b['order']))),prior))
            source=LIVE/key[0]/p if partial else io.BytesIO(archives[key[0]].read(p))
            result.append(effect(6,key,source,r))
    if not partial:assert len(result)==420
    write(dst/'touchdown.csv',result)
    groups=[]
    for phase in (5,6):
        for split in (('original',)if phase==5 else ('original','unseen','both')):
            v=[r for r in result if r['phase']==phase and (split=='both' or (split=='original')==(r['scene'][1]<'3'))]
            for setup in sorted({r['setup']for r in v}):
                pick=[r for r in v if r['setup']==setup]
                closed=[r for r in pick if r['requested_close_steps']>0 and not r['issued_close_steps']]
                groups.append(dict(phase=phase,split=split,setup=setup,n=len(pick),
                    raw_close=sum(r['raw_close_steps']>0 for r in pick),requested_close=sum(r['requested_close_steps']>0 for r in pick),
                    issued_close=sum(r['issued_close_steps']>0 for r in pick),requested_never_issued=len(closed),
                    aligning_when_requested=sum(r['attempted_while_aligning']>0 for r in closed),
                    grasp=sum(r['grasp']for r in pick),lift=sum(r['lift']for r in pick),clean=sum(int(r['clean20'])for r in pick)))
    write(dst/'closing.csv',groups)
    for phase in (5,6):
        for label,strict in [('all',None),('strict','1')]:
            x=[r['first_clear_mm']for r in result if r['phase']==phase and (strict is None or r['strict']==strict)and r['clean20']=='1']
            if x:print(phase,label,len(x),'first clear mm',np.round([min(x),np.median(x),max(x)],1))
if __name__=='__main__':run('--partial' in sys.argv)
