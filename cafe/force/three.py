"""Three matched snapshots per trial. Never duplicate the six shared Astra trials."""
import csv
import json
import numpy as np
from tracking.report import FIELDS, ORDER, table

def lookup(file):
    with file.open() as f:
        return {r["trial"]:r for r in csv.DictReader(f)}

def combine(files,folder,baseline,rows):
    previous=lookup(baseline/'matched.csv')
    still=lookup(baseline/'retention.csv')
    current=lookup(folder/'retention.csv') if (folder/'retention.csv').exists() else {}
    triplets=[];sensors=[];forces=[];travel=[]
    for file,row in zip(files,rows,strict=True):
        key=row['trial']
        other=previous[key]
        assert all(str(row[k])==other[k] for k in ['initial_sha256','controller','scene','changed'])
        rec={k:row[k] for k in ['trial','controller','scene','initial_sha256','changed']}
        for suffix in [str(sec)+'_'+field for sec in [12,20] for field in FIELDS]+['_one_second','_longest_s']:
            assert float(other['now'+suffix])==row['before'+suffix]
            cast=float if suffix=='_longest_s' else int
            for p,value in enumerate([other['before'+suffix],other['now'+suffix],row['now'+suffix]],1):
                rec[f'p{p}_'+suffix.lstrip('_')]=cast(value)
        triplets.append(rec)
        if not row['changed']:continue
        with np.load(file,allow_pickle=False) as z:
            r=json.loads(z['report'].item())
            modes,x,t,req=z['mode'],z['aux'],z['trace'],z['requested']
        names=[e['event'] for e in r['events']]
        a=np.array(r['effort'],dtype=float)
        on=np.isfinite(a[:,0])
        def val(v):return round(float(v),4) if np.isfinite(v) else None
        # The blue surface is on the positive-y side. Count upright
        # movement only with both fingers on the target. Crossing the seam
        # or entering the release zone is not a placement.
        ready=np.isin(modes,['transport','lower','level'])
        level=(x[:,1]==2)&(x[:,0]<15)&(t[:,9]>25)
        pos=np.flatnonzero(ready&level)
        opening=(req[:,6]<0)&ready
        inside=(a[:,6]==1)&ready
        delivery=bool(len(pos) and np.any(t[pos,8]>0))
        travel.append(dict(trial=key,transport_ticks=int(np.sum(modes=='transport')),
              remaining_after_first_transport_s=val(20-t[ready,1][0]) if ready.any() else None,
              first_y_mm=val(t[pos[0],8]) if len(pos) else None,
              best_y_mm=val(max(t[pos,8])) if len(pos) else None,
              level_on_positive_side=int(delivery),ticks_open=int(opening.sum()),
              ticks_in_zone=int(inside.sum()),open_in_zone=int((inside&opening).sum()),
              peak_run_of_open_in_zone=max((len(run) for run in ''.join('1' if a else '0' for a in (inside&opening)).split('0')),default=0),
              start_lowering=int('place_requested' in names),clear=int('clearance_verified' in names),
              clean=row['now20_clean']))
        for i in range(len(t)):
            sensors.append(dict(trial=key,tick=i+1,pre_sim_s=i/20,mode=modes[i],
                target_N=val(a[i,0]),left_normal_before_N=val(a[i,1]),right_normal_before_N=val(a[i,2]),
                left_motor_closing_after_N=val(a[i,3]),right_motor_closing_after_N=val(a[i,4]),
                height_aim_mm=val(a[i,5]),in_release_zone=int(a[i,6]),requested_x_mm=val(a[i,7]),requested_y_mm=val(a[i,8]),
                width_before_mm=val(x[i,2]),target_fingers_after=int(x[i,1]),settled_ticks_after=int(t[i,12])))
        contacted=on & np.all(np.array(r['history'])[:,:2]==1,axis=1)
        forces.append(dict(trial=key,ticks=int(on.sum()),touch_ticks=int(contacted.sum()),
            target_min_N=val(np.min(a[contacted,0])) if contacted.any() else None,
            target_max_N=val(np.max(a[contacted,0])) if contacted.any() else None,
            target_changes=int(np.sum((abs(np.diff(a[:,0]))>.01) & contacted[1:] & contacted[:-1])),
            median_left_N=val(np.median(a[contacted,1])) if contacted.any() else None,
            median_right_N=val(np.median(a[contacted,2])) if contacted.any() else None,
            hold_pass=int('hold_passed' in names),move=int('speed_stage' in names),
            set_down=int('place_requested' in names),opened=int('release' in names),
            verified_clear=int('clearance_verified' in names),withdrew=int('withdraw' in modes),
            placed=row['now20_placed'],clean=row['now20_clean']))
        assert forces[-1]['withdrew']<=forces[-1]['verified_clear']<=forces[-1]['opened']
        for metric in ['proof','level_2s','bilateral_2s','hand_still_2s','item_still_2s']:
            assert still[key]['p2_'+metric]==current[key]['p2_'+metric]
            for phase in (1,2,3):
                name=f'p{phase}_{metric}'
                rec[name]=int((still if phase==1 else current)[key][name])
        for phase,source in [(2,still),(3,current)]:
            for field in ['hold_pass','warned','slow','medium','full']:
                rec[f'p{phase}_{field}']=int(source[key][field])
        rec['p3_open']=forces[-1]['opened']
        rec['p3_clear']=forces[-1]['verified_clear']
    fields=list(dict.fromkeys(k for row in triplets for k in row))
    table(folder/'triples.csv',[{k:r.get(k) for k in fields} for r in triplets])
    table(folder/'effort.csv',sensors)
    table(folder/'forces.csv',forces)
    table(folder/'travel.csv',travel)
    out=[]
    def add(name,predicate):
        selection=[r for r in triplets if predicate(r)]
        if not selection:return
        data=dict(group=name,n=len(selection))
        for k in fields:
            if not k.startswith('p') or k.endswith('longest_s'):continue
            data[k]=sum(r[k] for r in selection) if all(k in r for r in selection) else None
        for ref in (1,2):
            for metric in ('one_second','level_2s','20_clean'):
                key='p3_'+metric
                diff=[r[key]-r[f'p{ref}_'+metric] for r in selection if key in r]
                for label,sign in [('gain',1),('loss',-1)]:
                    data[f'{label}_vs_{ref}_{metric}']=diff.count(sign) if len(diff)==len(selection) else None
        out.append(data)
    for c in ORDER:add(c,lambda r:r['controller']==c)
    for c in '0123':add('all_'+c,lambda r:r['controller'].endswith(c))
    add('guarded',lambda r:r['changed'])
    add('unchanged',lambda r:not r['changed'])
    for prefix,label in [('B','bottles'),('C','cups')]:
        add(label,lambda r:r['changed'] and r['scene'].startswith(prefix))
    add('all',lambda r:True)
    table(folder/'three.csv',out)
