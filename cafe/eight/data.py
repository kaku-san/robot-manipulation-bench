"""Use only verified, reconstructed Phase 7 demonstrations. Keep whole scenes together."""
import hashlib,json,csv,zipfile,io,os
from pathlib import Path
import numpy as np
OUT=Path('eight/results')
D=Path('../work/eight')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare():
    ts=[json.loads(l) for l in (D/'demos.log').read_text().splitlines() if l.startswith('{')]
    old={r['run']:r for r in csv.DictReader(open('seven/results/trials.csv')) if r['strict']=='1'}
    assert len(old)==len(ts)==68 and set(old)=={r['episode'] for r in ts}
    with zipfile.ZipFile(D/'train.zip','w') as z:
        for t in ts:
            k=t['episode'];r=old[k]
            t['setup']=r['setup']
            t['split']=('validation' if r['scene'] in ('C2','B5') else 'train') if t['replayed'] else 'excluded'
            t['sha256']=''
            if t['replayed']:
                p=D/'examples'/(k+'.npz')
                t['sha256']=digest(p)
                assert t['clean'] and not t['retouch'] and t['max_mm']<=10 and t['scene']==r['scene']
                z.write(p,p.name)
    with open(OUT/'demonstrations.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(ts[0]),lineterminator='\n')
        w.writeheader();w.writerows(ts)
    for split in ['train','validation','excluded']:
        s=[v for v in ts if v['split']==split]
        print(split,len(s),sum(v['kind']=='bottle' for v in s),sum(v['windows']for v in s))
def examples():
    with zipfile.ZipFile(os.environ.get('TRAIN_ZIP','/tmp/train.zip')) as z:
        for t in csv.DictReader(open(OUT/'demonstrations.csv')):
            if t['split']=='excluded':continue
            b=z.read(t['episode']+'.npz');assert hashlib.sha256(b).hexdigest()==t['sha256']
            with np.load(io.BytesIO(b),allow_pickle=False) as data:d=dict(data)
            yield t,d
if __name__=='__main__':prepare()
