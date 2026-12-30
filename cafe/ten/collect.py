"""Use python -m ten.collect <exported-worker-directory> in a disposable checkout."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.resolve()))
from ten.compare import write,compare
from ten.audit import read
raw=Path(sys.argv[1])
out=root/'results'
from tempfile import TemporaryDirectory
with TemporaryDirectory() as td:
    for p in raw.glob('scored-??.json'):
        (Path(td)/p.name[7:]).write_bytes(p.read_bytes())
    assert len(list(Path(td).glob('*.json')))==59
    compare(Path(td),out)
for d in ('videos','poses','water'):(root/d).mkdir(exist_ok=True)
for ext,folder in (('mp4','videos'),('npz','poses')):
    for p in raw.glob('*.'+ext):
        dst='water' if p.name.startswith('water-') else folder
        (root/dst/p.name).write_bytes(p.read_bytes())
prior={r['scene']:r for r in read(root.parent/'litchi/results/trials.csv') if r['arm']=='local'}
def load(p):return json.loads(p.read_text())
def rows(prefix):
    result=[]
    for file in sorted(raw.glob(prefix+'-*.json')):
        r=load(file)
        r['events']=json.dumps(r['events'],sort_keys=True)
        result.append(r)
    return result

replays=rows('replay')
for r in replays:
    b=prior[r['scene']]
    r.update(archived_strict=b['strict'],same_result=int(str(r['strict'])==b['strict']),same_actions=int(r['actions']==b['actions']))
if replays:write(out/'replays.csv',replays)
fresh=[];summary=[]
for series in ('prior','revised'):
    for r in rows(series):
        p=(raw/'traces'/f"audit-{series}-{r['index']:03d}.json")
        if not p.exists():continue
        s=load(p)
        assert r['scene']==s['scene']
        samples=s['samples']
        assert len(samples)==r['steps']
        f=[j for j in samples if j[1]=='fine_align']
        r.update(series=series,height_mm=s['height'],first_wall_tick=s.get('wall_tick',''),first_rim_tick=s.get('rim_tick',''),fine_steps=len(f),high_steps=sum(j[-1]>4 for j in f))
        fresh.append(r)
        summary.extend(dict(zip(('scene','series','step','mode','estimate_mm','hand_mm','goal_mm','error_mm'),[r['scene'],series]+j)) for j in samples)
if fresh:write(out/'holdout.csv',fresh);write(out/'height-traces.csv',summary)
print('replays',len(replays),'fresh',len(fresh))
for series in ('prior','revised'):
    group=[r for r in fresh if r['series']==series]
    print(series,[(k,sum(int(r[k]) for r in group)) for k in ('grasp','strict','high_steps')])
water=[load(p) for p in sorted(raw.glob('water-*.json'))]
if water:write(out/'water.csv',water)
