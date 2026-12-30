"""Audit paired LitchiCore checkpoints and match to the LitchiCore Phase 9 rows."""
from pathlib import Path
import json,csv,sys
from litchi.plan import blocks, ARMS

def write(filename, rows):
    with filename.open('w',newline='') as f:
        out=csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def compare(raw, out):
    out.mkdir(parents=True,exist_ok=True)
    original=Path(__file__).resolve().parent.parent/'litchi/results/trials.csv'
    with original.open() as f:
        baseline={(int(r['index']),r['arm']):r for r in csv.DictReader(f)}
    data={}
    for file in sorted(raw.glob('[0-9][0-9].json')):
        b=int(file.stem)
        rows=json.loads(file.read_text())
        assert [(r['index'],r['arm']) for r in rows]==list(blocks()[b])
        for r in rows:
            key=(r['index'],r['arm'])
            assert key not in data
            ref=baseline[key]
            assert all(r[k]==ref[k] for k in ('scene','kind','split','initial','image'))
            assert r['physics_ticks']==25*r['steps'] and 0<r['steps']<=400
            assert 0<=r['spill']<=28 and (r['kind']=='coffee' or not r['spill'])
            assert r['clean20']==int(r['placed'] and not (r['spill'] or r['tipped'] or r['dropped']))
            assert r['strict']==int(r['clean20'] and r['clear'] and not r['recontact'])
            assert r['clear']==('clearance_verified' in r['events'])
            if r['clear']:
                e=r['events']
                assert e['place_requested'] < e['release'] < e['clearance_verified']
            assert all(len(r[k])==64 for k in ('actions','initial','image'))
            if r['arm']!='local':
                other=data[r['index'],'local']
                assert (r['image'],r['initial'])==(other['image'],other['initial'])
            r['events']=json.dumps(r['events'],sort_keys=True)
            data[key]=r
    assert data
    write(out/'trials.csv',list(data.values()))
    results=[]
    for split in ('new','bottle','coffee','anchor'):
        for arm in ARMS:
            ks=[k for k,r in data.items() if k[1]==arm and (r['split']==split or (r['split']=='new' and r['kind']==split))]
            if not ks:continue
            line=dict(split=split,arm=arm,n=len(ks))
            for field in ['grasp','lift','hold','clean20','strict','spill','tipped','dropped']:
                for name,obj in [('p9',baseline),('p10',data)]:
                    line[name+'_'+field]=sum(int(obj[k][field])>0 for k in ks)
            line['gained']=sum(data[k]['strict'] and not int(baseline[k]['strict']) for k in ks)
            line['lost']=sum(int(baseline[k]['strict']) and not data[k]['strict'] for k in ks)
            results.append(line)
            if split=='new':print(arm,len(ks),line['p9_strict'],line['p10_strict'])
    write(out/'paired.csv',results)
    print(len(data),'trials across',len(data)//5,'matched scenes')
if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
