"""Render paired, held-out, latency, supervision and first-weighing summaries."""
from pathlib import Path
import json, csv, sys, re, numpy as np
from .audit import OUT,LIVE,CARRY,read,write,save,NAMES,MASS,old
from .schedule import GROUPS,LABELS
def num(r,k):return int(r[k] or 0)
def total(v,k):return sum(num(r,k) for r in v)
def q(v,p=.5):
    if not v:return None
    return round(float(np.quantile(list(map(float,v)),p)),3)
def summ(v):
    r=dict(n=len(v))
    for k in 'lift hold arrived placed clean12 clean20 strict verified lost_grip dropped tipped assigned received spill'.split():
        use=[a for a in v if a[k]!='' and (k not in ('hold','arrived','lost_grip') or a['tracked']=='1')]
        r[k]=total(use,k) if use else None
    r['tracked']=total(v,'tracked');r['estimated']=sum(bool(a['estimate_g']) for a in v)
    return r
def rows_for(data,name):
    out=[]
    for tag,subset in [('all',data)]+[(f'{k}={x}',[r for r in data if r[k]==x]) for k in ['group','setup','kind','scene','grip','model']for x in sorted({r[k]for r in data})]:
        out.append(dict(subset=name,filter=tag,**summ(subset)))
        if name=='phase5' or out[-1]['tracked']==0:out[-1]['estimated']=None
    return out

def summarize(partial=False):
    dst=LIVE if partial else OUT
    data=read(dst/'trials.csv')
    oldrows=old()
    phase5=[]
    known=[r for r in data if r['split']=='familiar']
    new=[r for r in data if r['split']=='unseen']
    paired=[r for r in known if r['matched']=='1']
    for r in paired:
        v=dict(r)
        b=oldrows[r['setup'],r['scene'],r['grip']]
        for k in b:v[k]=str(b[k])
        if not num(r,'tracked'):v['verified']=v['strict']=''
        for k in ('placed','assigned','received','lost_grip','dropped','tipped','spill','hold','estimate_g'):v[k]=''
        phase5.append(v)
    out=[]
    for name,subset in [('phase5',phase5),('paired',paired),('familiar',known),('unseen',new),('both',data),('tracked',[r for r in data if r['tracked']=='1'])]:
        if subset:out.extend(rows_for(subset,name))
    write(dst/'summary.csv',out)
    oldtimes={r['model']:r for r in read(CARRY/'latency.csv')}
    current=read(dst/'inference.csv')
    speeds=[]
    for name,v in oldtimes.items():
        batch=[r for r in current if r['model']==name]
        if not batch:continue
        ms=[r['ms'] for r in batch];age=[r['age_ms'] for r in batch]
        speeds.append(dict(model=name,used=len(ms),old_p50_ms=v['compute_p50_ms'],new_p50_ms=q(ms),p95_ms=q(ms,.95),
            old_age_ms=v['age_p50_ms'],new_age_ms=q(age),p95_age_ms=q(age,.95),ratio=round(float(v['compute_p50_ms'])/q(ms),3)))
    if speeds:write(dst/'speed.csv',speeds)
    wt=[]
    for i,s in enumerate(NAMES):
        rows=[r for r in data if r['scene']==s and num(r,'tracked')]
        if not rows:continue
        knownmass=[r for r in rows if r['estimate_g']]
        wt.append(dict(scene=s,true_g=MASS[i],attempts=len(rows),readings=len(knownmass),estimate_median=q([r['estimate_g']for r in knownmass]),
            median_error_g=q([r['abs_error_g']for r in knownmass]),lift=total(rows,'lift'),strict=total(rows,'strict'),clean=total(rows,'clean20')))
    if wt:write(dst/'payload.csv',wt)
    cams=read(dst/'decisions.csv')
    early={}
    for k in GROUPS:
        f=LIVE/k/'early.log'
        if f.is_file():
            for line in f.read_text().splitlines():
                if line.startswith('EARLY '):
                    _,j,t,packet,_=line.split()
                    early[k+f'{int(j):03}']=packet
    if early:save(dst/'early.json',early)
    elif (dst/'early.json').exists():early=json.loads((dst/'early.json').read_text())
    planners=[]
    for r in data:
        if not num(r,'assigned'):continue
        requests=[a for a in cams if a['run']==r['run']]
        planners.append({**{k:r[k]for k in ['run','setup','scene','grip','split','commands','received','first_close_s','first_decision_s','first_before_close','request_changed','first_weigh_s','decisions_with_weight','supervisor_finger_changes','local_finger_changes','clean12','clean20','strict']},
            'early_packet':int(r['run']in early),'early_used':int(bool(requests and requests[0]['packet']==early.get(r['run']))),
            'age_ms':requests[0]['frame_age_ms'] if requests else None,
            'conditional':int(any('PICK_PLACE'in a['decision'] for a in requests))})
    if planners:write(dst/'astra.csv',planners)
    bykey={(r['setup'],r['scene'],r['grip']):r for r in data};contrast=[]
    for r in data:
        if r['group'] not in ('3','6'):continue
        a=bykey.get((r['setup'][0]+('2' if r['group']=='3' else '1'),r['scene'],r['grip']))
        if not a:continue
        assert a['initial']==r['initial']
        contrast.append(dict(model=r['model'],split=r['split'],scene=r['scene'],grip=r['grip'],pair=r['configuration'],solo=a['run'],astra=r['run'],
            received=r['received'],solo_clean=a['clean20'],astra_clean=r['clean20'],solo_strict=a['strict'],astra_strict=r['strict']))
    if contrast:write(dst/'supervision.csv',contrast)
    if not partial:
        assert len(contrast)==108 and len(data)==300 and len(wt)==12
    for s in ('phase5','paired','familiar','unseen','both'):
        v=next((v for v in out if v['filter']=='all' and v['subset']==s),None)
        if v:print(s,*[v[k]for k in ['n','clean12','clean20','strict','received']])
if __name__=='__main__':summarize('--partial' in sys.argv)
