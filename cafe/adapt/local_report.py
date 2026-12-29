"""Rebuild the unscored local screen: python -m adapt.local_report [--rerun]."""
from .audit import LIVE,OUT,write,MASS,NAMES
import json,itertools,subprocess,sys
from decimal import Decimal
from collections import defaultdict
PLAN={
'intercept': ('base/base/sense/base lead/base/sense/base short/base/sense/base','012345','fixed','0'),
'geometry': ('base/cap/sense/base base/high/sense/base base/shape/sense/base base/mid/sense/base','012','fixed,adaptive','0'),
'pace': ('mixed/contour/sense/base mixed/contour/sense/slow mixed/contour/sense/pace mixed/contour/sense/quick','012345','fixed,adaptive','0'),
'approach': ('mixed/neckfit/glide/pace mixed/neckfit/gentle/pace mixed/barrel/gentle/pace mixed/base/glide/base','012','fixed,adaptive','0'),
'delay': ('mixed/neckfit/glide/hybrid base/base/sense/base','012345','fixed,adaptive','0,18,42'),
'angle': ('mixed/base/turn/hybrid mixed/base/turnback/hybrid mixed/base/slant/hybrid','012','fixed,adaptive','0,42'),
'window': ('coast/base/sense/base window/base/sense/base mixed/base/match/base','012','fixed,adaptive','0,42')}
def go(repeat=False):
    rows=[]
    for stage,(variants,ids,law,delays) in PLAN.items():
        if repeat:
            subprocess.run([sys.executable,'-Bu','-m','adapt.local',stage,*variants.split(),'--scenes',ids,'--laws',law,'--delays',delays],check=True)
        for j,(scene,l,d,name) in enumerate(itertools.product(ids,law.split(','),delays.split(','),variants.split())):
            r=json.loads((LIVE/stage/f'{j:03}.json').read_text())
            assert (r['scene'],r['law'],r['delay_ticks'],'/'.join(r['design']))==(NAMES[int(scene)],l,int(d),name)
            wt=next((ev['g'] for ev in r['events'] if ev['event']=='weigh'),None)
            rows.append(dict(test=stage,scene=r['scene'],grip=l,delay_s=int(d)/20,variant=name,
                    held=r['held'],zone=r['zone'],clean12=r['clean12'],clean20=r['clean20'],verified=r['verified'],strict=r['untouched'],
                    lost_grip=r['lost_grip'],tipped=r['tip'],lost_beads=r['loss'],true_g=MASS[int(scene)],estimate_g=wt,
                    abs_error_g=round(abs(wt-MASS[int(scene)]),2) if wt else None))
    assert len(rows)==258
    write(OUT/'local.csv',rows)
    for tag in PLAN:
        variants=sorted({r['variant'] for r in rows if r['test']==tag})
        for v in variants:
            a=[r for r in rows if r['test']==tag and r['variant']==v]
            print(tag,v,len(a),*(sum(i[k] for i in a)for k in ('held','zone','clean20','strict')))
if __name__=='__main__':go('--rerun' in sys.argv)
