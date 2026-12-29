"""Audit the moving 8-configuration study. python -m seven.audit --pack or --verify.
For a read-only verification, download results/ and carry/results/{trials,diagnosis}.csv.
--partial reads available files from the Mac without writing any conclusions.
"""
from pathlib import Path
import io,json,hashlib,zipfile,csv,collections,sys
import numpy as np
from .schedule import lane,group,role,GROUPS,LABELS
from .plan import SCRIPT,FALLBACK
from .bridge import validate,dumps
from tracking.evidence import check_obs,PRIVATE
from benchmark.supervise import control
OUT=Path(__file__).parent/'results'
LIVE=OUT.parents[2]/'work'/'seven'
CARRY=OUT.parents[1]/'carry'/'results'
NAMES='B0 B1 B2 C0 C1 C2 B3 B4 B5 C3 C4 C5'.split()
MASS=[215,350,290,223,241,252,350,150,550,228,239,232]
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def save(p,v):
    p.write_text(json.dumps(v,indent=1,allow_nan=False,ensure_ascii=False)+'\n')
def old():
    rows=read(CARRY/'trials.csv')
    diag=read(CARRY/'diagnosis.csv')
    out={}
    for r,d in zip(rows,diag):
        assert (d['trial'],d['law'])==(r['trial'],r['arm'])
        v=dict(initial=r['initial'],model=r['model'])
        for dest,src in zip('lift arrived clean12 clean20 verified'.split(), 's20_lifted arrived s12_clean s20_clean controlled20'.split()):v[dest]=int(r[src])
        v['strict']=int(d['verified_clean_without_recontact'] or '0')
        out[r['controller'],r['scene'],r['arm']]=v
    assert len(out)==120 and sum(v['strict'] for v in out.values())==14
    return out

def unpack(blob):
    with np.load(io.BytesIO(blob),allow_pickle=False) as z:
        assert set(z.files)==set('report decisions queries actions raw requested mode trace aux predictions jpeg edges'.split())
        assert not any(PRIVATE.search(z[k].item()) for k in ('report','queries','decisions'))
        r,d,q=(json.loads(z[k].item()) for k in ('report','decisions','queries'))
        t,x,u,raw,w,mode,pred=(z[k] for k in ('trace','aux','actions','raw','requested','mode','predictions'))
        edges=z['edges']
        assert edges[-1]==z['jpeg'].size and edges[0]==0 and np.all(np.diff(edges)>0) and len(edges)==1+(len(t)+4)//5
        assert (t.shape,x.shape,mode.shape)==((len(t),16),(len(t),14),(len(t),))
        assert all(np.isfinite(v).all() for v in (t,x,u,raw,w,pred))
        assert all(v.shape==(len(t),7) and np.max(abs(v))<=1.00001 for v in (u,raw,w))
    return r,d,q,t,x,u,raw,w,mode,pred
