"""Draw the paired transfer rates and document release and repeatability checks."""
import csv, json, sys
from pathlib import Path
from collections import defaultdict
from .plan import ARMS
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'charts'))
from build import Page, GREEN, BLUE, INK, MUTED, TRACK
from summarize import LOCAL
def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))
def report(out):
    paired=read(out/'paired.csv')
    data=read(out/'trials.csv')
    pairs={(r['arm'],r['split']):{k:int(v) for k,v in r.items() if k not in ('arm','split')} for r in paired}
    n=pairs['local','new']['n']
    assert all(pairs[a,'new']['n']==n for a in ARMS)
    pg=Page(1042)
    pg.title('PHASE  09   /   '+('FINAL' if len(data)==590 else 'IN PROGRESS'),'Verified releases by controller',
             f'{n} matched moving scenes per controller, half bottles and half cups. Higher counts mean more verified releases.')
    pg.rule(224)
    pg.text(52,274,'CONTROLLER OR TRAINING DATA',22,'bold',GREEN)
    pg.box(506,263,23,18,BLUE,3)
    pg.text(541,274,'Original MuJoCo',23,'bold',BLUE)
    pg.box(805,263,23,18,GREEN,3)
    pg.text(838,274,'LitchiCore GPU',23,'bold',GREEN)
    pg.text(1291,274,'Change',23,'bold',align='m')
    for j,a in enumerate(ARMS):
        y=341+93*j
        r=pairs[a,'new']
        pg.text(52,y,LOCAL[a],26,'bold' if j==0 else 'sans',limit=419)
        for offset,color,k in ((-16,BLUE,'original_strict'),(16,GREEN,'litchi_strict')):
            pg.box(506,y+offset-11,575,22,TRACK,4)
            if r[k]:pg.box(506,y+offset-11,575*r[k]/n,22,color,4)
            pg.text(1135,y+offset,r[k],25,'bold',color,'m')
        pg.text(1291,y,f"{r['litchi_strict']-r['original_strict']:+d}",27,'bold',align='m')
    pg.rule(774)
    pg.text(52,821,'OBJECT BREAKDOWN    /    ORIGINAL  →  LITCHICORE',22,'bold',GREEN)
    for j,a in enumerate(ARMS):
        x=52+j*271
        pg.text(x,871,['Frozen','Public','+ π0.5','+ Versal-9B','+ Versal-16B'][j],23,'bold')
        pg.text(x,911,"Bottles   {} → {} / {}".format(pairs[a,'bottle']['original_strict'],pairs[a,'bottle']['litchi_strict'],n//2),23,'sans',MUTED)
        pg.text(x,945,"Cups      {} → {} / {}".format(pairs[a,'coffee']['original_strict'],pairs[a,'coffee']['litchi_strict'],n//2),23,'sans',MUTED)
    pg.text(52,1003,'The controller must land the item cleanly and withdraw without touching it again. Both simulations use beads for spills.',22,'sans',MUTED,limit=1336)
    pg.export(out/'comparison.png')
    same=('skills','student_pi','student_16b')
    weights=json.loads((ROOT.parent/'nine/results/weights.json').read_text())
    assert all(weights[k]['bottle']==weights['skills']['bottle'] for k in same)
    bottles=defaultdict(list)
    for r in data:
        if r['kind']=='bottle' and r['split']=='new' and r['arm'] in same:bottles[r['scene']].append(r)
    assert all(len(t)==3 for t in bottles.values())
    diff=lambda k:sum(len({r[k] for r in t})>1 for t in bottles.values())
    lines=['# Phase 9 on LitchiCore','',f'**{len(data)} scored attempts** across {n} test scenes and {len(data)//5-n} repeat scenes. Each scene has all five controllers. The simulations use rigid bodies and 28 beads in each cup.','',
           '![Matched controller comparison](comparison.png)','',
           '## Test scenes','',
           'A verified release requires a clean landing followed by the hand clearing the item without touching it again during the recording. The last two columns count the scenes that switched from failure to success or from success to failure on the GPU.','',
           '| Setup | Original verified | GPU verified | GPU clean | Bottles verified | Cups verified | Gained | Lost |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for a in ARMS:
        r=pairs[a,'new']
        lines.append(f"| {LOCAL[a]} | {r['original_strict']}/{n} | {r['litchi_strict']}/{n} | {r['litchi_clean20']}/{n} | {pairs[a,'bottle']['litchi_strict']}/{n//2} | {pairs[a,'coffee']['litchi_strict']}/{n//2} | {r['gained']} | {r['lost']} |")
    lines+=['','## Repeatability','',
            f'The public, π0.5 and Versal-16B variants use the same fallback settings for bottles. On {diff("actions")} of {len(bottles)} test bottles their GPU action streams differed. On {diff("strict")} bottles at least one of those three runs had a different verified outcome. This measures variation between runs under shared bottle settings. It limits how confidently we can attribute a score difference to the training examples.','',
            'The Mac and GPU runs share the task, scene specifications, controllers and scoring. Their simulator versions, contact solvers, devices and camera rendering differ. These are scores for small local policies. The named VLAs supplied earlier examples only. Neither Astra nor a large model ran live.','',
            '[Scoring and methods](../README.md) · [All scores](paired.csv) · [Trial records](trials.csv)']
    (out/'README.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':report(ROOT/'results')
