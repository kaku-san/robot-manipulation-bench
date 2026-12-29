"""Re-run the entire CPU-only design screen, or just compile the saved JSON traces."""
from pathlib import Path
import argparse,csv,json,itertools,subprocess,sys

ROOT=Path('../work/carry')
BATCHES={
  'geometry': [k+'/original/brake/normal' for k in ('neck','upper','middle','deep')],
  'geometry2':[k+'/original/brake/normal' for k in ('rim','shoulder')],
  'motion':['shoulder/'+k+'/brake/normal' for k in ('slow','smooth','swift')],
  'recovery':['shoulder/'+k+'/normal' for k in ('smooth/decel','smooth/assist','swift/assist')],
  'release':['shoulder/balanced/decel/'+k for k in ('normal','sustain','settle','centered')],
  'check':['shoulder/balanced/selective/settle'],
  'delay':['shoulder/balanced/decel/settle']
}

def rebuild(out,rerun=False,workers=3):
    rows=[]
    for batch,designs in BATCHES.items():
        delays={'check':'0,18,42','delay':'18,42'}.get(batch,'0')
        cases='345' if batch=='delay' else '012345'
        if rerun:
            subprocess.run([sys.executable,'-B','-m','carry.local',batch,*designs,
              '--scenes',cases,'--delays',delays,'--workers',str(workers)],check=True)
        files=sorted((ROOT/batch).glob('*.json'))
        jobs=list(itertools.product(map(int,cases),('fixed','adaptive'),map(int,delays.split(',')),designs))
        assert len(files)==len(jobs)
        for f,(i,law,delay,recipe) in zip(files,jobs):
            r=json.loads(f.read_text())
            r.pop('events');r.pop('trace')
            r['design']='/'.join(r['design'])
            assert [r[k] for k in ('scene','law','delay_ticks','design')]==['BC'[i//3]+str(i%3),law,delay,recipe]
            assert r['untouched']<=r['verified']<=r['clean20']
            rows.append(dict(batch=batch,**r))
    assert len(rows)==240
    with out.open('w') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(len(rows),'local checks',out)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--rerun',action='store_true')
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--out',type=Path,default=ROOT/'local.csv')
    a=p.parse_args()
    rebuild(a.out,a.rerun,a.workers)
