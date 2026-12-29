"""Audit Phase 5 native evidence and compare to the frozen Phase 3 scores.

python -m carry.audit --source path-containing-runs-hand-supervise --pack
python -m carry.audit --verify  # reads the two published zips without extraction
"""
import argparse, csv, hashlib, io, json, zipfile
from collections import Counter
from pathlib import Path
import numpy as np
from tracking.report import MODELS,SCENES,FIELDS,load_npz,table,save
from tracking.evidence import check_obs,PRIVATE
from moving.bridge import validate
from .schedule import schedule

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'work'/'carry'
OUT=HERE/'results'
PREV=HERE.parent/'force'/'results'
SCHEDULE=list(schedule())
METRICS=[f's{sec}_{k}' for sec in (12,20) for k in FIELDS]
STAGES='proof level_2s hold_pass route arrived lowering opened clear used_memory controlled12 controlled20'.split()
NAMES=['Original timing','Timing fix','Local controller','Local + Astra','Direct Astra + local']
def variant(c):return 4 if c=='A' else int(c[1])
def paths(base):
    return sorted((base/'runs').glob('*.npz'),key=lambda p:int(p.stem))

def after_proof(r,t,x):
    # Same 40 consecutive intervals following verification as force.stability.
    for j,e in enumerate(r['events']):
        if e['event']!='verified':continue
        a=e['step']-1
        b=next((v['step']-1 for v in r['events'][j+1:] if v['event'] in
            ('lost_grip','lost_lowering','place_requested','release')),len(t))
        if b>=a+40 and np.all(x[a-1:a+40,1]==2) and np.all(t[a:a+40,9]>25) and np.all(x[a:a+40,0]<15):return 1
    return 0

def diagnose(sc,events):
    if sc['clean']:return 'Clean transfer'
    if sc['placed']:return 'Placed with tip or loss'
    if sc['dropped']:return 'Dropped'
    if sc['tipped']:return 'Tipped'
    if sc['lost']:return 'Spilled'
    if 'release' in events:return 'Opened without a settled placement'
    if 'place_requested' in events:return 'Lowered without release'
    if 'lost_grip' in events:return 'Grip lost'
    if 'zone_entered' in events:return 'Reached zone without lowering'
    if 'hold_passed' in events:return 'Held, short of zone'
    if sc['lifted']:return 'Lift only'
    if sc['grasped']:return 'Contact only'
    return 'No two-finger contact'

