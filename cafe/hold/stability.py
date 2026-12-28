"""Matched post-lift diagnostics from recorded simulator states, never controller inputs.
A trial may have multiple verified episodes. Counts by trial are logical ORs.
Physical speeds are displacements per simulator second over actual control intervals.
"""
import csv,io,json,zipfile
from collections import Counter
from statistics import median
import numpy as np
from tracking.report import save

def write(folder,name,columns,rows):
    with (folder/name).open('w',newline='') as f:
        w=csv.DictWriter(f,columns.split(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def inspect(source):
    with np.load(source,allow_pickle=False) as z:
        r=json.loads(z['report'].item())
        return r,z['trace'],z['aux'],z['mode'],z['actions']

def field(q):
    return round(float(q),3)

def study(data):
    r,t,x,mode,u=data
    key=r['code']+'-'+r['case']
    is2=r['phase']=='hold2'
    n=len(t)
    props=np.array(r.get('motion',[]),dtype=float)
    ee=t[:,4:7]
    obj=t[:,7:10]
    episodes=[];alerts=[];speeds=[]
    for j,check in enumerate(r['events']):
        if check['event']!='verified':continue
        a=check['step']-1
        assert a>0
        tail=r['events'][j+1:]
        stop=next((e for e in tail if e['event'] in ('lost_grip','lost_lowering','place_requested','release')),None)
        b=stop['step']-1 if stop else n
        events=[e for e in tail if e['step']-1<b]
        first_motion=next((i for i in range(a,b) if mode[i]=='transport' and np.linalg.norm(u[i,:2])>.001),None)
        # a is a pre-action sample. Find the first after-action reading at
        # which true contact with this specific item is no longer bilateral.
        loss=next((i for i in range(a-1,b) if x[i,1]!=2),None)
        contact_ticks=(loss-a if loss is not None else b-a)
        window=slice(a,min(b,a+40))
        sufficient=int(b-a>=40)
        keep=int(contact_ticks>=40)
        level=int(keep and np.all((t[window,9]>25)&(x[window,0]<15)))
        hd=np.linalg.norm(ee[window]-ee[a-1],axis=1)
        od=np.linalg.norm(obj[window]-obj[a-1],axis=1)
        still=int(level and np.all(hd<=5.001))
        solid=int(still and np.all(od<=5.001))
        # Independent diagnosis. Inspect the sample at proof and then
        # every tick, so already-tilted grasps count at t=0. Ties are explicit.
        fail=None
        cause=[]
        for i in range(a-1,min(b,a+40)):
            if x[i,1]!=2:cause.append('finger')
            if x[i,0]>=15:cause.append('tilt')
            if t[i,9]<=25:cause.append('height')
            if cause:
                fail=i
                break
        check_end=min(b-1,a+39) if fail is None else fail
        last=loss-1 if loss is not None else b-1
        relative=t[:,9]-t[:,6]
        dy=max(0.,float(relative[a-1]-np.min(relative[a-1:min(last+1,a+40)]))) if last>=a-1 else None
        row=dict(phase=2 if is2 else 1,trial=key,attempt=check['attempt'],proof_s=field(a/20),
            end_s=field(b/20),end=stop['event'] if stop else 'timeout',
            observed_2s=sufficient,bilateral_2s=keep,level_2s=level,hand_still_2s=still,item_still_2s=solid,
            peak_hand_mm=field(max(hd,default=0)),peak_item_mm=field(max(od,default=0)),
            until_first_gap_s=field((loss+1-a)/20) if loss is not None else None,gap_seen=int(loss is not None),
            first_failure='+'.join(cause) if cause else 'level' if sufficient else 'incomplete',
            first_failure_s=field((fail+1-a)/20) if fail is not None else None,
            hand_drift_at_check_end_mm=field(np.linalg.norm(ee[check_end]-ee[a-1])),
            peak_relative_descent_mm=field(dy) if dy is not None else None,
            first_move_s=field(first_motion/20) if first_motion is not None else None,
            hold_pass=int(any(e['event']=='hold_passed' for e in events)) if is2 else None,
            warnings=sum(e['event']=='slip_warning' for e in events) if is2 else None,
            max_stage=max((e['stage'] for e in events if e['event']=='speed_stage'),default=0) if is2 else None)
        episodes.append(row)
        for e in events:
            if e['event']!='slip_warning':continue
            i=e['step']-1
            clear=next((v for v in events if v['step']>e['step'] and v['event']=='signal_clear'),None)
            # Distinguish a signal received on or after the first contact
            # gap from a warning given when both fingers still touch.
            lead=field((loss+1-i)*50) if loss is not None else None
            alerts.append(dict(trial=key,attempt=check['attempt'],time_s=field(i/20),
                during=e['during'],cause=e['cause'],slip_mm=props[i,3] if np.isfinite(props[i,3]) else None,
                width_delta_mm=field(props[i,4]),target_fingers=int(x[i-1,1]),
                lead_to_first_gap_ms=lead,signal_cleared=int(clear is not None),
                timing='no gap observed' if lead is None else 'before first gap' if lead>0 else 'at or after first gap'))
        for i in range(a,b):
            if mode[i]!='transport':continue
            stage=(.096,.24,.48).index(props[i,2])+1 if is2 else 0
            speeds.append(dict(phase=2 if is2 else 1,trial=key,attempt=check['attempt'],time_s=field(i/20),
                stage=stage,limit_pct=(100,20,50,100)[stage],command_norm=field(np.linalg.norm(u[i,:2])),
                hand_xy_mm_s=field(np.linalg.norm(ee[i,:2]-ee[i-1,:2])*20),
                item_xy_mm_s=field(np.linalg.norm(obj[i,:2]-obj[i-1,:2])*20),
                bilateral_both_ends=int(np.all(x[i-1:i+1,1]==2))))
    return episodes,alerts,speeds

def summarize(files,out,baseline):
    trials=[];all_eps=[];all_sp=[];all_w=[];profiles={};example=[]
    with zipfile.ZipFile(baseline/'runs.zip') as previous:
        for f in files:
            new=inspect(f)
            r=new[0]

            key=r['code']+'-'+r['case']
            old=inspect(io.BytesIO(previous.read('runs/'+f.name)))
            assert all(old[0][k]==r[k] for k in ('code','case','initial','model'))
            def trace(source):
                report,t,x,mode,u=source
                # Hand speed over each completed control tick, before → after.
                speed=np.linalg.norm(t[:,4:6]-x[:,11:13],axis=1)*20
                return np.rint(speed).astype(int).tolist()
            profiles[key]=dict(old=trace(old),new=trace(new),modes=new[3].tolist(),
                cap=[None if a[2] is None else round(100*a[2]/.48) for a in r["motion"]])
            if key=='X3-C2':
                # One row per control interval, pre-command sensors and
                # post-command evaluation kept explicitly separate.
                _,t,x,m,_=new
                for i,(state,pre) in enumerate(zip(r['motion'],x)):
                    example.append(dict(start_s=i/20,opening_before_mm=field(pre[2]),hold_ticks=state[0],
                        brake=state[1],mode=m[i],end_s=(i+1)/20,contacts_after=int(pre[1]),
                        height_after_mm=field(t[i,9]),tilt_after_deg=field(pre[0]),
                        consecutive_level_after_s=field(pre[3]/20)))
            if not r['tracked']:continue
            row=dict(trial=key,controller=r['code'],object='bottle' if r['case'].startswith('B') else 'cup')
            for source,prefix in [(old,'p1_'),(new,'p2_')]:
                ep,alerts,speeds=study(source)
                all_eps.extend(ep);all_sp.extend(speeds);all_w.extend(alerts)
                row[prefix+'proof']=int(bool(ep))
                for metric in ['bilateral_2s','level_2s','hand_still_2s','item_still_2s']:
                    row[prefix+metric]=int(any(e[metric] for e in ep))
                row[prefix+'clean']=int(source[0]['final']['clean'])
            row.update(hold_pass=int(any(e['hold_pass'] for e in ep)),warned=int(bool(alerts)),
                early=int(any(e['timing']=='before first gap' for e in alerts)),
                cleared=int(any(e['signal_cleared'] for e in alerts)),
                lost_before_pass=int(any(e['end']=='lost_grip' and not e['hold_pass'] for e in ep)),
                slow=int(any(e['max_stage']>=1 for e in ep)),medium=int(any(e['max_stage']>=2 for e in ep)),
                full=int(any(e['max_stage']>=3 for e in ep)))
            trials.append(row)
    if example:write(out,"ivory.csv"," ".join(example[0]),example)
    save(out/"profiles.json",profiles)
    if not trials:return
    write(out,'retention.csv',' '.join(trials[0]),trials)
    write(out,'stability.csv','phase trial attempt proof_s end_s end observed_2s bilateral_2s level_2s hand_still_2s item_still_2s peak_hand_mm peak_item_mm until_first_gap_s gap_seen first_failure first_failure_s hand_drift_at_check_end_mm peak_relative_descent_mm first_move_s hold_pass warnings max_stage',all_eps)
    write(out,'speeds.csv','phase trial attempt time_s stage limit_pct command_norm hand_xy_mm_s item_xy_mm_s bilateral_both_ends',all_sp)
    write(out,'warnings.csv','trial attempt time_s during cause slip_mm width_delta_mm target_fingers lead_to_first_gap_ms signal_cleared timing',all_w)
    groups={}
    for name in ['all','bottle','cup','A','2','3','P2','P3','N2','N3','X2','X3']:
        subset=[v for v in trials if name in ('all',v['object'],v['controller'],v['controller'][-1])]
        groups[name]=dict(n=len(subset),**{k:sum(v[k] for v in subset) for k in list(trials[0])[3:]})
    rates=[]
    for stage in range(4):
        samples=[s for s in all_sp if s['stage']==stage and s['bilateral_both_ends']]
        rates.append(dict(stage=stage,trials=len(set(s['trial'] for s in samples)),ticks=len(samples),
            hand_median_mm_s=field(median(s['hand_xy_mm_s'] for s in samples)) if samples else None,
            item_median_mm_s=field(median(s['item_xy_mm_s'] for s in samples)) if samples else None))
    save(out/'stability.json',dict(groups=groups,speeds=rates,
        first_failures={str(k):dict(Counter(e['first_failure'] for e in all_eps if e['phase']==k)) for k in (1,2)},
        leads=dict(Counter(w['timing'] for w in all_w)),causes=dict(Counter(w['cause'] for w in all_w)),
        warnings_by_phase=dict(Counter(w['during'] for w in all_w))))
