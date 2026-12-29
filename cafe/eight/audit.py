"""Rescore each new recording with the original checks. Keep Phase 7 provenance explicit.
Run from cafe root with -m eight.audit --pack, --verify, or --partial.
"""
import sys,csv,io,json,hashlib,zipfile,contextlib,collections,statistics
from pathlib import Path
import numpy as np
from seven import audit as a
from .schedule import lane,GROUPS
OUT=Path(__file__).resolve().parent/'results'
LIVE=OUT.parents[2]/'work'/'eight'
SEVEN=OUT.parents[1]/'seven'/'results'
NAMES=a.NAMES[:12]+['B6','B7','B8','C6','C7','C8']
a.NAMES=NAMES
a.MASS=a.MASS[:12]+[260,420,320,227,237,249]
METRICS='grasp lift hold arrived release clear placed clean12 clean20 verified strict lost_grip tipped dropped spill commands received late_ticks steps predictions decisions_with_weight'.split()
ORDER=['L']+[k+v+g for k in GROUPS for v in 'BT' for g in '23']
LABELS={'P':'π0.5-LIBERO','N':'Versal-9B','X':'Versal-16B'}
def name(k):
    return 'Local only' if k=='L' else LABELS[k[0]]+(' · tuned' if k[1]=='T' else ' · base')+(' + Astra' if k[2]=='3' else '')