def read_one(i,src,prior):
    r,d,q,t,x,u,p,w,mode=load_npz(src)
    c,s,L=SCHEDULE[i-1]
    assert (r['code'],r['case'],r['law'])==(c,s,L) and r['phase']=='carry5'
    key=c+'-'+s
    assert r['initial']==prior[key]['initial'] and r['model']==prior[key]['model']
    k=key+'.'+L
    tracked=L!='control'
    n=len(t)
    from .guard import DEFAULT
    assert r['tracked']==tracked
    assert r['settings']==(list(DEFAULT) if tracked else None)
    assert len(r['servo_trace'])==(n if tracked else 0)
    if tracked:assert np.allclose(np.asarray(r['servo_trace'])[:,1:3],u[:,:2],atol=1e-5)
    ev=r['events']
    events=[v['event'] for v in ev]
    row=dict(order=i,trial=key,arm=L,controller=c,group=variant(c),scene=s,
             kind='cup' if s[0]=='C' else 'bottle',model=r['model'],initial=r['initial'])
    for deadline,target in [(12,'primary'),(20,'final')]:
        sc=r[target]
        for field in FIELDS:row[f's{deadline}_{field}']=int(sc[field])
        row[f's{deadline}_steps']=sc['steps']
        row[f's{deadline}_stage']=diagnose(sc,[e['event'] for e in ev if e['step']<=sc['steps']])
        if sc['clean']:
            j=sc['steps']
            assert np.all(t[j-10:j,12]>=1) and np.all(u[j-10:j,6]<0)
            assert np.all(x[j-10:j,1]==0) and np.all(x[j-10:j,0]<10) and sc['lifted']
            assert np.max(x[:j,0])<=45.001 and not t[j-1,13]
    row.update(proof=int('verified' in events),level_2s=after_proof(r,t,x),
        hold_pass=int('hold_passed' in events),route=int('route_engaged' in events),
        arrived=int('zone_entered' in events),lowering=int('place_requested' in events),
        opened=int('release' in events),clear=int('clearance_verified' in events),
        used_memory=0,extra_ticks=0,lower_with_memory=0,brakes=events.count('slip_warning'),
        grip_loss=events.count('lost_grip'),max_settled=int(max(t[:,12])),
        carry_ticks=0,mean_effort_N=None,min_effort_N=None,max_effort_N=None,
        clean_s=round(float(t[-1,3]),4) if r['final']['clean'] else None,
        first_motion_command_s=r['first_command_s'],decisions=len(d),first_input_s=r['first_decision_s'],predictions=r['predictions'],
        late_ticks=r['late_ticks'],max_lag_ms=r['max_lag_ms'],wall_s=r['wall_s'],peak_tilt=r['final']['peak_tilt_deg'])
    for name,width in [('effort',9),('landing',12),('history',6),('motion',6),('touch_mm',2)]:
        assert len(r[name])==(n if tracked else 0)
        if tracked:assert np.shape(r[name])==(n,width)
    if tracked:
        a=np.array(r['landing'],float)
        f=np.array(r['effort'],float)
        assert np.all((a[:,11]>=0)&(a[:,11]<=8)) and np.all(a[:,6]==f[:,6])
        assert not np.any((a[:,6]>0)&(a[:,4]>8))
        carry=np.isin(mode,['still','transport','slip_brake'])
        force=f[carry,0]
        if len(force):
            assert np.all((2.5<=force)&(force<=8.))
            if L=='fixed':assert np.allclose(force,np.where(x[carry,9]>110,4.5,3.3))
            row.update(carry_ticks=len(force),mean_effort_N=round(float(force.mean()),4),
                min_effort_N=round(float(force.min()),4),max_effort_N=round(float(force.max()),4))
        row.update(used_memory=int(a[:,9].any()),extra_ticks=int(a[:,9].sum()))
        for e in ev:
            idx=e['step']-1
            if e['event']=='place_requested':
                assert idx>=1 and np.all(a[idx-1:idx+1,[6,10]]==1)
                if a[idx-1:idx+1,9].any():row['lower_with_memory']=1
            if e['event']=='release':
                assert mode[idx]=='release' and u[idx,6]<0 and f[idx,0]==-5.
            if e['event']=='clearance_verified':
                assert np.all(np.isnan(np.asarray(r['touch_mm'][idx-2:idx+1],float)))
    for sec in (12,20):
        limit=row[f's{sec}_steps']
        labels={e['event'] for e in ev if e['step']<=limit}
        row[f'controlled{sec}']=int(row[f's{sec}_clean'] and {'place_requested','release','clearance_verified'}<=labels)
        if tracked and row[f's{sec}_clean'] and not row[f'controlled{sec}']:
            row[f's{sec}_stage']='Upright after grip loss' if 'lost_grip' in labels or 'lost_lowering' in labels else 'Clean, release unverified'
    # State at 4 Hz for the recorded-camera viewer, plus a final snapshot.
    samples=[]
    for tick in range(81):
        j=min(n,tick*5)-1
        if j<0:
            samples.append([0,0,0,0,0,'start',None,None,0,0,0,0]);continue
        f=r['effort'][j][0] if tracked else None
        dest=r['landing'][j] if tracked else None
        gap=None if not dest or dest[0] is None else round(float(np.linalg.norm(x[j,11:13]-dest[:2])),1)
        samples.append([round(float(t[j,9]),1),round(float(x[j,0]),1),int(t[j,13]),int(t[j,12]),
            int(t[j,14]),str(mode[j]),None if f is None else round(f,2),gap,int(x[j,1]),
            int(dest[6]) if dest else 0,int(dest[9]) if dest else 0,int(u[j,6]<0)])
    return row,dict(samples=samples,events=ev,decisions=d),q


