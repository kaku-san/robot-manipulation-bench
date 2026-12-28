"""Read the original 20Hz traces. The replay CSV files are always separate.
Run in cafe/ with the simulator's Python and PYTHONPATH=. as described in NOTES.md.
"""
from pathlib import Path
import json, csv
import numpy as np

src=Path('moving/results')
out=Path(__file__).resolve().parent
q=json.loads((src/'inference.json').read_text())
r=json.loads((src/'scores.json').read_text())
ar=np.load(src/'commands.npz',allow_pickle=False)
V='CDEFGHIJLM'
def gap(t):
    return float(np.linalg.norm(t[4:6]-t[7:9]))
def diagnostic(k):
    row=r[k]; t=ar[k+'_trace']; a=ar[k+'_actions']; f=row['final']; c=f['first_close']
    assert c==np.flatnonzero(a[:,6]>0)[0]+1
    arr=row['first_decision_s']; first=row['first_supervised_inference_s']
    v=dict(id=k,controller=row['controller'],close_cmd_s=float(t[c-1,2]),gap_before_first_close_mm=gap(t[c-2]),
      gap_after_first_close_mm=gap(t[c-1]),hand_height_after_close_mm=t[c-1,6],base_height_after_close_mm=t[c-1,9],
      first_astra_received_s=arr,first_guided_arm_s=first,
      close_before_first_message=int(t[c-1,2]<arr) if arr else None,
      close_before_guided_arm=int(t[c-1,2]<first) if first else None,
      first_bead_loss_step=next((int(x[0]) for x in t if x[13]),None),
      peak_tilt_deg=f['peak_tilt_deg'],lost=f['lost'],grasped=int(f['grasped']),lifted=int(f['lifted']),
      tipped=int(f['tipped']),placed=int(f['placed']),clean=int(f['clean']))
    assert abs(v['gap_after_first_close_mm']-row['close_xy_mm'])<.051
    return {n:round(float(x),5) if isinstance(x,(float,np.floating)) else x for n,x in v.items()}
data=[diagnostic(k) for k in r if k[0] in 'B'+V]
with (out/'original.csv').open('w',newline='') as h:
    w=csv.DictWriter(h,fieldnames=list(data[0]),lineterminator='\n')
    w.writeheader(); w.writerows(data)
def make():
    rows=[]
    for two in ['CD','EF','GH','IJ','LM']:
        obs=[x for x in data if x['id'][0] in two]
        ms=np.median([z['inference_ms'] for k in r if k[0] in two for z in q[k] if 'used' in z])
        assert len(obs)==12
        rows.append(dict(model=obs[0]['controller'],pred_ms=round(float(ms),1),
                        close_mm=round(float(np.median([x['gap_after_first_close_mm'] for x in obs])),1),
                        **{key:sum(x[key] for x in obs) for key in ('grasped','lifted','tipped','placed')}))
    return rows
if __name__=='__main__':
    print(make())
    b=[x for x in data if x['id'][0] in V]
    assert len(b)==60 and len(data)==66
    assert sum(x['gap_after_first_close_mm']>50 for x in b)==56
    assert sum(x['gap_before_first_close_mm']>50 for x in b)==55
    assert sum(x['first_astra_received_s'] is not None for x in b)==27
    assert sum(x['close_before_first_message'] or 0 for x in b)==19
    assert sum(x['close_before_guided_arm'] or 0 for x in b)==20
    assert sum(x['lifted'] for x in b)==21 and min(x['peak_tilt_deg'] for x in b if x['lifted'])>=90
    assert sum(x['grasped'] for x in b)==22 and not any(x['placed'] for x in b)
    h=list(csv.DictReader((out/'handoffs.csv').open()))
    col=lambda k:np.array([float(x[k]) for x in h])
    assert len(h)==48 and sum(col('original_gap_after_mm')-col('original_gap_before_mm')>10)==43
    assert sum(col('base_gap_after_mm')>col('brake_gap_after_mm'))==43
    assert all(x['brake_applied']=='True' for x in h)
    assert np.all(col('closer_to_old_pose_after_half_s_mm')>0)
    assert np.max(abs(col('original_gap_after_mm')-col('base_gap_after_mm')))<3
    trial=list(csv.DictReader((out/'replay.csv').open()))
    for mode in ('as_recorded','delay'):
        s=[x for x in trial if x['trial'][0] in V and x['mode']==mode]
        assert len(s)==60 and all(x['placed']=='False' for x in s)
    print('Verified 66 original trajectories, 48 paired handoffs and 60 paired finger replays.')
