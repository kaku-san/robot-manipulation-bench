"""Summarize recorded trials and verify the matched starts and timing.
Run as python -m tracking.report from the directory containing cafe.py.
Use --source PATH for the directory holding runs/, hand/ and supervise/.
"""
import argparse,csv,io,json,re,zipfile,hashlib
from benchmark.supervise import control
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=HERE/'results'
DEFAULT=HERE.parents[1]/'work'/'track'
MODELS={'N':'Versal-9B','P':'π0.5-LIBERO','X':'Versal-16B'}
VARIANTS=['Original timing','Timing fix','Timing + tracking','Tracking + Astra','Direct Astra + tracking']
ORDER=[m+str(i) for m in MODELS for i in range(4)]+['A']
SCENES={'B0':'Short amber bottle','B1':'Tall blue bottle','B2':'Wide plum bottle','C0':'Coral cup','C1':'Jade cup','C2':'Wide ivory cup'}
FIELDS='grasped lifted stable_lift placed clean tipped dropped lost'.split()
LABELS='step tick_s command_s done_s hand_x hand_y hand_z object_x object_y object_z any_grasp any_lift settled lost decisions table_x'.split()
EXTRA='tilt_deg contacts width_mm consecutive_good_steps prediction_index sample_index estimated_x estimated_y estimate_available estimated_height age_steps pre_hand_x pre_hand_y pre_hand_z'.split()

def median(a):
    a=[v for v in a if v is not None]
    return round(float(np.median(a)),3) if a else None
