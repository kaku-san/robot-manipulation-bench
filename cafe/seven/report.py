"""Build the field guide data and the public report from verified trials only."""
from .audit import read,save,OUT,LABELS,GROUPS
from .metrics import get,median,total,tally,group
from collections import Counter
import json
M={'pi05':'π0.5-LIBERO','versal9b':'Versal-9B','versal16b':'Versal-16B'}
URL='https://huggingface.co/kakusanjain/robot-manipulation-bench'
LINK=URL+'/resolve/main/seven/results/'
VIEW='https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/seven.html'
def csv(name):return read(OUT/(name+'.csv'))
def pct(a,b):return str(round(100*a/b,1))+'%' if b else '—'
def word(x,y,metric='clean20'):return tally(x,metric)+' vs '+tally(y,metric)
def single(rows,**kv):
    x=get(rows,**kv)
    assert len(x)==1,kv
    return x[0]
def report():
    from .closing import main as trace_closing
    trace_closing(False)
    trials=csv('trials');summary=csv('summary')
    changes=csv('changes');details=csv('instructions')
    timing=csv('timing');decisions=csv('decisions');loss=csv('losses');alerts=csv('alerts')
    previous=csv('phase6_pairs')
    old=csv('pairs')
    assert [len(trials),len(previous),len(old),len(details)]==[372,300,120,72]
    restart=json.loads((OUT/'recovery.json').read_text())
    interruption=f"Two connection interruptions left 189 complete recordings. We retained them all. Three final workers ran the other 183 slots with a private backup. Of all 372 slots, {restart['prior_scores']} had a score logged before their first complete recording. Those first scores included {restart['initial_clean']} clean transfers. The corresponding recorded trials had {restart['new_clean']}, with {restart['gained']} changes to pass and {restart['lost']} to fail. We used one complete recording per slot. The recovery workers received the first applied tick of earlier assisted decisions, with no instruction, speed or outcome. Costs include all nine jobs."
    cost=json.loads((OUT/'cost.json').read_text())
    audit=json.loads((OUT/'audit.json').read_text())
    def delta(c,k):return single(changes,comparison=c,field='all',metric=k)
    def summary_score(p,b,k,m,dim='group'):
        a=get(summary,phase=p,subset=b,dimension=dim,value=k)
        if not a or not a[0][m]:return '—'
        return a[0][m]+'/'+a[0]['strict_n' if m=='strict' else 'n']
    def fraction(a,m='clean20'):return tally(a,m)
    a5=delta('p5_p7','clean20');a6=delta('p6_p7','clean20')
    a6s=delta('p6_p7','strict');a5s=delta('p5_p7','strict')
    orig=int(single(summary,phase=6,subset='common120',dimension='all',value='all')['clean20'])
    assert orig==18
    live=get(trials,group=3);script=get(trials,group=7);auto=get(trials,group=2)
    assert len(live)==len(script)==len(auto)==72
    paired=get(details,both='1');exact=get(details,exact='1')
    before=[r for r in live if r['first_before_close']=='1']
    replies=total(live,'received')
    opportunities=sum(r['first_before_close']!='' for r in live)
    weight=total(live,'decisions_with_weight')
    b=get(loss,kind='bottle');al=get(alerts,kind='bottle')
    assert len(b)==len(al)
    alltracked=get(trials,tracked=1)
    bt=get(alltracked,kind='bottle');ct=get(alltracked,kind='cup')
    alertb=sum(int(r['active'])>0 for r in al)
    live_script=delta('live_script','clean20')
    def ex(kind):
        pick=[r for r in paired if r['scene'][0]==kind] or [r for r in details if r['scene'][0]==kind]
        r=max(pick,key=lambda r:(r['live_strict']!=r['script_strict'],r['live_clean20']!=r['script_clean20'],int(r['exact']),r['live_hold']!=r['script_hold']))
        return dict(scene=r['scene'],policy=next(k for k,v in GROUPS.items()if v==r['model']),grip=r['grip'],tick=39,view='duel')
    example=ex('C')
    S=dict(lead=f"Across the same 300 conditions, Phase 6 finished {a6['left']} clean transfers and Phase 7 finished {a6['right']}. The stricter count changed from {a6s['left']} to {a6s['right']} out of {a6s['n']} eligible trials.",
      script=f"With the same local controller, live Astra finished {fraction(live)} clean transfers. A preset instruction finished {fraction(script)}. The live setup passed {live_script['only_left']} pairs that the script missed. The reverse happened {live_script['only_right']} times.",
      planner=f"Both instructions took effect at the same tick in {len(paired)} pairs. In {len(exact)} pairs, even the wording, finger directive and speed matched exactly. The first Astra command took effect before the first closure command reached the fingers in {len(before)} of {opportunities} trials with both events. The frame used for the decision contained a load estimate in {weight} cases.",
      mass=f"Of {len(b)} recorded bottle grip losses, {total(b,'weighed')} followed a weight reading on that grasp and {len(get(b,stage='before hold passed'))} came before the two-second hold passed. The new forecast fired on {total(b,'prediction')} of the grasps that failed. Retries count separately.",
      network=f"The controller applied agent decisions in {audit['received']} of {audit['assigned']} assigned attempts. The simulator ran at 20 Hz without waiting for them. {audit['late']:,} of {audit['ticks']:,} steps started more than 50 ms late. Estimated GPU cost was ${cost['estimated_usd']:.2f}.",
      local="We ran 150 local checks on the six original scenes. One short request lifted 0/12 objects before memory and 8/12 in the selected controller. With continuous commands it finished 6/12 cleanly, compared with 7/12 at baseline. The stricter count was 5/12 for each.",
      next=f"Count a transfer as controlled only if the hand deliberately opens and stays clear. In the 72 paired tests per side, Astra recorded {fraction(live,'strict')} strict passes and the preset recorded {fraction(script,'strict')}. Repeat the same command on the same start before attributing small differences to planning.",
      examples=dict(bottle=ex('B'),cup=example,load=dict(scene='B3',policy='P',grip='fixed',tick=30,view='seven'),start=dict(example,view='seven')))
    assert all(r['directive']=='PICK_PLACE' for r in details)
    S['planner']+=' All 72 live plans selected the preset pickup-and-place option. The live agent varied speed. Its console supplied the wording for that option. Motion predictions could also arrive at different times. Each live plan here was issued once. The local controller handled the load estimate.'
    fast=delta('p6_p7','clean12')
    S['lead']+=f" At the 12-second deadline clean scores fell from {fast['left']} to {fast['right']}."
    earliest={}
    for r in csv('recovery'):
        earliest.setdefault(r['run'],int(r['initial_clean20']))
    def first_count(items):
        return sum(earliest.get(r['run'],int(r['clean20'])) for r in items)
    repeated=[r for r in trials if r['group']!='7']
    interruption+=f" As a sensitivity check, counting the first logged result wherever available gives {first_count(repeated)}/300 clean transfers in the repeated setups, {first_count(live)}/72 for live supervision and {first_count(script)}/72 for the script. We cannot verify deliberate releases from those summary logs."
    S['network']+=' '+interruption
    close_rows=csv('closing')
    x2=get(close_rows,setup='X2')
    remembered=get(x2,closed_using_memory='1')
    close_text=f"In {len(remembered)} of the {len(x2)} Versal-16B runs with local control and no Astra, the first aligned close happened while the immediate request was open. The controller had kept a recent close request alive. Those trials produced {total(remembered,'lift')} lifts and {total(remembered,'strict')} strict transfers. This describes the command log. A replay with memory disabled would be needed to isolate its effect."
    local_summary=S['local']
    S['local']+=' '+close_text
    S['next']+=f" On the six retested scenes, strict transfers declined from {total(get(previous,split='unseen'),'p6_strict')} to {total(get(previous,split='unseen'),'p7_strict')} of {sum(r['p7_strict']!='' for r in get(previous,split='unseen'))}."
    fx=get(alltracked,grip='fixed')
    ad=get(alltracked,grip='adaptive')
    S['mass']+=f" Across both objects, fixed grip made {fraction(fx,'strict')} strict releases and adaptive grip made {fraction(ad,'strict')}. This comparison includes the extra scripted trials."
    save(OUT/'story.json',S)
    table=['| Controller | 5 original | 6 original | 7 original | 6 held out | 7 retest | 7 strict, both sets |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for i,label in enumerate(LABELS):
        nums=[summary_score(p,sub,i,'clean20')for p,sub in [(5,'common120'),(6,'familiar'),(7,'familiar'),(6,'unseen'),(7,'unseen')]]
        table.append('| '+' | '.join([label,*nums,summary_score(7,'both',i,'strict')])+' |')
    top=f"""## Phase 7 · Live Astra and a fixed instruction

**{S['lead']}** On the 120 attempts shared with Phase 5, the clean counts were **{a5['left']} → {orig} → {a5['right']}**.

[Download the interactive replays]({VIEW}) · [Full comparison]({URL}/blob/main/seven/README.md) · [372 trials]({LINK}trials.csv) · [72 instruction pairs]({LINK}instructions.csv) · [300 Phase 6 matches]({LINK}phase6_pairs.csv) · [120 Phase 5 matches]({LINK}pairs.csv)

"""+'\n'.join(table)+f"""

The five scene columns count clean transfers by 20 seconds. Strict requires a verified release without a later touch. Only local controllers record those checks. The retest uses the same six scenes first held out in Phase 6. Each exact setup contributes one complete recording. A dash means unavailable.

**Does Astra add anything here?** {S['script']} {S['planner']} The fixed instruction inherits the time of the live response. This tests the instruction under matched delay. A separate experiment would be needed to measure a script that always starts immediately.
"""
    top+=f"\n**What improved?** With local control and no Astra, the VLAs rose from 8/72 to {fraction(auto)} clean transfers and from 3/72 to {fraction(auto,'strict')} strict passes. With Astra, clean transfers moved from 30/72 to {fraction(live)}, and strict passes from 23/72 to {fraction(live,'strict')}. The largest gain came from the controller without live supervision. These are system comparisons. The models’ weights stayed frozen.\n"
    top+=f"\n**Connection interruption.** Two interruptions left 189 complete recordings. We retained all of them and filled the 183 missing slots. [Compare the first logs and replacements]({LINK}recovery.csv). Estimated GPU cost across all nine jobs was ${cost['estimated_usd']:.2f}.\n"
    detail=['# Phase 7 · Moving bottles and cups','',top,'','## Read this first','',S['next'],'',
        'A clean landing means the object reached the blue table and stayed upright, settled and free of the gripper for ten ticks, with no recorded drop, excessive tip or lost coffee beads. A slip that ends upright can pass. Strict also requires the set-down, release, three clear readings and no later contact through the recording. It is unavailable on configurations without that controller. The simulated coffee uses 28 beads per cup. These are custom MuJoCo results.','',
        '### The three motion models, with clean and strict counts','',
        '| VLA | Original timing | Corrected timing | Minimal Astra | Local | Local + Astra | Local + script |','| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k,name in GROUPS.items():
        def cell(i):
            t=get(trials,setup=k+str(i))
            return fraction(t)+((' · '+fraction(t,'strict')) if i in (2,3,7) else '')
        detail.append('| '+' | '.join([M[name],*[cell(i) for i in (0,1,6,2,3,7)]])+' |')
    detail+=['','Read each two-number cell as clean · strict. Direct Astra and local-only are separate controls without a VLA. The three frozen checkpoints are π0.5-LIBERO, Versal-9B and Versal-16B. No weights were trained. All seven previous configurations retained their order. The 72 additional scripted attempts ran last on the same workers.','',
         '### Compare matched attempts only','','| Set | Metric | Earlier | Phase 7 | Newly passed | Newly failed |','| --- | --- | ---: | ---: | ---: | ---: |']
    for setup,label in [('p5_p7','Phase 5'),('p6_p7','Phase 6')]:
        for field in ('lift','clean12','clean20','strict'):
            r=delta(setup,field)
            detail.append(f"| {label} | {dict(lift='Lifted',clean12='Clean by 12 s',clean20='Clean by 20 s',strict='Strict release')[field]} | {r['left']}/{r['n']} | {r['right']}/{r['n']} | {r['only_right']} | {r['only_left']} |")
    detail+=['','### How did speed and reliability change across the two scene sets?','',
        '| Seven repeated setups | Attempts | Clean by 12 s, P6 to P7 | Clean by 20 s, P6 to P7 | Strict, P6 to P7 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for label,subs in [('Original six',get(previous,split='familiar')),('Held-out six, retested',get(previous,split='unseen')),('Both sets',previous)]:
        cols=[]
        for m in ('clean12','clean20','strict'):
            eligible=[r for r in subs if r['p7_'+m]!='']
            cols.append(str(total(eligible,'p6_'+m))+' → '+str(total(eligible,'p7_'+m))+' of '+str(len(eligible)))
        detail.append('| '+' | '.join([label,str(len(subs)),*cols])+' |')
    detail+=['','The longer deadline matters. Fewer attempts finished cleanly by 12 seconds. Strict passes improved on the original starts and fell on the retest. For moving objects, keep the brief close memory as a candidate and test the grip during the hold and the start of travel. Avoid treating Phase 7 as a universal upgrade.','',
        'All scene pairs were checked using the initial head and wrist image hashes, model, grip and controller. Phase 5 covers five setups on the original six scenes. Phase 6 adds local-only and minimally assisted control plus a second set of six scenes. The second set was excluded from Phase 7 development, but we had already seen Phase 6 scores on it. A new random split would test generalization more strongly.',
       '','### Did the scripted command reach the hand?','',
       'The live supervisor could select grip behavior, wording and speed. The scripted comparison sends a preset conditional PICK_PLACE request at normal speed. It activates on the same 50 ms step as the corresponding live decision. It receives no Astra content. A four-second fallback applies if no live command was received. We flag trials where either side never received its command.','',
       '> Pick up the moving object, lift and hold upright for two seconds, then carry it upright to the stationary blue table and release gently.','',
       '| Subset | Pairs | Live clean | Script clean | Live only | Script only |','| --- | ---: | ---: | ---: | ---: | ---: |']
    for r in get(csv('instruction_breakdown'),metric='clean20'):
        detail.append('| '+' | '.join(str(r[k]) for k in ('subset','n','left','right','only_left','only_right'))+' |')
    detail+=['','The rows overlap. With matching commands and activation tick, remaining variation can include inference scheduling and frame timing. We cannot infer a benefit from reasoning on those pairs. “Local only” is a camera-driven feedback rule that supplies its own commands. It differs from the fixed instruction, which still runs a VLA. The direct agent supplies timed waypoints. In the minimal configuration a VLA and Astra act without the local grip controller.','',
       '## Local development','',local_summary,'',
       '- **7A** Estimate weight from the median of five wrist-force readings during the stationary hold. Set a bounded minimum squeeze for adaptive grip. Fixed grip keeps the original carry effort.',
       '- **7B** Use 65% of the estimated neck length, limited to 24–26 mm below the top on tall objects. Short objects use 60% of measured height. We screened neck, shoulder, lower and body grasps.',
       '- **7C** Retain a close request made within 36 mm for up to 16 ticks. Clear it on stale tracking, a gap over 55 mm, loss of control or explicit planner opening. The 4 mm final alignment checks remain.',
       '- **7D** Look 100 ms ahead from the last four readings. Require two warning signs among contact motion, changing finger gap and falling pressure. A warning briefly slows lateral travel and can raise adaptive effort. The reactive brake remains active.','',
       f"[114 development trials]({LINK}local.csv) · [12 shoulder checks]({LINK}confirmation.csv) · [24 final checks]({LINK}bounded.csv). These local checks use a feedback rule with no VLA or live agent. The sensitivity check included a one-tick close pulse. The combined variant changed both grip depth and the warning threshold. It cannot isolate the effect of either change. The band column in the first two files is the final tracker estimate, which can reset to zero. The final check uses the first aligned closure height.",'',
       '### Did the controller use the close request?','',close_text,'',f"[Every tracked close request]({LINK}closing.csv)",'',
       '## Where did the hand lose contact?','',S['mass'],'',
       f"In the half-second preceding {alertb} of the {len(al)} bottle losses, the old brake was already active during at least one measurable four-sample window. The new forecast is suppressed while braking. Review the [loss timeline]({LINK}losses.csv) and [last ten ticks]({LINK}alerts.csv). Warning counts in the last-ten-ticks file use rounded logs to approximate signal trends. The actual trigger columns come from the recorded events.",'',
       f"With local control, bottles finished **{fraction(bt)}** clean and **{fraction(bt,'strict')}** strict. Cups finished **{fraction(ct)}** clean and **{fraction(ct,'strict')}** strict. This includes the extra scripted trials.",'',
       '## Timing and reproducibility','',S['network'],'',f"[Interrupted job records]({LINK}recovery.csv) · [GPU runtime and cost]({LINK}cost.json)",'','| Motion model | Backend | Batches used | Median ms | p95 ms | Median age when used, ms |','| --- | --- | ---: | ---: | ---: | ---: |']
    for r in timing:
        detail.append('| '+' | '.join([M[r['model']],*[r[k] for k in ('engine','queries','median_ms','p95_ms','median_apply_ms')]])+' |')
    detail+=['','The GPU timing is per model batch. The client and inference worker exchange data during prediction. Age at use includes waiting for the next 50 ms tick. The planner used live camera-derived tracking and hand feedback through a separate authenticated connection. It could not see the scores, true object weight or VLA identity. Two fresh GPT-6.3 Astra agents handled the direct and supervisory controls. Each trial had a 12-second primary deadline and up to 20 seconds total. The controller did not wait for the agents.','',
    'The [frozen manifest]('+LINK+'plan.json) lists the implementation hashes and order. The direct and supervisor consoles are under agents/. The [decisions]('+LINK+'decisions.csv) record the observations and applied ticks. Each worker archive includes the motion traces, camera frames, control requests, model predictions and observations for applied agent packets.','',
    'To verify locally from the benchmark root, download the source and seven/results including P.zip, N.zip and X.zip, carry/results/trials.csv, carry/results/diagnosis.csv and adapt/results/trials.csv. Use the simulator Python environment with NumPy and Pillow. The following audit and analysis commands are offline.','',
    '```sh','python -m seven.audit --verify','python -m seven.metrics','python -m seven.intent','python -m seven.losses','python -m seven.alerts','python -m seven.report','```','','To rebuild the recordings, run `python -m seven.film` with FFmpeg and H.264 support. For the local screens run `python -m seven.local`, `python -m seven.confirmation` and `python -m seven.bounded`. None of these commands start paid workers. Only the backup worker needs SEVEN_BACKUP_BUCKET set to the owner and name of a private Hugging Face bucket.']
    (OUT.parent/'README.md').write_text('\n'.join(detail)+'\n')
    return top
if __name__=='__main__':print(report())