def baseline():
    prev={k:v['row'].copy() for k,v in json.loads((PREV/'player.json').read_text())['clips'].items()}
    events={k:[] for k in prev}
    with (PREV/'events.csv').open() as fd:
        for e in csv.DictReader(fd):events[e['trial']].append(e['event'])
    with (PREV/'retention.csv').open() as fd:
        for row in csv.DictReader(fd):
            prev[row['trial']]['level_2s']=int(row['p3_level_2s'] or 0)
    for k,r in prev.items():
        e=events[k]
        if variant(r['controller'])<2:r['level_2s']=0
        r.update(trial=k,arm='phase3',group=variant(r['controller']),kind='cup' if k[-2]=='C' else 'bottle',
            proof=int('verified' in e),hold_pass=int('hold_passed' in e),lowering=int('place_requested' in e),
            opened=int('release' in e),clear=int('clearance_verified' in e),route=None,arrived=None,used_memory=None,controlled12=0,controlled20=0)
    assert len(prev)==78 and sum(v['s20_clean'] for v in prev.values())==0
    return prev

def groups(prior,rows):
    sections=[('all',lambda r:True),('tracked',lambda r:r['group']>=2),('controls',lambda r:r['group']<2)]
    sections += [('group'+str(i),lambda r,i=i:r['group']==i) for i in range(5)]
    sections += [(c,lambda r,c=c:r['controller']==c) for c in dict.fromkeys(v[0] for v in SCHEDULE)]
    sections += [('tracked_'+k,lambda r,k=k:r['group']>=2 and r['kind']==k) for k in ('bottle','cup')]
    sections += [('tracked_'+s,lambda r,s=s:r['group']>=2 and r['scene']==s) for s in SCENES]
    for name,fn in sections:
        before=[r for r in prior.values() if fn(r)]
        arms=['phase3','fixed','adaptive'] if any(r['group']>=2 for r in before) else ['phase3','control']
        for law in arms:
            cohort=before if law=='phase3' else [r for r in rows if fn(r) and r['arm'] in ('control',law)]
            assert Counter(r['trial'] for r in before)==Counter(r['trial'] for r in cohort)
            summary=dict(group=name,arm=law,n=len(cohort))
            for f in METRICS+STAGES:
                summary[f]=None if ((law=='phase3' and f in ('route','arrived','used_memory')) or
                         (f in STAGES and arms[-1]=='control')) else sum(r[f] for r in cohort)
            yield summary

def pairs(prior,rows):
    d={(r['trial'],r['arm']):r for r in rows}
    for k,r in sorted(prior.items()):
        if r['group']<2:continue
        f=d[k,'fixed'];a=d[k,'adaptive']
        v=dict(trial=k,first='fixed' if f['order']<a['order'] else 'adaptive',both_carried=int(f['carry_ticks']>0 and a['carry_ticks']>0))
        for name,q in [('p3',r),('fixed',f),('adaptive',a)]:
            for field in METRICS+STAGES:v[name+'_'+field]=q[field]
        for stage in ['s12_clean','s20_clean','s20_lost','level_2s']:
            v['adaptive_minus_fixed_'+stage]=a[stage]-f[stage]
        yield v

