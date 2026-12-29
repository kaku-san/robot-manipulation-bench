"""Reconcile switches, bottlenecks, command timing, fixed/adaptive contrasts.
Counts are descriptive. Never pool a new policy with historical results."""
from .audit import read,write,save,LIVE,OUT
from .analyze import q,total,num
from collections import Counter
import sys

def calc(dst):
    data=read(dst/'trials.csv');paired=read(dst/'pairs.csv')
    commands=read(dst/'decisions.csv')
    planners=read(dst/'astra.csv')
    pool=[r for r in data if num(r,'tracked')]
    def subset(a,k):return [r for r in a if num(r,k)]
    def diff(rows,a,b):
        pairs=[(num(r,a),num(r,b))for r in rows if r[a]!='' and r[b]!='']
        return dict(n=len(pairs),before=sum(i for i,j in pairs),after=sum(j for i,j in pairs),
           added=pairs.count((0,1)),lost=pairs.count((1,0)),kept=pairs.count((1,1)),neither=pairs.count((0,0)))
    intra={};swaps=[]
    for r in pool:
        intra.setdefault((r['setup'],r['scene']),{})[r['grip']]=r
    for (setup,s),v in intra.items():
        if len(v)!=2:continue
        a,b=v['fixed'],v['adaptive']
        assert a['initial']==b['initial']
        row=dict(setup=setup,scene=s,kind=a['kind'],split=a['split'],fixed=a['run'],adaptive=b['run'])
        for k in ('lift','hold','arrived','lost_grip','clean12','clean20','strict'):
            row['fixed_'+k]=a[k];row['adaptive_'+k]=b[k]
        swaps.append(row)
    if swaps:write(dst/'grips.csv',swaps)
    contrasts=[]
    for name,v,left,right in [('P5 to P6',paired,'p5_','p6_'),('Fixed to adaptive',swaps,'fixed_','adaptive_')]:
        for group,h in [('all',v)]+[(k+'='+s,[r for r in v if r[k]==s])for k in ('kind','setup')for s in sorted({i[k] for i in v})]:
            for m in ('lift','arrived','clean12','clean20','strict'):
                d=diff(h,left+m,right+m)
                if d['n']:contrasts.append(dict(comparison=name,subset=group,metric=m,**d))
    write(dst/'changes.csv',contrasts)
    diag=[]
    for name,v in [('all',pool),('original five only',subset(pool,'matched'))]+[(k+'='+s,[r for r in pool if r[k]==s])for k in ('kind','setup','scene','group','split','grip') for s in sorted({i[k]for i in pool})]:
        if not v:continue
        m=[r for r in v if r['estimate_g']]
        stages=Counter()
        for r in v:
            fail=next((k for k in ['lift','hold','arrived','release','clear','clean20','strict']if not num(r,k)),'pass')
            stages[fail]+=1
        assert sum(stages.values())==len(v)
        diag.append(dict(subset=name,n=len(v),**{'first_missing_'+t:stages[t] for t in ['lift','hold','arrived','release','clear','clean20','strict']},
           strict_path=stages['pass'],strict=total(v,'strict'),clean=total(v,'clean20'),grip_lost_any=total(v,'lost_grip'),spill_trials=sum(num(r,'spill')>0 for r in v),
           estimates=len(m),median_bias_g=q([float(r['estimate_g'])-int(r['true_g']) for r in m]),median_error_g=q([r['abs_error_g']for r in m]),
           local_arm_ticks=total(v,'local_motion_changes'),local_finger_ticks=total(v,'local_finger_changes'),ticks=total(v,'steps')))
    write(dst/'diagnosis.csv',diag)
    timing=[]
    for g in ('all','3','4','6','P3','N3','X3','P6','N6','X6'):
        p=[r for r in planners if g=='all' or r['setup']==g or (g=='4' and r['setup']=='A') or r['setup'].endswith(g)]
        if not p:continue
        received=subset(p,'received')
        closes=[r for r in received if r['first_close_s']!='']
        timing.append(dict(setup=g,assigned=len(p),received=len(received),no_command=len(p)-len(received),repeated=sum(num(r,'commands')>1 for r in p),
             first_median_s=q([r['first_decision_s']for r in received]),first_frame_age_ms=q([r['age_ms']for r in received]),
             conditional=total(p,'conditional'),received_and_closed=len(closes),before_close=total(closes,'first_before_close'),
             from_estimate=sum(num(r,'decisions_with_weight')>0 for r in p),changed_request=total(p,'request_changed') if g!='4' else None,
             first_came_after_weigh=sum(r['first_weigh_s']!='' and float(r['first_decision_s'])>float(r['first_weigh_s']) for r in received),
             clean_with_command=total(received,'clean20'),clean_without_command=total(p,'clean20')-total(received,'clean20')))
    write(dst/'timing.csv',timing)
    if dst==OUT:
        assert len(swaps)==96 and len(pool)==192 and len(paired)==120
        assert len(planners)==132 and len(commands)==sum(int(r['commands']) for r in planners)
    for r in diag:
        if r['subset'].startswith('kind='):print(*list(r.values())[:13])
    print(timing[0])
if __name__=='__main__':calc(LIVE if '--partial' in sys.argv else OUT)