def gap(t):return np.linalg.norm(t[...,4:6]-t[...,7:9],axis=-1)
def table(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def load_npz(f):
    with np.load(f,allow_pickle=False) as z:
        assert set(z.files)==set('report decisions queries actions raw requested mode trace aux predictions jpeg edges'.split())
        r,d,q=(json.loads(z[n].item()) for n in ('report','decisions','queries'))
        t,x,u,p,w,mode,pred=(z[n] for n in ('trace','aux','actions','raw','requested','mode','predictions'))
        edges=z['edges']
        assert edges[-1]==z['jpeg'].size and edges[0]==0 and np.all(np.diff(edges)>0) and len(edges)==1+(len(t)+4)//5
    c=r['code'];k=r['case'];S=len(t)
    assert c in ORDER and k in SCENES and S==r['final']['steps'] and 0<S<=400
    assert x.shape==(S,len(EXTRA)) and t.shape==(S,len(LABELS)) and mode.shape==(S,)
    assert np.all(t[:,0]==np.arange(1,S+1)) and np.all(np.diff(t[:,1])>0)
    assert np.all(t[:,1]<=t[:,2]) and np.all(t[:,2]<=t[:,3])
    assert all(np.isfinite(v).all() for v in [t,x,u,p,w,pred])
    assert all(v.shape==(S,7) and np.max(abs(v))<=1.0001 for v in [u,p,w])
    assert r['tracked']==(c=='A' or c[-1] in '23') and r['timed']==(c!='A' and c[-1]!='0')
    assert len(d)==r['decision_count']==t[-1,14]
    if c[-1]!='3':assert np.array_equal(w,p)
    if c!='A' and c[-1]!='3':assert not d
    if not r['tracked']:assert np.array_equal(w,u) and np.all(mode=='off')
    if c=='A':
        assert not q and not len(pred)
        if d:assert np.allclose(u[:d[0]['used'],:6],0)
    else:
        assert r['model']==dict(N='versal9b',P='pi05',X='versal16b')[c[0]]
        assert len(pred)==r['predictions']==sum('used' in a for a in q)>0
        assert pred.shape[1:]==((10,7) if c[0]=='P' else (50,13))
        for j,a in enumerate(q):
            if 'used' not in a:continue
            start=a['used']
            assert start>a['step'] and 0<=a['offset']<pred.shape[1] and x[start,4]==j and x[start,5]==a['offset']
            if not r['timed']:assert a['offset']==0
            assert a['age_ticks']==start-a['step']
            assert a['offset']<=min(a['age_ticks'],pred.shape[1]-4)
            if j==0:assert a['offset']==0
            if a['shift_mm']<2.999:assert a['offset']==0
            if j and r['timed'] and c[0]=='P' and a['shift_mm']>3.001:assert a['offset']==min(a['age_ticks'],6)
            idx=np.where((x[:,4]==j)&(x[:,5]>=0))[0]
            assert np.array_equal(x[idx,5],np.arange(a['offset'],a['offset']+len(idx)))
            if c[0]=='P':np.testing.assert_allclose(p[idx],np.clip(pred[j,x[idx,5].astype(int)],-1,1),atol=1e-6)
    for j,m in enumerate(d):
        assert m['seen']<=m['used']<S and m['received_s']<=t[m['used'],2]+.0001 and t[m['used'],14]>=j+1
    if c.endswith('3'):
        for i in range(len(t)):
            h=int(t[i,14])
            v=p[i]
            if h:
                choice=d[h-1]['command']
                v=control(v,dict(grip=choice['grip'],pace='NORMAL'),u[i-1,6] if i else -1.)
                v[:6]*=choice['pace']
            assert np.allclose(w[i],v,atol=1e-7)
    for a in q:
        step=a['step']
        if t[step,14]:assert a['instruction']==d[int(t[step,14])-1]['command']['instruction']
    assert r['late_ticks']==int(np.sum((t[:,1]-np.arange(S)/20)>.05))
    assert bool(t[-1,10])==bool(np.any(x[:,1]==2))
    assert np.all(np.diff(t[:,13])>=0)
    for label,limit in [('primary',240),('final',400)]:
        sc=r[label];n=sc['steps']
        assert n<=limit and n<=S and n>0
        if n<limit:assert sc['dropped'] or sc['placed'] or sc['elapsed']>=limit/20-.001
        assert bool(t[n-1,10])==sc['grasped'] and bool(t[n-1,11])==sc['lifted']
        assert bool(t[n-1,12]>=10)==sc['placed'] and sc['lost']==int(t[n-1,13])
        assert bool(sc['placed'] and not (sc['lost'] or sc['tipped'] or sc['dropped']))==sc['clean']
        assert bool(x[:n,3].max()>=5)==sc['stable_lift'] and sc['level_ticks']==int(x[:n,3].max())
        assert abs(x[:n,0].max()-sc['peak_tilt_deg'])<.06
        assert sc['first_close']==next((j+1 for j in range(n) if u[j,6]>0),None)
        assert sc['policy_ticks']+sc['hold_ticks']==n
    count=0
    for row,extra in zip(t,x):
        count=count+1 if extra[1]==2 and extra[0]<15 and row[9]>25 else 0
        assert count==extra[3]
    return r,d,q,t,x,u,p,w,mode

def analyze(files,folder,final=False):
    folder.mkdir(parents=True,exist_ok=True)
    rows=[];seen={};clips={};arm=[];commands=[];lat={};tags=set();bad=0;tot=0;delay=[]
    records={};chains={};stim={};guide=[];contact=[]
    for path in files:
        r,d,q,t,x,u,p,w,mode=load_npz(path)
        c=r['code'];k=r['case'];key=c+'-'+k
        assert key not in tags and r['initial']==seen.setdefault(k,r['initial'])
        tags.add(key);tot+=len(t);bad+=r['late_ticks'];delay.append(r['max_lag_ms'])
        records[key]=r;chains[key]=q;stim[key]=d
        sc=r['final']
        def event(a):
            hit=np.flatnonzero(a)
            return int(hit[0])+1 if len(hit) else None
        facts=dict(controller=c,model=r['model'],condition=VARIANTS[int(c[-1])] if c!='A' else VARIANTS[4],scene=k,
                 order=int(path.stem),initial=r['initial'])
        for tag,label in [('primary',12),('final',20)]:
            for field in FIELDS:facts[f's{label}_{field}']=int(r[tag][field])
        close=sc['first_close']
        adj=np.max(abs(u-w),axis=1)>1e-6
        grants=np.where(np.diff(t[:,14],prepend=0)>0)[0]
        used=[a for a in q if 'used' in a]
        lat.setdefault(c,[]).extend(a['inference_ms'] for a in used)
        back=None;delta=None
        if len(used)>1:
            a=used[1];n=a['used'];i=a['step']
            if i>0 and n+10<=len(t):
                delta=round(float(gap(t[n+9])-gap(t[n-1])),2)
                back=round(float(np.linalg.norm(t[n-1,4:7]-t[i-1,4:7])-np.linalg.norm(t[n+9,4:7]-t[i-1,4:7])),2)
        for j,z in enumerate(used):
            arm.append(dict(trial=key,sequence=j,capture_step=z['step'],start_step=z['used'],skipped=z['offset'],
             elapsed_steps=z['age_ticks'],hand_shift_mm=z['shift_mm'],inference_ms=z['inference_ms'],
             actions_used=int(((x[:,4]==j)&(x[:,5]>=0)).sum()),instruction=z['instruction']))
        for j,a in enumerate(d):
            cmd=a['command'];step=a['used'];end=d[j+1]['used'] if j+1<len(d) else len(t)
            chunk=next((z['used'] for z in used if step<=z['step']<end),None)
            commands.append(dict(trial=key,n=j+1,key=a['key'],observed_tick=a['seen'],received_s=a['received_s'],control_tick=step,
             applied_s=round(t[step,2],4),next_plan_s=None if chunk is None else round(t[chunk,2],4),
             command=json.dumps(cmd,separators=(',',':'))))
        before=event(p[:,6]>0); first=event(w[:,6]>0)
        outcome=next((label for key_,label in [('clean','clean delivery'),('placed','placed with loss or tip'),
                      ('stable_lift','stable lift only'),('lifted','lift only'),('grasped','two fingers only')] if sc[key_]),
                      'closed without contact' if close else 'no close')
        before_grasp=slice(None,r['first_grasp_step'] or len(t))
        entry=event(gap(t)<120)
        held=event(x[:,3]>=5)
        # Exploratory diagnostic. Only observed samples, never passed to the policy.
        separated=next((i for i in range(held,len(t)-4) if np.all(x[i:i+5,1]==0)),None) if held else None
        falling=bool(separated is not None and t[separated,9]>25 and np.all(u[separated-5:separated+5,6]>0))
        contact.append(dict(trial=key,level_step=held,first_zero_contact_step=separated+1 if separated is not None else None,
              height_mm=round(t[separated,9],2) if separated is not None else None,
              opening_mm=round(x[separated,2],2) if separated is not None else None,
              closed_around_separation=int(np.all(u[separated-5:separated+5,6]>0)) if separated is not None else None,
              airborne_contact_loss=int(falling) if held else None,
              later_two_finger_step=event((t[:,0]>separated+5)&(x[:,1]==2)) if separated is not None else None,
              later_level_step=event((t[:,0]>separated+5)&(x[:,3]>=5)) if separated is not None else None,
              clean_20=int(sc['clean'])))
        facts['airborne_loss_step']=separated+1 if falling else None
        facts.update(steps=len(t),requests=len(q),predictions=len(used),skipped=sc['skipped'],rejoined=sum(z['offset']>0 for z in used),
           median_ms=median(z['inference_ms'] for z in used),delta_gap_500ms_mm=delta,backtrack_500ms_mm=back,
           first_raw_close=before,first_requested_close=first,first_executed_close=close,
           first_close_gap_mm=round(float(gap(t[close-1])),2) if close else None,
           first_grasp=r['first_grasp_step'],first_lift=r['first_lift_step'],first_stable=event(x[:,3]>=5),
           max_stable_steps=sc['level_ticks'],peak_tilt=sc['peak_tilt_deg'],peak_lift_cm=sc['peak_lift_cm'],
           decisions=len(d),first_agent_s=r['first_decision_s'],sup_grip_changes=sc['changed_grip'],
           tracker_steps=int(sum(adj)),tracker_closures=int((mode=='close').sum()),
           tracker_delays=int(((w[:,6]>0)&(u[:,6]<0)).sum()),initial_error_mm=round(float(np.linalg.norm(x[0,6:8]-t[0,7:9])),3) if x[0,8] else None,
           late_ticks=r['late_ticks'],max_lag_ms=r['max_lag_ms'],wall_s=r['wall_s'],furthest_stage=outcome,
           entered_120mm=entry,min_pregrasp_gap_mm=round(float(min(gap(t[before_grasp]))),2),
           raw_requested_gap_mm=round(float(gap(t[before-1])),2) if before else None,
           commanded_gap_mm=round(float(gap(t[first-1])),2) if first else None,
           last_contacts=int(x[-1,1]),final_center_gap_cm=sc['final_table_center_gap_cm'],
           changed_motion_ticks=int((np.max(abs(u[:,:6]-w[:,:6]),axis=1)>1e-6).sum()),
           changed_grip_ticks=int(((u[:,6]>0)!=(w[:,6]>0)).sum()))
        if c.endswith('3') or c=='A':
            z=d[0]['used'] if d else None
            first_instruction=next((z['used'] for z in used if t[z['step'],14]>0),None)
            guide.append(dict(trial=key,role='direct' if c=='A' else 'supervision',
                live_commands=len(d),applied_by_12s=sum(a['used']<r['primary']['steps'] for a in d),
                initial_applied_s=None if z is None else round(t[z,2],4),
                first_image_age_at_application_s=None if z is None else round(t[z,2]-t[d[0]['seen'],1],4),
                first_vla_response_s=round(t[first_instruction,2],4) if first_instruction is not None else None,
                first_close_before_input=int(close is not None and (z is None or close<=z)),
                first_contact_before_input=int(facts['first_grasp'] is not None and (z is None or facts['first_grasp']<=z)),
                paired_vla_changes_to_grip=sc['changed_grip'] if c!='A' else None,
                ticks_vla_speed_changed=int((np.max(abs(p[:,:6]-w[:,:6]),axis=1)>1e-6).sum()) if c!='A' else None,
                tracker_ticks=facts['tracker_steps'],clean_12=int(r['primary']['clean']),clean_20=int(sc['clean'])))
        rows.append(facts)
        # Player states at the exact rate of the control log. Rendered video is 4 fps.
        state=np.column_stack((np.rint(gap(t)),(u[:,6]>0),t[:,13],np.rint(x[:,0]),x[:,1],x[:,3],t[:,14],adj,
                      x[:,5],np.rint(t[:,9]),t[:,12],(w[:,6]>0),x[:,0]>45)).astype(int)
        clips[key]=dict(values=state.tolist(),modes=mode.tolist(),row=facts)
    if final:
        assert len(tags)==78 and len(seen)==6 and len(rows)==78
        assert sorted(int(f.stem) for f in files)==list(range(1,79))
    summary=[]
    for code in ORDER:
        sub=[h for h in rows if h['controller']==code]
        if not sub:continue
        s=dict(controller=code,model=sub[0]['model'],condition=sub[0]['condition'],n=len(sub))
        for n in (12,20):
            for fld in FIELDS:
                name=f's{n}_{fld}'
                s[name]=sum(r[name] for r in sub)
            for kind in 'BC':
                s[f's{n}_{kind}']=sum(r[f's{n}_clean'] for r in sub if r['scene'][0]==kind)
        s.update(decisions=sum(r['decisions'] for r in sub),with_decision=sum(r['decisions']>0 for r in sub),
                 tracker_closures=sum(r['tracker_closures'] for r in sub),
                 prediction_ms=median(lat[code]),rejoined=sum(r['rejoined'] for r in sub),late_ticks=sum(r['late_ticks'] for r in sub),
                 median_gap_change_mm=median(r['delta_gap_500ms_mm'] for r in sub),median_backtrack_mm=median(r['backtrack_500ms_mm'] for r in sub),
                 median_first_close_mm=median(r['first_close_gap_mm'] for r in sub))
        summary.append(s)
    audit=dict(trials=len(rows),scenes=len(seen),ticks=tot,late_by_over_50ms=bad,max_start_delay_ms=max(delay,default=0),
              frames_by_scene=seen,decisions=len(commands),predictions=len(arm),trace=LABELS,aux=EXTRA)
    pair=[]
    for m in MODELS:
        for j in range(3):
            triggers=('timing','tracker','supervision')
            for scene in SCENES:
                left=m+str(j)+'-'+scene;right=m+str(j+1)+'-'+scene
                if not (left in records and right in records):continue
                a=records[left];b=records[right]
                assert a['initial']==b['initial']
                effect=dict(changed=triggers[j],earlier=left,later=right,
                         applied_decisions=b['decision_count'] if j==2 else None)
                for rname,lim in [('primary',12),('final',20)]:
                    for field in FIELDS:
                        effect[f'delta_{lim}s_{field}']=int(b[rname][field])-int(a[rname][field])
                pair.append(effect)
    if final:assert len(pair)==54 and len(guide)==24
    table(folder/'pairs.csv',pair);table(folder/'supervision.csv',guide)
    table(folder/'contact.csv',contact)
    table(folder/'trials.csv',rows);table(folder/'summary.csv',summary)
    table(folder/'decisions.csv',commands);table(folder/'handoffs.csv',arm)
    save(folder/'scores.json',records);save(folder/'actions.json',stim);save(folder/'inference.json',chains)
    save(folder/'audit.json',audit)
    (folder/'player.json').write_text(json.dumps(dict(summary=summary,clips=clips,models=MODELS,variants=VARIANTS,scenes=SCENES),
              ensure_ascii=False,allow_nan=False,separators=(',',':')))
    from .compare import compare
    compare(folder,final)
    print(len(rows),'trials',tot,'ticks',len(commands),'live commands',bad,'ticks over 50 ms late')
    for s in summary:print(s['controller'],s['n'],*[s['s20_'+a] for a in FIELDS],s['with_decision'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=DEFAULT)
    p.add_argument('--partial',action='store_true')
    p.add_argument('--dest',type=Path,default=OUT)
    args=p.parse_args()
    analyze(sorted((args.source/'runs').glob('*.npz')),args.dest,not args.partial)
