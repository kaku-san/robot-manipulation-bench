"""Pair Phase 3 with the frozen Phase 2 study and verify individual recoveries.
Run from the cafe root after tracking.report. No inference or network required.
"""
import json, argparse
from pathlib import Path
from collections import Counter
import numpy as np
from tracking.report import load_npz, table, ORDER, save, FIELDS

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'work'/'force'
BASE=HERE.parent/'hold'/'results'
OUT=HERE/'results'
NAMES=['Original timing','Timing fix','Adaptive grip','Adaptive grip + Astra','Direct Astra + grip']
STEPS='first_squeeze two_pad_hold verified contact_loss no_pinch probe_failed rescan reclosed repinched reverified set_down released clean_after_reclose'.split()

def validate(path):
    r,d,q,t,x,u,p,w,modes=load_npz(path)
    events=r['events']
    n=len(t)
    assert r['phase']=='force3'
    if not r['tracked']:
        assert not events and not r['history'] and not r['touch_mm']
        return r
    force=np.array(r['effort'],dtype=float)
    assert force.shape==(n,9) and np.isfinite(force[:,1:7]).all()
    assert np.all(force[:,1:3]>=0.) and np.max(np.abs(force[:,3:5]))<=20.001
    powered=np.isfinite(force[:,0])
    assert np.all((force[powered,0]>=2.5)&(force[powered,0]<=8.))
    assert np.all(u[powered,6]>0)
    assert np.all(powered[np.isin(modes,['close','confirm','test_lift','still','transport','slip_brake','lower'])])
    h=np.array(r['history'])
    assert h.shape==(n,6)
    assert np.all(h[:,3]<=2) and np.all(h[:,4]<=3)
    assert np.array_equal(h[:,:2],[[int(z is not None) for z in pair] for pair in r['touch_mm']])
    assert np.all(np.diff(h[:,3:5],axis=0)>=0)
    assert int(h[-1,4])==sum(modes=='close')==sum(e['event']=='close_requested' for e in events)
    # Every sideways transport command must follow a passed lift test.
    active=(modes=='transport')
    assert np.all(h[active,:3]==1)
    assert np.all(u[active,6]>0)
    assert np.all(np.linalg.norm(u[active,:2],axis=1)<=.50001)
    assert np.all(u[modes=='test_lift',:2]==0)
    motion=np.asarray(r['motion'],dtype=float)
    assert motion.shape==(n,6)
    assert np.all(np.linalg.norm(u[active,:2],axis=1)<=motion[active,2]+1e-6)
    assert np.all(motion[active,0]==40) and np.all(motion[active,1]==0)
    dwell=np.isin(modes,['still','slip_brake'])
    assert np.all(u[dwell,6]>0) and np.all(motion[dwell,2]==0)
    assert np.all(np.linalg.norm(u[dwell,:2],axis=1)<=.090001)
    verified=False
    for e in events:
        i=e['step']-1
        assert 0<=i<n
        name=e['event']
        if name=='two_pads':
            assert np.all(h[i-2:i+1,:2]==1) and np.all(x[i-2:i+1,2]>9)
        if name=='verified':
            assert i>=3 and np.all(h[i-3:i+1,:2]==1)
            assert e['rise']>=32 and e['touch_rise']>=24 and abs(e['rise']-e['touch_rise'])<=12.01
            assert h[i,2]==1
            verified=True
            start=i
            assert modes[i]=='still' and motion[i,0]==0
        if name=='hold_passed':
            assert verified and i>=start+40 and motion[i,0]==40
            assert np.all(h[i-40:i+1,:2]==1)
            assert np.all(np.linalg.norm(x[i-40:i+1,11:14]-x[start,11:14],axis=1)<=5.001)
            assert not active[start:i].any()
        if name=='speed_stage':
            assert verified and modes[i]=='transport'
            assert e['cap']==motion[i,2]==(.096,.24,.48)[e['stage']-1]
            assert motion[i,5]==1+15*(e['stage']-1)
        if name=='slip_warning':
            assert motion[i,1]==1 and modes[i]=='slip_brake'
        if name=='retry_started':
            assert e['attempt'] in (2,3) and modes[i]=='close' and h[i,3]>=1
            assert not verified
        if name in ('lost_grip','lost_lowering','no_pinch','probe_failed'):verified=False
        if name=='place_requested':
            assert verified and min(h[i-1:i+1,5])==1 and np.all(w[i-1:i+1,6]<0)
            assert np.all(force[i-1:i+1,6]==1)
        if name=='clearance_verified':
            assert i>=2 and np.all(h[i-2:i+1,:2]==0) and np.all(u[i-2:i+1,6]<0)
            assert np.all(x[i-2:i+1,2]>=min(76.,x[start,2]+4))
            assert modes[i]=='release'
        if name=='release':
            assert force[i,6] and np.all(h[i,:2])
            assert verified and h[i,5] and u[i,6]<0
        if name=='close_requested':assert u[i,6]>0
    return r

