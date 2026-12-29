"""Reconcile by initial images, grip setting, arm, scene and model across both phases."""
import csv,json
from .audit import table,OUT,NAMES
from pathlib import Path
KEYS='s20_grasped s20_lifted s20_placed hold_pass arrived lowering opened clear s12_clean controlled12 s20_clean controlled20 untouched s20_dropped s20_lost s20_tipped'.split()
def get(path):
    def read(name):return list(csv.DictReader((path/(name+'.csv')).read_text().splitlines()))
    states={(r['trial'],r['law']):r for r in read('diagnosis')}
    trials={(r['trial'],r['arm']):r for r in read('trials')}
    assert trials.keys()==states.keys() and len(trials)==120
    for k,r in trials.items():
        s=states[k]
        r['untouched']=s['verified_clean_without_recontact'] or '0'
        assert int(r['untouched'])<=int(r['controlled20'])<=int(r['s20_clean'])
        r['recontact_ticks']=s['touch_ticks_after_clearance']
        r['outcome']=s['outcome']
        r['Astra_applied']=int(int(r['decisions'])>0)
    return trials

def main():
    old=get(OUT.parents[1]/'land'/'results')
    new=get(OUT)
    paired=[]
    for k,a in old.items():
        b=new[k]
        p={field:a[field] for field in ('order','trial','arm','controller','scene','kind','model','initial')}
        assert all(b[field]==v for field,v in p.items())
        p['setup']=NAMES[int(a['group'])]
        for field in KEYS+['recontact_ticks','clean_s','decisions','outcome']:
            p['p4_'+field]=a[field];p['p5_'+field]=b[field]
        paired.append(p)
    table(OUT/'phase45.csv',paired)
    groups={}
    for k,r in new.items():
        for code in ['all','tracked' if k[1]!='control' else 'controls',r['arm'],
                NAMES[int(r['group'])],r['controller'],r['model'],r['scene'],r['kind'],
                r['controller']+'_'+r['arm'],r['kind']+'_'+r['arm'],
                NAMES[int(r['group'])]+'_'+r['arm'],r['kind']+('_tracked' if k[1]!='control' else '_controls')]:
            groups.setdefault(code,[]).append(k)
    results=[]
    for name,keys in groups.items():
        assert len(keys)==len(set(keys))
        v=dict(group=name,n=len(keys))
        for field in KEYS+['Astra_applied']:
            a=[int(old[k][field]) for k in keys]
            b=[int(new[k][field]) for k in keys]
            v['p4_'+field]=sum(a)
            v['p5_'+field]=sum(b)
            if field in ['s12_clean','s20_clean','controlled20','untouched']:
                v['gained_'+field]=sum(y>x for x,y in zip(a,b))
                v['lost_'+field]=sum(y<x for x,y in zip(a,b))
        results.append(v)
        if name in ('tracked','all','fixed','adaptive','cup_tracked','bottle_tracked',*NAMES):
            print(name,len(keys),*[f"{v['p4_'+f]}→{v['p5_'+f]}" for f in ['s20_lifted','arrived','s12_clean','s20_clean','controlled20','untouched']])
    table(OUT/'by_setup.csv',results)

if __name__=='__main__':main()
