"""Small, human-readable tables. Input is the validated Phase 2 export."""
import json, csv
from collections import Counter
from .compare import OUT,NAMES
from tracking.report import table, MODELS

def run(out=OUT):
    checks=json.loads((out/'checks.json').read_bytes())
    groups=checks['by_group']
    stable=json.loads((out/'stability.json').read_text())['groups'] if (out/'stability.json').exists() else {}
    clips=json.loads((out/'player.json').read_bytes())['clips']
    matched=[]
    for g in groups:
        c=g['controller']
        if c=='A':model,label='Shared','Direct Astra + tracking'
        elif len(c)==2: model,label=MODELS[c[0]],NAMES[int(c[1])]
        elif c.startswith('all_'):model,label='Three VLAs',NAMES[int(c[-1])]
        elif c=='guarded':model,label='All changed rows','Includes direct Astra once'
        elif c=='unchanged':model,label='Controls','Timing rows'
        else:model,label='All changed rows',c.title()
        row=dict(model=model,setup=label,trials=g['n'])
        for name,field in [('clean_12s','12_clean'),('clean_20s','20_clean'),('level_quarter_second','20_stable_lift'),
                           ('level_one_second','_one_second'),('lift','20_lifted'),('placed','20_placed'),('beads_lost','20_lost')]:
            row[name+'_before']=g['before'+field]
            row[name+'_now']=g['now'+field]
        for name in ('verified','rescan','reclosed','repinched','reverified','clean_after_reclose','contact_loss'):
            row[name]=g[name]
        code={'guarded':'all','cups':'cup','bottles':'bottle'}.get(c,c.replace('all_',''))
        stats=stable.get(code,{})
        for name in ('p1_proof','p2_proof','p1_level_2s','p2_level_2s','p2_hand_still_2s','p2_item_still_2s',
                     'hold_pass','warned','early','cleared','lost_before_pass','slow','medium','full'):
            row[name]=stats.get(name)
        matched.append(row)
    table(out/'scoreboard.csv',matched)
    authorities=[]
    with (out/'decisions.csv').open() as f:
        decisions=list(csv.DictReader(f))
    for key in clips:
        if key[1:2]!='3':continue
        commands=[r for r in decisions if r['trial']==key]
        first=commands[0] if commands else None
        step=int(first['control_tick']) if first else None
        # Steps in events are one-based. The control tick is zero-based and
        # can change the request before the local controller on that tick.
        metrics=dict(trial=key,applied=len(commands),
             first_command_s=float(first['applied_s']) if first else None,
             first_response_s=next((float(x['next_plan_s']) for x in commands if x['next_plan_s']),None))
        for name,items in [('close',['close_requested']),('verified',['verified']),
                           ('failure',['no_pinch','probe_failed','lost_grip','lost_lowering'])]:
            hit=next((e['step']-1 for e in checks['events'][key] if e['event'] in items),None)
            metrics[name+'_tick']=hit
            metrics['input_by_'+name]=int(step is not None and step<=hit) if hit is not None else None
        authorities.append(metrics)
    table(out/'supervisor_timing.csv',authorities)
    details=[]
    for k,clip in clips.items():
        r=clip['row']
        if r['controller'][-1] not in '23A':continue
        names=[e['event'] for e in checks['events'][k]]
        counts=Counter(names)
        if r['s20_clean']:reason='clean'
        elif r['s20_placed']:reason='placed with loss or tip'
        elif not counts['close_requested']:reason='no close executed'
        elif not counts['verified']:reason='no lift test passed'
        elif 'release' in names:reason='released without settled placement'
        elif 'lost_grip' in names or 'lost_lowering' in names:reason='lost a verified grip'
        elif 'place_requested' in names:reason='lowering unfinished'
        else:reason='verified but no set-down'
        details.append(dict(trial=k,outcome=reason,initial_contact=r['first_grasp'],
                     commanded_close=r['first_requested_close'],executed_close=r['first_executed_close'],
                     fine_align_steps=clip['modes'].count('fine_align'),unseen_steps=clip['modes'].count('unseen'),
                     longest_level_s=round(r['max_stable_steps']/20,2),verified_checks=counts['verified'],
                     loss_events=counts['lost_grip']+counts['lost_lowering'],rescans=counts['rescan'],
                     repeat_closures=counts['retry_started'],verified_retries=sum(e['event']=='verified' and e['attempt']>1 for e in checks['events'][k]),
                     last_event=names[-1] if names else '',early_stop=int(r['steps']<400),steps=r['steps'],
                     clean_12=r['s12_clean'],clean_20=r['s20_clean']))
    table(out/'outcomes.csv',details)
    return Counter(r['outcome'] for r in details)
if __name__=='__main__':print(run())
