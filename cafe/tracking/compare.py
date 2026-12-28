"""Summarize the trial rows and check exactly when control changed hands."""
from .report import OUT, table,median,MODELS,ORDER
from pathlib import Path
import csv,json,argparse

def compare(folder,final=True):
    with (folder/'trials.csv').open() as f:
        rows=list(csv.DictReader(f))
    plans=json.loads((folder/'inference.json').read_text())
    scores=json.loads((folder/'scores.json').read_text())
    with (folder/'supervision.csv').open() as f:
        agents={r['trial']:r for r in csv.DictReader(f)}
    def key(row):return row['controller']+'-'+row['scene']
    groups=[]
    for k in ORDER:
        a=[r for r in rows if r['controller']==k]
        if len(a)<6:continue
        def values(c):return [float(r[c]) for r in a if r[c]!='']
        def total(c):return int(sum(values(c)))
        def count(c):return len(values(c))
        def med(c):return median(values(c))
        comparison=[]
        for r in a:
            calls=[x for x in plans[key(r)] if 'used' in x]
            if len(calls)>1 and r['first_raw_close']:comparison.append(int(r['first_raw_close'])<=calls[1]['used'])
        agent=[agents[key(r)] for r in a if key(r) in agents]
        before=[v for v in agent if v['initial_applied_s'] and int(v['first_contact_before_input'])]
        data=dict(controller=k,model=MODELS.get(k[0],'Astra'),condition=a[0]['condition'],
                 trials=len(a),requested_close=count('first_requested_close'),sent_close=count('first_executed_close'),
                 trials_asking_before_replan=sum(comparison),comparable_trials=len(comparison),
                 entered_120mm=count('entered_120mm'),median_request_gap_mm=med('commanded_gap_mm'),
                 median_sent_gap_mm=med('first_close_gap_mm'),modified_ticks=total('tracker_steps'),
                 motion_changes=total('changed_motion_ticks'),grip_changes=total('changed_grip_ticks'),
                 delayed_close_ticks=total('tracker_delays'),tracker_close_events=total('tracker_closures'),
                 total_ticks=total('steps'),hold_ticks=sum(scores[key(r)]['final']['hold_ticks'] for r in a),
                 responses=total('predictions'),rejoins=total('rejoined'),
                 gap_delta_mm=med('delta_gap_500ms_mm'),return_to_old_pose_mm=med('backtrack_500ms_mm'),
                 active_by_12=sum(int(v['applied_by_12s'])>0 for v in agent) if agent else None,
                 active_by_20=sum(bool(v['initial_applied_s']) for v in agent) if agent else None,
                 contact_before_first_guidance=len(before) if agent else None,
                 first_guidance_s=median(float(v['initial_applied_s']) for v in agent if v['initial_applied_s']),
                 command_count=total('decisions'))
        groups.append(data)
    table(folder/'comparison.csv',groups)
    if final:
        assert len(groups)==13
        assert sum(r['total_ticks'] for r in groups)==sum(v['final']['steps'] for v in scores.values())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    p.add_argument('--partial',action='store_true')
    a=p.parse_args()
    compare(a.folder,not a.partial)
