"""Phase-to-phase speed and planner comparisons, keeping the original mix of scenes.
Also compare how much of a supervised pair's executed action history is identical."""
from .audit import read,write,CARRY,LIVE,OUT
from .analyze import q,total
from contextlib import ExitStack
import io,zipfile,sys,numpy as np

def compare(partial=False):
    dst=LIVE if partial else OUT
    trials=read(dst/'trials.csv')
    byid={v['run']:v for v in trials}
    prev=read(CARRY/'diagnosis.csv')
    old={v['trial']+'.'+v['law']:v for v in prev}
    lookup={v['run']:v['setup']+'-'+v['scene']+'.'+v['grip']for v in trials if v['matched']=='1'}
    prev_inf=read(CARRY/'calls.csv');inf=read(dst/'inference.csv')
    times=[]
    for model in ('pi05','versal9b','versal16b'):
        subset={k:i for k,i in lookup.items()if byid[k]['model']==model}
        if not subset:continue
        before=[v for v in prev_inf if v['id']in subset.values()]
        after=[v for v in inf if v['run']in subset]
        if not partial:assert len(subset)==36 and {v['id']for v in before}==set(subset.values())
        for phase,v,t in [(5,before,'compute_ms'),(6,after,'ms')]:
            times.append(dict(model=model,n=len(subset),phase=phase,batches=len(v),p50_ms=q([r[t] for r in v]),p95_ms=q([r[t] for r in v],.95),
                       median_age_ms=q([r['age_ms']for r in v]),p95_age_ms=q([r['age_ms']for r in v],.95)))
    write(dst/'paired_speed.csv',times)
    planners=[]
    for name in ('A','P3','N3','X3','all VLA'):
        chosen={k:j for k,j in lookup.items()if (byid[k]['setup']==name or (name=='all VLA' and byid[k]['group']=='3'))}
        if not chosen:continue
        seq=[(old[j]['first_applied_s'],old[j]['first_close_s'],old[j]['live_commands']) for j in chosen.values()]
        new=[(byid[k]['first_decision_s'],byid[k]['first_close_s'],byid[k]['commands'])for k in chosen]
        for ph,z in enumerate([seq,new],5):
            valid=[float(t)for t,c,n in z if t!='']
            related=[float(t)<float(c) for t,c,n in z if c!='' and t!='']
            planners.append(dict(setup=name,phase=ph,n=len(z),received=len(valid),median_first_s=q(valid),received_and_closed=len(related),
                                 before_close=sum(related),applied_commands=sum(int(n)for t,c,n in z)))
    write(dst/'paired_astra.csv',planners)
    contrasts=[]
    with ExitStack()as stack:
        zips={} if partial else {k:stack.enter_context(zipfile.ZipFile(OUT/(k+'.zip')))for k in 'PNX'}
        def trajectory(key):
            path=f'runs/{int(key[1:]):02}.npz'
            src=LIVE/key[0]/path if partial else io.BytesIO(zips[key[0]].read(path))
            with np.load(src,allow_pickle=False)as f:
                return f['actions'],f['requested'],f['trace'],f['mode']
        for r in read(dst/'supervision.csv'):
            solo,assisted=r['solo'],r['astra']
            a,b,t,m=trajectory(solo);x,y,u,n=trajectory(assisted)
            count=min(len(a),len(x))
            def first(v):
                j=np.flatnonzero(v)
                return int(j[0])/20 if len(j)else None
            def compare_vectors(s,o,eps):return np.any(np.abs(s[:count]-o[:count])>eps,axis=1)
            mask=compare_vectors(a,x,1e-6);first_diff=first(mask)
            time=byid[assisted]['first_decision_s']
            contrasts.append(dict(solo=solo,with_astra=assisted,model=r['model'],scene=r['scene'],grip=r['grip'],overlap_steps=count,
                 identical_steps=count-int(mask.sum()),first_request_diff_s=first(compare_vectors(b,y,1e-6)),first_action_diff_s=first_diff,
                 first_item_diff_over_1mm_s=first(np.linalg.norm(t[:count,7:10]-u[:count,7:10],axis=1)>1.),
                 plan_at_s=time,differed_before_plan=int(first_diff is not None and first_diff<float(time)) if time else None,
                 solo_pass=r['solo_clean'],assisted_pass=r['astra_clean']))
    if contrasts:write(dst/'motion_pairs.csv',contrasts)
    if not partial:assert len(contrasts)==108
    print([r for r in planners if r['setup'] in ['all VLA','A']])
if __name__=='__main__':compare('--partial'in sys.argv)
