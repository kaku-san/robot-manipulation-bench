"""Check complete published tables, every recording and the 100 Hz pose tracks."""
import csv,hashlib,json,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from litchi.plan import ARMS,blocks

R=Path(__file__).resolve().parent
def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def check(r):
    movie=R/'videos'/r['video']
    pose=R/'poses'/(movie.stem+'.npz')
    assert sha(movie)==r['video_sha256'] and sha(pose)==r['pose_sha256'],movie
    steps=int(r['steps'])
    assert int(r['physics_ticks'])==25*steps
    data=np.load(pose,allow_pickle=False)['pose']
    assert data.shape==(steps*5,8) and np.all(np.isfinite(data)),pose
    assert np.allclose(np.diff(data[:,0]),.01,atol=1e-7)
    assert np.allclose(np.linalg.norm(data[:,4:],axis=1),1,atol=.00001)
    out=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(movie),
                '-map','0:v:0','-progress','pipe:1','-f','null','-']).decode()
    assert int(out.split('frame=')[-1].splitlines()[0])==int(r['frames'])==(steps+1)//2+1,movie
    e=json.loads(r['events'])
    assert int(r['clear'])==int('clearance_verified' in e)
    if int(r['clear']):assert e['place_requested']<e['release']<e['clearance_verified']
    assert int(r['clean20'])==int(int(r['placed']) and not any(int(r[k]) for k in ('dropped','tipped','spill')))
    assert int(r['strict'])==int(int(r['clean20']) and int(r['clear']) and not int(r['recontact']))
    return int(r['frames'])

def audit():
    test,replays,fresh=[read(R/'results'/(s+'.csv')) for s in ('trials','replays','holdout')]
    assert (len(test),len(replays),len(fresh))==(590,8,40)
    assert [(int(r['index']),r['arm']) for r in test]==[k for block in blocks() for k in block]
    assert len({r['scene'] for r in fresh})==20
    assert {r['scene'] for r in fresh}.isdisjoint(r['scene'] for r in test)
    baseline={(r['scene'],r['arm']):r for r in read(R.parent/'litchi/results/trials.csv')}
    def same(a,b):return all(a[k]==b[k] for k in ('image','initial','kind'))
    assert all(same(r,baseline[r['scene'],r['arm']]) for r in test+replays)
    for c in set(r['scene'] for r in fresh):
        a,b=[r for r in fresh if r['scene']==c]
        assert same(a,b) and {a['series'],b['series']}=={'prior','revised'}
    for g in [test,fresh]:
        for c in set(r['scene'] for r in g):
            assert len(set((r['image'],r['initial']) for r in g if r['scene']==c))==1
    allrows=test+replays+fresh
    assert len(set(r['video'] for r in allrows))==len(allrows)
    assert set(r['video'] for r in allrows)=={p.name for p in (R/'videos').glob('*.mp4')}
    assert len(list((R/'poses').glob('*.npz')))==len(allrows)
    with ThreadPoolExecutor(4) as pool:
        total=sum(pool.map(check,allrows))
    print(len(allrows),'matched records, clips and tracks.',total,'frames decoded.')
if __name__=='__main__':audit()