def audit(blob,key,c,i,law,obs,prior):
    r,d,q,t,x,u,p,w,mode,pred=unpack(blob)
    s=NAMES[i];g=group(c);tracked=g in (2,3,4,5,7)
    assert (r['phase'],r['case'],r['code'],r['law'],r['tracked'])==('seven',s,c,law,tracked)
    model=GROUPS[c[0]] if len(c)>1 else ('local' if c=='L' else 'direct')
    assert r['model']==('direct' if c=='L' else model)
    assert r['timed']==(len(c)>1 and g!=0)
    n=len(t)
    assert r['final']['steps']==n and 0<n<=400 and np.all(t[:,0]==np.arange(1,n+1))
    assert np.all(np.diff(t[:,1])>0) and np.all(t[:,1]<=t[:,2]) and np.all(t[:,2]<=t[:,3])
    assert r['late_ticks']==int(np.sum((t[:,1]-np.arange(n)/20)>.05))
    assert len(d)==r['decision_count']==t[-1,14]
    assert np.all(np.diff(t[:,13])>=0)
    if not role(c):assert not d
    if g==7:
        assert r['script']==SCRIPT and not d
        assert r['script_at']==(r['paired_tick'] if r['paired_tick'] is not None else FALLBACK)
        assert r['script_applied']==(n>r['script_at'])
        assert [e['step']-1 for e in r['events'] if e['event']=='script_applied']==([r['script_at']] if r['script_applied'] else [])
    else:assert r['script'] is None and not r['script_applied'] and r['script_at'] is None
    if tracked:assert len(r['close_risk'])==n
    if not tracked:assert np.array_equal(u,w) and np.all(mode=='off')
    if g not in [3,6,7]:assert np.array_equal(p,w)
    if len(c)==1:
        assert not q and not len(pred)
        if c=='A':
            assert np.allclose(u[:(d[0]['used'] if d else n),:6],0.)
    else:
        assert len(pred)==r['predictions']==sum('used' in h for h in q)>0
        assert pred.shape[1:]==((10,7) if c[0]=='P' else (50,13))
        for j,h in enumerate(q):
            a=h['step']
            assert h['seed']==42+100*(6 if i in (6,7,8) else i)+j
            if t[a,14]:assert h['instruction']==d[int(t[a,14])-1]['command']['instruction']
            if g==7 and a>=r['script_at']:assert h['instruction']==SCRIPT['instruction']
            if 'used' not in h:continue
            start=h['used']
            assert h['age_ticks']==start-a>0 and x[start,4]==j and x[start,5]==h['offset']
            assert 0<=h['offset']<=min(h['age_ticks'],pred.shape[1]-4)
            if not r['timed'] or j==0:assert h['offset']==0
            idx=np.where((x[:,4]==j)&(x[:,5]>=0))[0]
            assert np.array_equal(x[idx,5],np.arange(h['offset'],h['offset']+len(idx)))
            if c[0]=='P':np.testing.assert_allclose(p[idx],np.clip(pred[j,x[idx,5].astype(int)],-1,1),atol=1e-6)
    if tracked:
        assert len(r['load_trace'])==len(r['history'])==len(r['effort'])==n
    commands=[]
    for j,h in enumerate(d):
        a=h['seen'];b=h['used']
        assert a<=b<n and h['received_s']<=t[b,2]+.0001 and t[b,14]>=j+1
        validate(role(c),h['command'])
        packet=obs(h)
        check_obs(packet,int(key[1:]),role(c),h)
        with np.load(io.BytesIO(packet),allow_pickle=False) as camera:
            meta=json.loads(camera['meta'].item())
        state=meta['track']
        commands.append(dict(run=key,scene=s,setup=c,grip=law,seen=a,used=b,frame_age_ms=(b-a)*50,
                             received_s=h['received_s'],observed_phase=state['phase'],
                             observed_estimate_g=state.get('wrist_estimate_g'),observed_force_N=meta['force_change_N'],
                             packet=h['key'],decision=json.dumps(h['command'],separators=(',',':'))))
    if g in (3,6,7):
        for j in range(n):
            count=int(t[j,14]);v=p[j]
            if count or (g==7 and j>=r['script_at']):
                choice=SCRIPT if g==7 else d[count-1]['command'];grip=choice['grip']
                if grip=='PICK_PLACE':
                    assert tracked
                    grip='OPEN' if j>0 and mode[j-1] in ('still','transport','slip_brake','lower','level','release','withdraw') else 'CLOSE'
                v=control(v,dict(grip=grip,pace='NORMAL'),u[j-1,6] if j else -1.)
                v[:6]*=choice['pace']
            assert np.allclose(w[j],v,atol=1e-7),(key,j,mode[j-1],v,w[j])
    for name,limit in [('primary',240),('final',400)]:
        sc=r[name];k=sc['steps']
        assert 0<k<=min(limit,n)
        assert bool(t[k-1,10])==sc['grasped'] and bool(t[k-1,11])==sc['lifted']
        assert bool(t[k-1,12]>=10)==sc['placed'] and sc['lost']==int(t[k-1,13])
        assert bool(sc['placed'] and not(sc['lost'] or sc['tipped'] or sc['dropped']))==sc['clean']
        assert bool(x[:k,0].max()>45)==sc['tipped'] and bool(t[:k,9].min() < -35)==sc['dropped']
        if sc['clean']:
            assert k>=10 and np.all(x[k-10:k,1]==0) and np.all(x[k-10:k,0]<10)
            assert np.all(t[k-10:k,12]>=1) and np.all(u[k-10:k,6]<0)
    def step(evt):
        return next((v['step']-1 for v in r['events'] if v['event']==evt),None)
    clear=step('clearance_verified');clean=r['final']['clean']
    verified=clean and clear is not None
    if clear is not None:assert step('place_requested')<step('release')<clear
    strict=verified and not np.any(x[clear+1:,1]>0)
    matched=i<6 and g<5
    if matched:
        assert prior[c,s,law]['initial']==r['initial'] and prior[c,s,law]['model']==model
    masses=[v['g'] for v in r['events'] if v['event']=='weigh']
    for v in r['events']:
        if v['event']=='weigh':
            assert abs(r['load_trace'][v['step']-1][1]-v['g'])<.006
    early=next((j for j,h in enumerate(u) if h[6]>0),None)
    row=dict(run=key,setup=c,configuration=LABELS[g],group=g,model=model,split='familiar' if i<6 else 'unseen',
        scene=s,kind='bottle' if s[0]=='B' else 'cup',grip=law,initial=r['initial'],matched=int(matched),
        tracked=int(tracked),assigned=int(bool(role(c))),commands=len(d),received=int(bool(d)),steps=n,
        grasp=int(r['final']['grasped']),lift=int(r['final']['lifted']),hold=int(step('hold_passed') is not None),
        arrived=int(step('zone_entered') is not None),release=int(step('release') is not None),clear=int(clear is not None),
        placed=int(r['final']['placed']),clean12=int(r['primary']['clean']),clean20=int(clean),
        verified=int(verified) if tracked else None,strict=int(strict) if tracked else None,
        lost_grip=int(step('lost_grip') is not None),tipped=int(r['final']['tipped']),dropped=int(r['final']['dropped']),
        spill=r['final']['lost'],first_action_s=r['first_command_s'],first_decision_s=d[0]['used']/20 if d else None,
        first_close_s=early/20 if early is not None else None, first_before_close=int(d[0]['used']<early) if d and early is not None else None,
        true_g=MASS[i],estimate_g=masses[0] if masses else None,abs_error_g=round(abs(masses[0]-MASS[i]),2) if masses else None,
        late_ticks=r['late_ticks'],max_lag_ms=r['max_lag_ms'],wall_s=r['wall_s'],predictions=len(pred),
        backend=r['backend']['selected'] if r['backend'] else '',request_changed=int(np.any(np.abs(p-w)>1e-6)),
        first_weigh_s=step('weigh')/20 if masses else None,decisions_with_weight=sum(a['observed_estimate_g'] is not None for a in commands),
        supervisor_finger_changes=int(np.sum(np.sign(w[:,6])!=np.sign(p[:,6]))) if g in (3,6) else None,
        local_finger_changes=int(np.sum(np.sign(u[:,6])!=np.sign(w[:,6]))) if tracked else None,
        local_motion_changes=int(np.sum(np.any(np.abs(u[:,:6]-w[:,:6])>1e-6,axis=1))) if tracked else None,
        script_tick=r['script_at'],paired_tick=r['paired_tick'],script_used=int(r['script_applied']) if g==7 else None,
        forecast=sum(h['event']=='slip_forecast' for h in r['events']),brakes=sum(h['event']=='slip_warning' for h in r['events']),
        retained=sum(h['event']=='close_retained' for h in r['events']),armed=sum(h['event']=='close_armed' for h in r['events']),
        local_changed=int(np.any(np.abs(u-w)>1e-6)),phase5=None if not matched else prior[c,s,law]['clean20'])
    ev=[dict(run=key,step=e['step'],event=e['event'],details=json.dumps(e,separators=(',',':')))for e in r['events']]
    calls=[dict(run=key,model=model,index=j,step=h['step'],used=h['used'],age_ms=h['age_ticks']*50,ms=h['inference_ms'],skip=h['offset']) for j,h in enumerate(q) if 'used' in h]
    return row,commands,calls,ev,r['backend']