def load(p):return json.loads(p.read_text())
def write(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
def sh(b):return hashlib.sha256(b).hexdigest()
def proof(k,verify):
    if verify:record=load(OUT/'fits.json')[k]
    else:
        f=LIVE/(k+'-training.json')
        record=load(f)
        record['check']=load(LIVE/(k+'-check.json'))
        assert sh((LIVE/(k+'-delta.npy')).read_bytes())==record['delta_sha256']
    assert record['model']==GROUPS[k] and record['train_windows']==204 and record['validation_windows']==36
    assert record['check']['sha256']==record['delta_sha256'] and record['changed_values']>0
    assert record['check']['max_change']>record['check']['base_drift']
    assert min(v['validation_mse']for v in record['fits'])==record['selected']['validation_mse']
    return record

def table(row,origin,active):
    c=row['setup']
    setup='L' if c=='L' else c[0]+('T' if active else 'B')+c[1]
    row.update(condition=setup,source=origin,train=int(active),astra=int(c.endswith('3')),
               subset='new' if row['scene'] in NAMES[12:] else 'repeat',run_id=origin+'-'+row['run'])
    return {k:row[k] for k in ('run_id source run condition model train astra subset scene kind initial '+ ' '.join(METRICS)+
      ' first_action_s first_close_s first_decision_s first_before_close first_weigh_s true_g estimate_g abs_error_g supervisor_finger_changes local_finger_changes local_motion_changes max_lag_ms wall_s backend').split()}
def summarize(rows):
    out=[]
    for split in ['repeat','new','all']:
        for kind in ['both','bottle','cup']:
            for cond in ORDER:
                sub=[v for v in rows if v['condition']==cond and (kind=='both' or v['kind']==kind) and (split=='all' or v['subset']==split)]
                if not sub:continue
                out.append(dict(subset=split,item=kind,condition=cond,label=name(cond),n=len(sub),**{m:sum(int(q[m]) for q in sub)for m in METRICS},
                    spill_trials=sum(int(q['spill'])>0 for q in sub)))
    return out
def compare(rows):
    by={(v['scene'],v['condition']):v for v in rows}
    out=[]
    sets=[(k+'B'+g,k+'T'+g,'tuning') for k in GROUPS for g in '23']
    sets+=[(k+v+'2',k+v+'3','supervision') for k in GROUPS for v in 'BT']
    sets+=[('L',k,'local') for k in ORDER[1:]]
    for left,right,axis in sets:
        for s in NAMES:
            if (s,left) not in by or (s,right) not in by:continue
            l=by[s,left];r=by[s,right];assert l['initial']==r['initial']
            out.append(dict(axis=axis,subset=r['subset'],scene=s,left=left,right=right,left_run=l['run_id'],right_run=r['run_id'],
              left_strict=l['strict'],right_strict=r['strict'],strict_change=int(r['strict'])-int(l['strict']),
              left_clean=l['clean20'],right_clean=r['clean20'],clean_change=int(r['clean20'])-int(l['clean20'])))
    return out
def run(partial=False,pack=False,verify=False):
    assert __debug__ and sum([partial,pack,verify])==1
    plan=load(OUT/'plan.json')
    for f,d in plan['files'].items():assert sh((OUT.parents[1]/f).read_bytes())==d,f
    assert all(plan['files'][f]==load(SEVEN/'plan.json')['files'][f] for f in plan['frozen'])
    demos=a.read(OUT/'demonstrations.csv')
    assert len(demos)==68 and sum(v['split']=='train'for v in demos)==17 and sum(v['split']=='validation' for v in demos)==3
    tr,val=({v['scene']for v in demos if v['split']==t} for t in ['train','validation'])
    assert not tr&val and (tr|val)<=set(NAMES[:12])
    old=a.old()
    archive=[v for v in a.read(SEVEN/'trials.csv') if v['grip']=='fixed' and v['group'] in ('2','3','5')]
    controls={v['scene']:v for v in archive if v['setup']=='L'}
    base=[table(v,'P7',False) for v in archive if v['setup']!='L']
    assert len(controls)==12 and len(base)==72
    rows=[];dec=[];calls=[];events=[];fits={};hashes={}
    for k in GROUPS:
        assert list(map(list,lane(k)))==plan['cases'][k]
        if not partial:fits[k]=proof(k,verify)
        root=LIVE/k
        target=OUT/(k+'.zip')
        with (zipfile.ZipFile(target,'r' if verify else 'w',zipfile.ZIP_DEFLATED,compresslevel=2) if not partial else contextlib.nullcontext()) as z:
            for j,(c,i,tuned) in enumerate(lane(k),1):
                key=f'{k}{j:03}';item=f'runs/{j:02}.npz'
                if partial and not (root/item).exists():continue
                def fetch(f):
                    blob=z.read(f) if verify else (root/f).read_bytes()
                    if pack:z.writestr(f,blob)
                    hashes[k+'/'+f]=sh(blob)
                    return blob
                def obs(h):return fetch('supervise/'+h['key']+'.npz')
                data=fetch(item)
                try:row,cmd,inf,ev,backend=a.audit(data,key,c,i,'fixed',obs,old)
                except Exception:
                    print('Check',key,c,i,tuned);raise
                if c!='L':
                    assert backend['tuned']==tuned and backend['max_change']>backend['base_drift']
                    if not partial:assert all(backend[t]==v for t,v in fits[k]['check'].items())
                if i<12:assert controls[row['scene']]['initial']==row['initial']
                rows.append(table(row,'P8',tuned));dec.extend(cmd);calls.extend(inf);events.extend(ev)
    for s in NAMES:assert len({v['initial']for v in rows+base if v['scene']==s})<=1,s
    assert len({(v['condition'],v['scene'])for v in rows+base})==len(rows)+len(base)
    checks=[]
    for r in rows:
        if r['condition']=='L' and r['scene']in controls:
            oldrow=controls[r['scene']]
            checks.append(dict(scene=r['scene'],old_id=oldrow['run'],new_id=r['run'],old_strict=oldrow['strict'],new_strict=r['strict'],
               old_clean=oldrow['clean20'],new_clean=r['clean20'],same_outcome=int(all(int(oldrow[q])==r[q]for q in ['strict','clean20','lift','grasp'])),late_ticks=r['late_ticks']))
    stats=dict(trials=len(rows),archived=len(base),fresh_trials=sum(r['subset']=='new'for r in rows),
               commands=len(dec),assigned=sum(r['astra']for r in rows),received=sum(r['received']for r in rows),
               load_commands=sum(r['decisions_with_weight']for r in rows),inferences=len(calls),
               local_repeated=sum(r['same_outcome']for r in checks),ticks=sum(r['steps']for r in rows),late=sum(r['late_ticks']for r in rows),
               late_model_ticks=sum(r['late_ticks']for r in rows if r['condition']!='L'),files=len(hashes))
    print(stats,flush=True)
    print('Completed | grasp / lift / clean / strict')
    for r in summarize(rows):
        if r['subset']=='all' and r['item']=='both':print(r['condition'],r['n'],*[r[q]for q in ['grasp','lift','clean20','strict']])
    if partial:return
    assert len(rows)==162 and len(checks)==12 and stats['fresh_trials']==78 and stats['assigned']==72
    comp=rows+base;pairs=compare(comp)
    assert len(pairs)==24*18
    for title,records in [('trials',rows),('matrix',comp),('pairs',pairs),('local',checks),('summary',summarize(comp)),('decisions',dec),('inference',calls),('events',events)]:
        p=OUT/(title+'.csv')
        if pack:write(p,records)
        else:assert a.read(p)==[{k:str(v) if v is not None else '' for k,v in r.items()} for r in records],title
    for title,info in [('audit',stats),('hashes',hashes),('fits',fits)]:
        p=OUT/(title+'.json')
        if pack:a.save(p,info)
        else:assert load(p)==info
if __name__=='__main__':run('--partial'in sys.argv,'--pack'in sys.argv,'--verify'in sys.argv)