def run(base=SOURCE,out=OUT,pack=False,verify=False,partial=False):
    from contextlib import ExitStack
    assert __debug__ and not (pack and verify) and not (partial and (pack or verify))
    out.mkdir(exist_ok=True,parents=True)
    before=baseline()
    rows=[];clips={};dec=[];events=[];hashes={};inference=0;calls=[]
    with ExitStack() as stack:
        if verify or pack:
            def archive(name):
                return stack.enter_context(zipfile.ZipFile(out/(name+'.zip'),'r' if verify else 'w',zipfile.ZIP_DEFLATED,compresslevel=1))
            runs=archive('runs');obs=archive('observations')
        if verify:
            files=sorted(runs.namelist(),key=lambda k:int(Path(k).stem))
        else:files=paths(base)
        if not partial:assert len(files)==120
        for i,path in enumerate(files,1):
            assert Path(path).name==f'{i:02}.npz'
            b=runs.read(path) if verify else path.read_bytes()
            with np.load(io.BytesIO(b),allow_pickle=False) as data:
                for field in ('report','decisions','queries'):assert not PRIVATE.search(data[field].item())
                for field in data.files:
                    if field not in ('report','decisions','queries','mode'):assert data[field].dtype.kind in 'fiu'
            row,clip,queries=read_one(i,io.BytesIO(b),before)
            key=row['trial']+'.'+row['arm']
            assert key not in clips
            rows.append(row)
            inference+=row['predictions']
            for query in queries:
                if 'used' in query:
                    calls.append(dict(id=key,model=row['model'],submitted=query['step'],applied=query['used'],
                        compute_ms=query['inference_ms'],age_ms=50*(query['used']-query['step']),offset=query['offset']))
            role='hand' if row['controller']=='A' else 'supervise'
            for e in clip['events']:
                events.append(dict(id=key,step=e['step'],attempt=e['attempt'],event=e['event'],details=json.dumps(e,separators=(',',':'))))
            for j,h in enumerate(clip['decisions'],1):
                validate(role,h['command'])
                name=f'{key}-{j:02}.npz'
                root=base/'restart' if i>=78 and (base/'restart').is_dir() else base
                body=obs.read(name) if verify else (root/role/(h['key']+'.npz')).read_bytes()
                check_obs(body,i,role,h)
                with np.load(io.BytesIO(body),allow_pickle=False) as packet:
                    meta=json.loads(packet['meta'].item())
                    assert not ({'model','law','arm','score','case'} & (set(meta)|set(meta['track'])))
                if pack:obs.writestr(name,body)
                dec.append(dict(id=key,observation=name,seen=h['seen'],used=h['used'],frame_to_command_ms=(h['used']-h['seen'])*50,
                     received_s=h['received_s'],command=json.dumps(h['command'],ensure_ascii=False)))
                hashes['observations/'+name]=hashlib.sha256(body).hexdigest()
            if pack:runs.writestr('runs/'+path.name,b)
            hashes['runs/'+Path(path).name]=hashlib.sha256(b).hexdigest()
            clips[key]=clip
        if verify:assert len(obs.namelist())==len(dec)
    print(len(rows),'runs,',inference,'predictions,',len(dec),'live decisions,',sum(a['s12_clean'] for a in rows),'primary,',sum(a['s20_clean'] for a in rows),'extended clean')
    if partial:return rows
    paired=list(pairs(before,rows))
    board=list(groups(before,rows))
    assert len(paired)==42
    assert len(calls)==inference
    latency=[]
    for model in ('pi05','versal9b','versal16b'):
        subset=[r for r in calls if r['model']==model]
        compute=[r['compute_ms'] for r in subset]
        age=[r['age_ms'] for r in subset]
        latency.append(dict(model=model,used_batches=len(subset),compute_p50_ms=round(float(np.median(compute)),2),
            compute_p95_ms=round(float(np.percentile(compute,95)),2),age_p50_ms=float(np.median(age)),age_p95_ms=float(np.percentile(age,95))))
    stats=dict(trials=len(rows),matched_pairs=len(paired),training=False,predictions=inference,
         decisions=len(dec),trials_with_decisions=sum(int(r['decisions']>0) for r in rows),
         ticks=sum(r['s20_steps'] for r in rows),late_ticks=sum(r['late_ticks'] for r in rows),
         max_lag_ms=max(r['max_lag_ms'] for r in rows),
         carry_in_both=sum(r['both_carried'] for r in paired),counts=dict(Counter(r['arm'] for r in rows)))
    player=dict(clips=clips,rows=rows,models=MODELS,variants=NAMES,scenes=SCENES,board=board)
    for name,data in [('audit',stats),('sha256',hashes),('player',player)]:
        dest=out/(name+'.json')
        if verify:assert json.loads(dest.read_text())==data,name
        elif name=='player':dest.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n')
        else:save(dest,data)
    for name,data in [('trials',rows),('scoreboard',board),('pairs',paired),('decisions',dec),('events',events),('calls',calls),('latency',latency)]:
        dest=out/(name+'.csv')
        if verify:
            s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(data[0]),lineterminator='\n')
            w.writeheader();w.writerows(data)
            assert dest.read_bytes()==s.getvalue().encode(),name
        else:table(dest,data)
    print('Verified' if verify else 'Wrote',stats)
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--dest',type=Path,default=OUT)
    for a in ['pack','verify','partial']:p.add_argument('--'+a,action='store_true')
    a=p.parse_args()
    run(a.source,a.dest,a.pack,a.verify,a.partial)
