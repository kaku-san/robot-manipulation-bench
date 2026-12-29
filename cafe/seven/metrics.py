"""Phase comparisons restricted to matching scenes, models, and grip settings."""
import json,sys,statistics,collections
from .audit import read,write,save,OUT,LIVE,NAMES,LABELS,GROUPS
from .schedule import group
def total(a,m):
    return sum(int(r[m] or 0) for r in a)
def median(a,m):
    z=[float(r[m]) for r in a if r.get(m) not in (None,'')]
    return None if not z else round(statistics.median(z),3)
def percent(a,m,p):
    z=sorted(float(r[m]) for r in a if r.get(m) not in (None,''))
    if not z:return None
    return round(z[int((len(z)-1)*p)],3)
def tally(a,m):
    return str(total(a,m))+'/'+str(len(a)) if a else '—'
def key(r):
    return (r['setup'],r['scene'],r['grip'])
def get(a,**kw):
    return [r for r in a if all(str(r[k])==str(v) for k,v in kw.items())]
def pairs(a,x,y):
    v=collections.Counter((int(r[x]),int(r[y]))for r in a)
    return dict(n=len(a),left=total(a,x),right=total(a,y),both=v[1,1],neither=v[0,0],only_left=v[1,0],only_right=v[0,1])
def sliced(a,fields):
    yield 'all','all',a
    for f in fields:
        for v in sorted({r[f] for r in a}):
            yield f,v,get(a,**{f:v})
def summary(a):
    out=[]
    for phase,split,rows in a:
        for field,value,b in sliced(rows,['group','setup','model','kind','scene','grip']):
            row=dict(phase=phase,subset=split,dimension=field,value=value,n=len(b))
            for m in ('lift','hold','arrived','clean12','clean20','strict','lost_grip','tipped','dropped','spill','received','assigned'):
                el=[r for r in b if r.get(m) not in ('',None)]
                row[m]=total(el,m) if el else None
                if m=='strict':row['strict_n']=len(el)
            out.append(row)
    return out

def main():
    trials=read(OUT/'trials.csv')
    old=read(OUT/'pairs.csv')
    prev=read(OUT.parents[1]/'adapt'/'results'/'trials.csv')
    script=read(OUT/'script_pairs.csv')
    p6=read(OUT/'phase6_pairs.csv')
    c=read(OUT/'decisions.csv')
    clocks=read(OUT/'inference.csv')
    maps={key(r):r for r in trials}
    assert len(maps)==372
    prior=[]
    for r in old:
        row={k:r[k] for k in ('model','setup','scene','grip')}
        row.update({k[3:]:v for k,v in r.items()if k.startswith('p5_')})
        row.update(group=str(group(r['setup'])),kind=maps[key(r)]['kind'])
        prior.append(row)
    tables=[(5,'common120',prior)]
    for phase,a in [(6,prev),(7,trials)]:
        tables.append((phase,'common120',[r for r in a if r['matched']=='1']))
        for part in ('familiar','unseen'):
            tables.append((phase,part,get(a,split=part)))
        tables.append((phase,'common300',[r for r in a if r['group']!='7']))
        tables.append((phase,'both',a))
    write(OUT/'summary.csv',summary(tables))
    diffs=[]
    for a,ln,rn in [(old,'p5','p7'),(p6,'p6','p7'),(script,'live','script')]:
        for f,v,b in sliced(a,['model','grip','scene']+(['split','both'] if a is script else ['setup'])):
            for m in ('lift','clean12','clean20','strict'):
                eligible=[r for r in b if r[ln+'_'+m]!='' and r[rn+'_'+m]!='']
                if not eligible:continue
                diffs.append(dict(comparison=ln+'_'+rn,field=f,subset=v,metric=m,**pairs(eligible,ln+'_'+m,rn+'_'+m)))
    write(OUT/'changes.csv',diffs)
    metrics=[]
    for model in GROUPS.values():
        c0=get(clocks,model=model)
        rows=get(trials,model=model)
        metrics.append(dict(model=model,engine=rows[0]['backend'],trials=len(rows),queries=len(c0),
               median_ms=median(c0,'ms'),p95_ms=percent(c0,'ms',.95),median_apply_ms=median(c0,'age_ms'),
               p95_apply_ms=percent(c0,'age_ms',.95),late_ticks=total(rows,'late_ticks'),ticks=total(rows,'steps')))
    write(OUT/'timing.csv',metrics)
    choices=collections.defaultdict(list)
    for d in c:choices[d['run']].append(d)
    info=[]
    for f,v,b in sliced(get(trials,assigned=1),['group','setup','split']):
        cmds=[d for r in b for d in choices[r['run']]]
        info.append(dict(dimension=f,value=v,n=len(b),received=total(b,'received'),no_reply=len(b)-total(b,'received'),
                         clean20=total(b,'clean20'),first_s=median(b,'first_decision_s'),decisions=len(cmds),
                         pick_place=sum(json.loads(d['decision']).get('grip')=='PICK_PLACE' for d in cmds if d['decision'].startswith('{')),
                         commands_with_weight=total(b,'decisions_with_weight'),median_age_ms=median(cmds,'frame_age_ms')))
    write(OUT/'supervision.csv',info)
    diag=[]
    for f,v,b in sliced(get(trials,tracked=1),['split','kind','scene','group','grip']):
        diag.append(dict(dimension=f,value=v,n=len(b),**{m:total(b,m)for m in ['lift','hold','lost_grip','arrived','release','clear','clean20','strict','spill']},
                    remembered=sum(int(r['retained'])>0 for r in b),forecast=sum(int(r['forecast'])>0 for r in b),
                    braked=sum(int(r['brakes'])>0 for r in b),weighed=sum(bool(r['estimate_g']) for r in b),
                    median_estimate_g=median(b,'estimate_g'),median_abs_error_g=median(b,'abs_error_g')))
    write(OUT/'diagnosis.csv',diag)
    print('Paired comparisons',*[r for r in diffs if r['metric']=='clean20' and r['field']=='all'])
if __name__=='__main__':main()