def run(partial=False,pack=False,verify=False):
    assert __debug__ and int(partial)+int(pack)+int(verify)<=1
    from contextlib import ExitStack
    prior=old();rows=[];cmds=[];calls=[];events=[];backends={};matched=[]
    plan=json.loads((OUT/'plan.json').read_text())
    for name,h in plan['files'].items():
        f=OUT.parents[1]/name
        if f.exists():assert hashlib.sha256(f.read_bytes()).hexdigest()==h,name
    with ExitStack() as stack:
        for k in GROUPS:
            src=LIVE/k
            assert list(map(list,lane(k)))==plan['schedule'][k]
            if pack or verify:
                z=stack.enter_context(zipfile.ZipFile(OUT/f'{k}.zip','w' if pack else 'r',zipfile.ZIP_DEFLATED,compresslevel=2))
            for j,(c,i,law) in enumerate(lane(k),1):
                key=f'{k}{j:03}';file=f'{j:02}.npz';path=src/'runs'/file
                item='runs/'+file
                if partial and not path.exists():continue
                blob=z.read(item) if verify else path.read_bytes()
                if pack:z.writestr(item,blob)
                def obs(h):
                    f=role(c)+'/'+h['key']+'.npz'
                    if verify:b=z.read(f)
                    else:
                        choices=[src/f]+[d/f for d in sorted(src.glob('restart*')) if int(d.name[7:])<j]
                        b=next(d for d in reversed(choices) if d.exists()).read_bytes()
                    if pack:z.writestr(f,b)
                    return b
                try:
                    row,cmd,timing,ev,backend=audit(blob,key,c,i,law,obs,prior)
                except Exception:
                    print('ERR',key,c,i,law)
                    raise
                rows.append(row);cmds+=cmd;calls+=timing;events+=ev
                if backend:backends[row['model']]=backend
                if row['matched']:
                    o=prior[c,row['scene'],law]
                    entry={m:row[m] for m in ['run','setup','configuration','scene','kind','grip','model','initial']}
                    for field in ['lift','arrived','clean12','clean20','verified','strict']:
                        entry['p5_'+field]=o[field] if row['tracked'] or field in ['lift','clean12','clean20'] else None
                        entry['p7_'+field]=row[field] if row['tracked'] or field!='arrived' else None
                    matched.append(entry)
    for s in NAMES:
        assert len({r['initial']for r in rows if r['scene']==s})<=1
    sumf=lambda v,k:sum(h[k] or 0 for h in v)
    stats=dict(trials=len(rows),pairs=len(matched),inferences=len(calls),assigned=sumf(rows,'assigned'),received=sumf(rows,'received'),
               commands=len(cmds),early=sumf(rows,'first_before_close'),ticks=sumf(rows,'steps'),late=sumf(rows,'late_ticks'),
               clean12=sumf(rows,'clean12'),clean20=sumf(rows,'clean20'),strict=sumf(rows,'strict'))
    print(stats,flush=True)
    if not partial:
        assert len(matched)==120 and len(rows)==372 and len(set((v['scene'],v['setup'],v['grip'])for v in rows))==372
        assert all(sumf([r for r in rows if r['scene']==s],'assigned')==11 for s in NAMES)
        assert sumf(matched,'p5_clean20')==29 and sumf(matched,'p5_strict')==14
    lookup={(r['setup'],r['scene'],r['grip']):r for r in rows}
    six=read(OUT.parents[1]/'adapt'/'results'/'trials.csv')
    common=[];scripts=[]
    for earlier in six:
        k=earlier['setup'],earlier['scene'],earlier['grip']
        if k not in lookup:continue
        r=lookup[k]
        assert earlier['initial']==r['initial'] and earlier['model']==r['model']
        rec={m:r[m] for m in ('run','setup','configuration','model','grip','scene','split','initial')}
        for m in ['lift','hold','arrived','clean12','clean20','strict','lost_grip']:
            rec['p6_'+m]=earlier[m]
            rec['p7_'+m]=r[m]
        common.append(rec)
        if r['group']!=3:continue
        other=lookup.get((k[0][0]+'7',*k[1:]))
        if not other:continue
        expected=round(r['first_decision_s']*20) if r['received'] else None
        assert expected==other['paired_tick']
        assert r['initial']==other['initial']
        pair=dict(model=r['model'],scene=r['scene'],split=r['split'],grip=r['grip'],live=r['run'],script=other['run'],
                  received=r['received'],live_tick=expected,script_tick=other['script_tick'],applied=other['script_used'],
                  both=int(bool(r['received'] and other['script_used'])))
        for label,rr in [('live',r),('script',other)]:
            for col in ('lift','hold','arrived','clean12','clean20','strict','lost_grip'):pair[label+'_'+col]=rr[col]
        scripts.append(pair)
    if not partial:
        assert len(common)==300 and len(scripts)==72
        assert sum(int(h['p6_clean20']) for h in common)==63
    stats.update(phase6_pairs=len(common),script_pairs=len(scripts),both_applied=sum(s['both'] for s in scripts))
    dest=LIVE if partial else OUT
    results=['trials','decisions','inference','events','pairs','phase6_pairs','script_pairs']
    for label,data in zip(results,[rows,cmds,calls,events,matched,common,scripts]):
        if not data:continue
        file=dest/(label+'.csv')
        if verify:
            check=[{k:str(v) if v is not None else '' for k,v in r.items()}for r in data]
            assert read(file)==check,file
        else:write(file,data)
    for label,data in [('audit',stats),('backends',backends)]:
        file=dest/(label+'.json')
        if verify:assert json.loads(file.read_text())==data
        else:save(file,data)
if __name__=='__main__':run('--partial' in sys.argv,'--pack' in sys.argv,'--verify' in sys.argv)
