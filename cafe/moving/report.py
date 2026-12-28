"""Audit results and export trace files from the real-time trial archive."""
from pathlib import Path
import json,csv,io,zipfile,hashlib,sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent/'work'/'motion'
DEST=HERE/'results'
ITEMS={'B0':'Short amber bottle','B1':'Tall blue bottle','B2':'Wide plum bottle','C0':'Coral cup','C1':'Jade cup','C2':'Ivory cup'}
NAMES={'A':'Fixed depth routine','B':'Astra direct','C':'π0.5-LIBERO','D':'π0.5 + Astra',
       'E':'Versal-9B','F':'Versal-9B + Astra','G':'Tuned Versal-9B','H':'Tuned 9B + Astra',
       'I':'Versal-16B','J':'Versal-16B + Astra','K':'Specialized routine','L':'Versal-4B','M':'Versal-4B + Astra'}
ORDER='ABKCDEFGHIJLM'
LABELS='step tick_s action_s complete_s hand_x_mm hand_y_mm hand_z_mm item_x_mm item_y_mm item_z_mm grasp_ever lift_ever settled_steps lost_beads agent_commands table_x_mm'.split()
SCORES='grasped lifted placed clean lost'.split()

def save_json(name,obj):
    (DEST/name).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n')

def table(name,rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def median(values):
    return round(float(np.median(values)),3) if values else None

def read(path):
    with np.load(path,allow_pickle=False) as a:
        report,decisions,queries=(json.loads(a[k].item()) for k in ('report','decisions','queries'))
        actions=a['actions'];t=a['trace']
        assert a['edges'][0]==0 and a['edges'][-1]==len(a['jpeg']) and (np.diff(a['edges'])>0).all()
        assert len(a['edges'])-1==(len(t)+4)//5
    return report,decisions,queries,actions,t

def validate(r,d,q,a,t):
    code=r['code']
    assert code in ORDER and r['case'] in ITEMS
    assert t.shape==(len(a),len(LABELS)) and a.shape==(len(t),7) and 0<len(t)<=400
    assert np.isfinite(a).all() and np.isfinite(t).all() and np.abs(a).max()<=1.000001
    assert np.all(t[:,0]==np.arange(1,len(t)+1)) and np.all(np.diff(t[:,1])>0)
    assert (t[:,2:4]>=t[:,1:3]).all()
    assert len(d)==r['decision_count']==t[-1,14]
    for j,x in enumerate(d):
        assert x['seen']<=x['used']<len(t) and x['received_s']<=t[x['used'],2]+.0001
        assert t[x['used'],14]>=j+1
    if code=='B' and d:assert np.allclose(a[:d[0]['used'],:6],0)
    if code in "CDEFGHIJLM":
        assert q and any("used" in x for x in q)
        assert all(x["step"]<x["used"] for x in q if "used" in x)
    else:assert not q
    for tag,limit in [('primary',240),('final',400)]:
        score=r[tag];n=score['steps']
        assert 0<n<=limit and n<=len(t)
        if n<limit:assert score['dropped'] or score['placed'] or score['elapsed']>=limit/20-.001
        end=t[n-1]
        assert bool(end[10])==score['grasped'] and bool(end[11])==score['lifted']
        assert bool(end[12]>=10)==score['placed'] and end[13]==score['lost']
        assert score['clean']==bool(score['placed'] and not (score['lost'] or score['tipped'] or score['dropped']))
        closed=np.where(a[:n,6]>0)[0]
        assert score['first_close']==(int(closed[0]+1) if len(closed) else None)
        assert score['agent_commands']==end[14]
        assert n==score['policy_ticks']+score['hold_ticks']
        assert np.max(t[:n,1])<limit/20
    assert r['final']['steps']==len(t)

def run(root=ROOT,require=True):
    results={};hashes={};summary=[];decisions={};queries={};js={}
    saved={};packet_notes=[];archive={}
    DEST.mkdir(exist_ok=True)
    for path in sorted((root/'runs').glob('*.npz')):
        r,d,q,a,t=read(path)
        validate(r,d,q,a,t)
        code=r['code'];case=r['case'];key=code+'-'+case
        assert key not in results and hashes.setdefault(case,r['initial'])==r['initial']
        r['order']=int(path.stem)
        r['controller']=NAMES[code]
        results[key]=r
        archive[key+'_actions']=a
        archive[key+'_trace']=t
        decisions[key]=d
        queries[key]=q
        if d:
            folder='hand' if code=='B' else 'supervise'
            for x in d:
                p=root/folder/(x['key']+'.npz')
                if not p.exists():p=root/'phase2'/folder/(x['key']+'.npz')
                if not p.exists():continue
                with np.load(p,allow_pickle=False) as frame:
                    info=json.loads(frame['meta'].item())
                    assert info['trial']==r['order'] and info['step']==x['seen']
                    saved[key+'-'+str(x['seen'])+'.npz']=p
        for j,x in enumerate(d):
            u=x['used']
            limit=d[j+1]['used'] if j+1<len(d) else len(t)
            deliveries=[z for z in q if u<=z['step']<limit and 'used' in z]
            deployed=deliveries[0]['used'] if deliveries else None
            prompt=x['command']
            applied=round(float(t[u,2]),4)
            packet_notes.append(dict(code=code,case=case,order=r['order'],command=j+1,
                camera_key_step=x['seen'],received_s=x['received_s'],control_step=u+1,
                applied_s=applied,receipt_to_step_ms=round((applied-x['received_s'])*1000,2),
                instruction=prompt['instruction'] if q else '',grip=prompt['grip'] if q else '',
                pace=prompt['pace'] if q else '',poses=len(prompt) if not q else '',
                policy_chunks_from_this_instruction=len(deliveries) if q else '',
                first_new_chunk_s=round(float(t[deployed,2]),4) if deployed is not None else '',
                superseded_before_new_chunk=int(deployed is not None and deployed>=limit) if q else '',
                camera_packet=key+'-'+str(x['seen'])+'.npz'))
        close=r['final']['first_close']
        u=t[close-1] if close else None
        r['close_xy_mm']=round(float(np.linalg.norm(u[4:6]-u[7:9])),1) if close else None
        r['median_inference_ms']=median([x['inference_ms'] for x in q if 'inference_ms' in x])
        r['close_hand_xyz_mm']=u[4:7].round(2).tolist() if close else None
        r['close_object_base_xyz_mm']=u[7:10].round(2).tolist() if close else None
        r['close_s']=round(float(u[2]),3) if close else None
        r['first_supervised_inference_s']=None
        if code in 'DFHJM' and d:
            changes=[x for x in q if 'used' in x and x['step']>=d[0]['used']]
            if changes:r['first_supervised_inference_s']=round(float(t[changes[0]['used'],2]),3)
        js[key]=dict(steps=len(t),first=r['first_command_s'],grasp=r['first_grasp_step'],lift=r['first_lift_step'],
                refusal=r['refusal'],predictions=[[x['step'],x['used'],sum(z['used']<=x['step'] for z in d)] for x in q if 'used' in x],
                moves=[dict(t=x['used'],c=x['command']) for x in d],
                at=[[round(float(np.linalg.norm(u[4:6]-u[7:9]))),int(u[13]),int(g[-1]>0),int(u[14]),int(u[12])] for u,g in zip(t,a)],
                decision=r['first_decision_s'],end=r['final'],primary=r["primary"])
    if require:assert len(results)==len(ORDER)*len(ITEMS)
    rows=[]
    for code in ORDER:
        rs=[results[code+'-'+case] for case in ITEMS if code+'-'+case in results]
        if not rs:continue
        s=dict(code=code,controller=NAMES[code],attempts=len(rs))
        for tag,lab in (('primary','12s'),('final','20s')):
            for m in SCORES:s[lab+'_'+m]=sum(int(r[tag][m]) for r in rs)
            for letter,kind in [('B','bottles'),('C','cups')]:
                s[lab+'_'+kind]=sum(int(r[tag]['clean']) for r in rs if r['case'][0]==letter)
            s[lab+'_agent_decisions']=sum(r[tag]['agent_commands'] for r in rs)
        s.update(vla_guidance_commands_with_outputs=sum(int(x['policy_chunks_from_this_instruction'] or 0)>0 for x in packet_notes if x['code']==code),
            changed_grip_steps=sum(r['final']['changed_grip'] for r in rs),detections_missed=sum(bool(r['refusal']) for r in rs),
            trials_with_decision_by_12s=sum(bool(r['primary']['agent_commands']) for r in rs),
            trials_with_decision_by_20s=sum(bool(r['decision_count']) for r in rs),
            first_motion_command_median_s=median([r["first_command_s"] for r in rs if r["first_command_s"] is not None]),
            first_agent_decision_median_s=median([r['first_decision_s'] for r in rs if r['first_decision_s'] is not None]),
            median_prediction_ms=median([q['inference_ms'] for r in rs for q in queries[code+'-'+r['case']] if 'inference_ms' in q]))
        summary.append(s)
        for r in rs:
            row=dict(code=code,controller=NAMES[code],scene=r['case'],object=ITEMS[r['case']],order=r['order'])
            for tag,lab in (('primary','12s'),('final','20s')):
                for m,v in r[tag].items():
                    if m!='item':row[lab+'_'+m]=int(v) if type(v) is bool else v
            for k in ['first_command_s','first_decision_s','first_supervised_inference_s','first_grasp_step','first_lift_step','close_s','close_xy_mm','refusal','median_inference_ms','predictions','lag_p95_ms','max_lag_ms','late_ticks','initial']:row[k]=r[k]
            rows.append(row)
    audit=dict(attempts=len(rows),ticks=sum(r["final"]["steps"] for r in results.values()),
        late_ticks_over_50ms=sum(r['late_ticks'] for r in results.values()),max_tick_delay_ms=max(r['max_lag_ms'] for r in results.values()),
        distinct_starts=len(hashes),initial_rgb_sha256=hashes,trace_columns=LABELS,agent_decisions=sum(len(d) for d in decisions.values()),
        accepted_frames=len(saved),conditions=len(summary))
    transport=[]
    for key,r in results.items():
        if r['code'] not in 'BDFHJM':continue
        role='hand' if r['code']=='B' else 'supervise'
        folder=root/role if r['order']<=30 else root/'phase2'/role
        ready={x['key'] for x in decisions[key]}
        for status in ('accepted','late','invalid'):
            for p in folder.glob(status+'-send-*.json'):
                info=json.loads(p.read_text())
                if info['trial']!=r['order']:continue
                transport.append(dict(order=r['order'],code=r['code'],case=r['case'],
                    packet=info['key'],status='late_or_invalid' if status=='late' else status,
                    applied=int(info['key'] in ready)))
    if transport:
        table("transmission.csv",sorted(transport,key=lambda v:(v['order'],v['packet'])))
        audit.update(transmitted=len(transport),not_applied=sum(1-x['applied'] for x in transport))
        assert sum(x['applied'] for x in transport)==audit['agent_decisions']
    table('scores.csv',rows)
    table('summary.csv',summary)
    if packet_notes:table('guidance.csv',packet_notes)
    save_json('audit.json',audit);save_json('scores.json',results);save_json('decisions.json',decisions);save_json('inference.json',queries)
    np.savez_compressed(DEST/'commands.npz',**archive)
    if saved:
        with zipfile.ZipFile(DEST/'observations.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            for n,p in saved.items():z.write(p,n)
    (DEST/'player.json').write_text(json.dumps(dict(names=NAMES,order=ORDER,items=ITEMS,results=js,summary=summary),ensure_ascii=False,separators=(',',':')))
    print(len(rows),"trials",len(summary),"conditions",audit["agent_decisions"],"agent commands",len(saved),"frames",audit['late_ticks_over_50ms'],"late ticks")
if __name__=='__main__':run(require='--partial' not in sys.argv)
