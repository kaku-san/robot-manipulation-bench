"""Find the interval between lift verification, load sensing, movement and grip loss."""
import csv,collections,json,sys
from .audit import read,write,OUT,LIVE
from .metrics import median,total,get,sliced
def run(partial=False):
    root=LIVE if partial else OUT
    trials=read(root/'trials.csv')
    events=collections.defaultdict(list)
    for event in read(root/'events.csv'):events[event['run']].append(json.loads(event['details']))
    out=[]
    for r in trials:
        if not int(r['tracked']):continue
        history=events[r['run']]
        if not history:continue
        for e in history:
            if e['event']!='lost_grip':continue
            seq=[z for z in history if z['step']<=e['step'] and z['attempt']==e['attempt']]
            def first(name):return next((v['step'] for v in seq if v['event']==name),None)
            def lead(name):return (e['step']-first(name))*50 if first(name) is not None else None
            def point(name):return round((first(name)-1)*.05,2) if first(name) is not None else None
            assert first('verified') is not None
            out.append(dict(**{k:r[k] for k in ('run','setup','model','scene','split','kind','grip','clean20','strict')},
                 attempt=e['attempt'],loss_s=round((e['step']-1)*.05,2),
                 stage='before hold passed' if not first('hold_passed') else ('after entering zone' if first('zone_entered') else 'after hold before zone'),
                 weighed=int(bool(first('weigh'))),warning=int(bool(first('slip_warning'))),
                 prediction=int(bool(first('slip_forecast'))),verified_s=point('verified'),load_s=point('weigh'),
                 hold_passed_s=point('hold_passed'),first_speed_stage_s=point('speed_stage'),
                 first_brake_s=point('slip_warning'),first_forecast_s=point('slip_forecast'),
                 ms_after_weigh=lead('weigh'),forecast_lead_ms=lead('slip_forecast'),brake_lead_ms=lead('slip_warning')))
    if out:write(root/'losses.csv',out)
    for kind in ('bottle','cup'):
        rows=get(out,kind=kind)
        print(kind,'events',len(rows),'trials',len(set(r['run'] for r in rows)),'stages',dict(collections.Counter(r['stage'] for r in rows)), 'weighed',total(rows,'weighed'),'forecast',total(rows,'prediction'),'brake',total(rows,'warning'))
        assert len(set(r['run']for r in rows))==total(get(trials,kind=kind),'lost_grip')
if __name__=='__main__':run('--partial' in sys.argv)
