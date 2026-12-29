"""Explain failures and local interventions using the recorded commands and contacts."""
from .audit import *
def category(v,aux,mode,ev):
    if int(v['strict']):return 'Verified release'
    if int(v['clean20']):return 'Touched again' if int(v['clear']) else 'Release unverified'
    if int(v['spill']):return 'Contents lost'
    if int(v['dropped']):return 'Dropped'
    if int(v['tipped']):return 'Tipped'
    if not int(v['lift']):return 'No lift'
    if not int(v['hold']):return 'Hold incomplete'
    if not int(v['arrived']):return 'Carry incomplete'
    if not int(v['release']):return 'No release'
    return 'Landing unstable'

def calculate(v,data):
    r,d,q,t,x,u,p,w,mode,pred=a.unpack(data)
    assert (v['initial'],v['setup'] if 'setup'in v else r['code'])==(r['initial'],r['code'])
    assert v['scene']==r['case'] and int(v['clean20'])==int(r['final']['clean'])
    start=next((i for i,h in enumerate(t) if h[11]),len(t))
    clear=next((e['step'] for e in r['events']if e['event']=='clearance_verified'),None)
    contact=np.where(x[clear:,1]>0)[0] if clear else []
    assert (r['final']['clean'] and clear is not None and not len(contact))==bool(int(v['strict']))
    def time_of(evt):
        return next((round(e['step']/20,2)for e in r['events']if e['event']==evt),None)
    lat=[z['inference_ms']for z in q if 'used'in z]
    changed=np.any(np.abs(u[:,:6]-w[:,:6])>1e-6,axis=1)
    assert changed.sum()==int(v['local_motion_changes'])
    issued=[h['command']['pace']for h in d]
    last=r['final']
    def first(seq):return round((int(np.argmax(seq))+1)/20,2) if np.any(seq) else None
    return dict(run_id=v['run_id'],condition=v['condition'],scene=v['scene'],subset=v['subset'],
        outcome=category(v,x,mode,r['events']),last_stage=str(mode[-1]),duration_s=len(t)/20,
        contact_s=first(t[:,10]),lift_s=first(t[:,11]),hold_s=time_of('hold_passed'),
        arrived_s=time_of('zone_entered'),opened_s=time_of('release'),cleared_s=time_of('clearance_verified'),
        touch_again_s=round((int(contact[0])+clear+1)/20,2) if len(contact) else None,
        peak_lift_cm=last['peak_lift_cm'],peak_tilt_deg=last['peak_tilt_deg'],end_gap_cm=last['final_table_center_gap_cm'],
        spilled_beads=last['lost'],weight_g=v['true_g'],estimate_g=v['estimate_g'],
        first_decision_s=v['first_decision_s'],pace_first=issued[0]if issued else None,pace_last=issued[-1]if issued else None,
        changed_pace=int(len(set(issued))>1),load_decisions=v['decisions_with_weight'],
        median_ms=round(statistics.median(lat),2)if lat else None,model_ticks=last['policy_ticks'] if v['condition']!='L' else 0,
        controller_motion_pct=round(100*changed.mean(),2),local_finger_ticks=v['local_finger_changes'],
        local_after_lift_pct=round(100*changed[start:].mean(),2) if start<len(t) else None,late_ticks=v['late_ticks'],
        final_x_mm=round(t[-1,7],2),final_y_mm=round(t[-1,8],2))
def run():
    data=a.read(OUT/'matrix.csv')
    metrics=[]
    with contextlib.ExitStack() as stack:
        files={(phase,k):stack.enter_context(zipfile.ZipFile(d/(k+'.zip')))for phase,d in [('P7',SEVEN),('P8',OUT)]for k in GROUPS}
        for v in data:
            key=v['run']
            metrics.append(calculate(v,files[v['source'],key[0]].read(f'runs/{int(key[1:]):02}.npz')))
    write(OUT/'diagnostics.csv',metrics)
    for k in ORDER:
        m=[v for v in metrics if v['condition']==k and v['subset']=='new']
        print(k,collections.Counter(r['outcome']for r in m))
    timing=[]
    for k in ORDER:
        v=[h for h in data if h['condition']==k and h['source']=='P8']
        m=[h for h in metrics if h['condition']==k and h['run_id'].startswith('P8')]
        def median(q):
            nums=[float(d[q])for d in m if d[q]is not None and d[q]!='']
            if nums:return round(statistics.median(nums),3)
        timing.append(dict(condition=k,attempts=len(v),median_prediction_ms=median('median_ms'),
           median_first_instruction_s=median('first_decision_s'),before_close=sum(int(t['first_before_close']or 0)for t in v),
           load_decisions=sum(int(t['load_decisions'])for t in m),pace_revisions=sum(t['changed_pace']for t in m),
           adjusted_movement_pct=round(100*sum(int(h['local_motion_changes'])for h in v)/sum(int(h['steps'])for h in v),2),
           late_steps=sum(int(t['late_ticks'])for t in m)))
    write(OUT/'timing.csv',timing)
if __name__=='__main__':run()