def sums(rows,tag):
    return {f:sum(r[tag+'_'+f] for r in rows) for f in FIELDS}

def paired(files,folder,baseline,final=True):
    old=json.loads((baseline/'player.json').read_bytes())['clips']
    new=json.loads((folder/'player.json').read_bytes())['clips']
    assert len(old)==78 and len(files)==len(new)
    if final:assert set(old)==set(new)
    previous=json.loads((baseline/'audit.json').read_bytes())['frames_by_scene']
    rows=[];logs=[];bytrial={};holds=[]
    for f in files:
        r=validate(f)
        code,scene=r['code'],r['case']
        key=code+'-'+scene
        earlier=old[key]['row'];now=new[key]['row']
        assert previous[scene]==earlier['initial']==now['initial']==r['initial'],key
        assert earlier['model']==r['model'] and earlier['scene']==scene
        row=dict(trial=key,controller=code,scene=scene,changed=int(r['tracked']),initial_sha256=r['initial'])
        for sec in (12,20):
            for col in FIELDS:
                for name,source in (('before',earlier),('now',now)):
                    row[f'{name}{sec}_{col}']=int(source[f's{sec}_{col}'])
        # Count actual, consecutive evaluator contacts. These durations are
        # independent of the local controller's contact-based verification flag.
        events=r['events'];bytrial[key]=events
        for label,entry in [('before',earlier),('now',now)]:
            row[label+'_longest_s']=round(entry['max_stable_steps']/20,2)
            row[label+'_one_second']=int(entry['max_stable_steps']>=20)
        seq=new[key]['values']
        with np.load(f,allow_pickle=False) as z:
            trace=z['trace']
            aux=z['aux']
        for j,e in enumerate(events):
            if e['event']!='verified':continue
            start=e['step']-1
            stop=next((z for z in events[j+1:] if z['event'] in ('lost_grip','lost_lowering','release')),None)
            end=stop['step']-1 if stop else len(seq)
            longest=0;level=0
            for v in seq[start:end]:
                level=level+1 if v[5]>0 else 0
                longest=max(level,longest)
            # The sensor event precedes the command for that step, so the
            # latest physical state belongs to the previous step. Include it.
            segment=trace[start-1:end]
            def peak_xy(col):
                delta=segment[:,col:col+2]-segment[:1,col:col+2]
                return round(float(np.linalg.norm(delta,axis=1).max()),2)
            holds.append(dict(trial=key,attempt=e['attempt'],verified_at_s=round(start/20,2),
                 until=stop['event'] if stop else 'trial_end',until_s=round(end/20,2),
                 duration_s=round((end-start)/20,2),longest_level_after_check_s=round(longest/20,2),
                 contact_before_check=seq[start-1][4] if start else None,
                 tilt_before_check_deg=seq[start-1][3] if start else None,
                 height_before_check_mm=seq[start-1][9] if start else None,
                 true_target_fingers_at_check=int(aux[start-1,1]),
                 true_target_fingers_at_end=int(aux[end-1,1]),
                 actual_tilt_at_end_deg=round(float(aux[end-1,0]),2),
                 width_at_end_mm=round(float(aux[end,2]),2) if end<len(aux) else None,
                 peak_hand_distance_xy_mm=peak_xy(4),peak_item_distance_xy_mm=peak_xy(7),
                 item_y_at_end_mm=round(float(trace[end-1,8]),2),
                 hand_y_at_end_mm=round(float(trace[end-1,5]),2),
                 clean_20s=row['now20_clean']))
        for e in events:
            logs.append(dict(trial=key,step=e['step'],time_s=round((e['step']-1)/20,2),attempt=e['attempt'],
                         event=e['event'],cause=e.get('cause'),during=e.get('during'),stage=e.get('stage'),cap=e.get('cap'),rise_mm=e.get('rise'),touch_rise_mm=e.get('touch_rise'),width_mm=e.get('opening')))
        def has(*labels,retry=False):
            return int(any(e['event'] in labels and (not retry or e['attempt']>=2) for e in events))
        if r['tracked']:
            row.update(first_squeeze=has('close_requested'),two_pad_hold=has('two_pads'),verified=has('verified'),
                contact_loss=has('lost_grip','lost_lowering'),no_pinch=has('no_pinch'),probe_failed=has('probe_failed'),
                rescan=has('rescan'),reclosed=has('retry_started'),repinched=has('two_pads',retry=True),
                reverified=has('verified',retry=True),set_down=has('place_requested'),released=has('release'),
                clean_after_reclose=int(has('retry_started') and row['now20_clean']))
            assert row['reverified']<=row['repinched']<=row['reclosed']<=row['rescan']
            assert row['clean_after_reclose']<=row['reverified']
        else:row.update(dict.fromkeys(STEPS,None))
        rows.append(row)
    table(folder/'matched.csv',rows);table(folder/'events.csv',logs);table(folder/'holds.csv',holds)
    from .stability import summarize
    summarize(files,folder,baseline)
    from .three import combine
    combine(files,folder,baseline,rows)
    def aggregate(name,subset):
        result=dict(controller=name,n=len(subset),changed=sum(r['changed'] for r in subset))
        for sec in (12,20):
            for tag in ('before','now'):
                k=tag+str(sec)
                result.update({k+'_'+q:v for q,v in sums(subset,k).items()})
            for col in ['clean','stable_lift','placed']:
                delta=[r[f'now{sec}_{col}']-r[f'before{sec}_{col}'] for r in subset]
                result[f'gained{sec}_{col}']=delta.count(1)
                result[f'lost{sec}_{col}']=delta.count(-1)
        for tag in ('before','now'):
            result[tag+'_one_second']=sum(r[tag+'_one_second'] for r in subset)
        for k in STEPS:result[k]=sum(r[k] or 0 for r in subset) if result['changed'] else None
        return result
    groups=[]
    for code in ORDER:
        subset=[r for r in rows if r['controller']==code]
        if subset:groups.append(aggregate(code,subset))
    for family in '0123':
        subset=[r for r in rows if r['controller'].endswith(family)]
        if subset:groups.append(aggregate('all_'+family,subset))
    for label,rule in [('guarded',lambda r:r['changed']),('unchanged',lambda r:not r['changed']),
                ('bottles',lambda r:r['changed'] and r['scene'].startswith('B')),
                ('cups',lambda r:r['changed'] and r['scene'].startswith('C'))]:
        subset=[r for r in rows if rule(r)]
        if subset:groups.append(aggregate(label,subset))
    table(folder/'phase3.csv',groups)
    save(folder/'checks.json',dict(pairs=len(rows),by_group=groups,events=bytrial,
                       event_counts=dict(Counter(e['event'] for e in logs)),conditions=NAMES))
    if final:
        assert len(groups)==21
        assert sum(r['changed'] for r in rows)==42
    print('Matched',len(rows),'start images and scored trials')
    for g in groups:
        if g['controller'].startswith('all_') or g['controller'] in ('guarded','A'):
            print(g['controller'],g['n'],'clean',g['before20_clean'],g['now20_clean'],'stable',g['before20_stable_lift'],g['now20_stable_lift'],'verified/retry/reverified',g['verified'],g['reclosed'],g['reverified'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=SOURCE)
    p.add_argument('--folder',type=Path,default=OUT)
    p.add_argument('--baseline',type=Path,default=BASE)
    p.add_argument('--partial',action='store_true')
    a=p.parse_args()
    paired(sorted((a.source/'runs').glob('*.npz')),a.folder,a.baseline,not a.partial)
