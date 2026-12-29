"""Freeze all inputs and their hashes before the first GPU worker starts."""
import ast,hashlib,json,os,subprocess,re,sys,zipfile
from pathlib import Path
from .schedule import lane,GROUPS
from seven.launch import FILES
from .data import digest,OUT,D
PACKAGE=FILES+['seven/resume.py']+['eight/'+s for s in '__init__.py schedule.py worker.sh server.py policy.py pi.py head.py versal.py data.py scenes.py results/demonstrations.csv'.split()]
MINUTES={'P':25,'N':29,'X':33}
def register():
    prev=json.loads(Path('seven/results/plan.json').read_text())
    assert all(digest(Path(f))==prev['files'][f] for f in FILES)
    assert not any((D/k/'job').exists() for k in GROUPS)
    cases={k:list(lane(k)) for k in GROUPS}
    entries=[tuple(a)for b in cases.values() for a in b]
    assert len(entries)==len(set(entries))==162
    for i in range(18):
        assert entries.count(('L',i,False))==1
        for k in GROUPS:
            for g in '23':
                assert entries.count((k+g,i,True))==1
                assert entries.count((k+g,i,False))==int(i>=12)
    with zipfile.ZipFile(D/'code.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in PACKAGE:
            p=Path(f);assert p.is_file() and not p.is_symlink()
            if f.endswith('.py'):ast.parse(p.read_text())
            if f.endswith('.sh'):subprocess.run(['bash','-n',f],check=True)
            z.write(p)
    doc=dict(files={f:digest(Path(f)) for f in PACKAGE},frozen=FILES,code=digest(D/'code.zip'),data=digest(D/'train.zip'),
        columns=['setup','scene_index','finetuned'],cases=cases,law='fixed',reference='Phase 7, 2 and 3 fixed, indices 0 to 11',
        fresh=list(range(12,18)),endpoint='clean at 20 s, confirmed clearance and no later finger contact',seconds=[12,20],minutes=MINUTES)
    (OUT/'plan.json').write_text(json.dumps(doc,indent=1)+'\n')
    print('Locked',len(PACKAGE),'files',len(entries),'fresh trials',doc['code'])
def run():
    from huggingface_hub import HfApi
    k=sys.argv[1]
    if k=='prepare':return register()
    plan=json.loads((OUT/'plan.json').read_text())
    assert all(digest(Path(f))==h for f,h in plan['files'].items())
    assert digest(D/'code.zip')==plan['code'] and digest(D/'train.zip')==plan['data']
    bucket=os.environ['EIGHT_BUCKET']
    if k=='stage':
        HfApi().batch_bucket_files(bucket,add=[(D/'code.zip','code.zip')])
        return
    assert sys.argv[2]=='--submit' and (len(sys.argv)==3 or sys.argv[3]=='0') and k in GROUPS
    dest=D/k/'job'
    assert not dest.exists() and not any((D/k/'runs').glob('*.npz'))
    hf=str(Path(sys.executable).with_name('hf'))
    rates=subprocess.check_output([hf,'jobs','hardware','--format','agent'],text=True)
    assert [l.split('\t')[-1] for l in rates.splitlines() if l.startswith('rtx-pro-6000\t')]==['$2.75']
    assert sum(MINUTES.values())*2.75/60<3.99 and MINUTES==plan['minutes']
    boot="""import os,sys,tempfile,zipfile,io,hashlib
from pathlib import Path
os.environ['ADAPT_LANE']=sys.argv[1]
os.environ['ADAPT_START']='0'
os.chdir(tempfile.mkdtemp())
for f,h in zip(['code.zip','train.zip'],sys.argv[2:]):
    data=Path('/records',f).read_bytes()
    assert hashlib.sha256(data).hexdigest()==h
    if f=='code.zip':zipfile.ZipFile(io.BytesIO(data)).extractall()
    else:Path('/tmp/train.zip').write_bytes(data)
os.execl('/bin/bash','bash','eight/worker.sh')"""
    with (dest.parent/'submission').open('x') as f:f.write(plan['code'])
    r=subprocess.run([hf,'jobs','run','--volume',f'hf://buckets/{bucket}:/records:rw','--detach','--flavor','rtx-pro-6000','--timeout',str(MINUTES[k])+'m','--expose','8000','--name','phase8-cafe-'+k.lower(),'python:3.12-slim-bookworm','python','-c',boot,k,plan['code'],plan['data']],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    ids=set(re.findall(r'(?:id=|/jobs/[^/ ]+/)([0-9a-f]{24})\b',r.stdout))
    if len(ids)!=1:sys.exit(r.stdout[-580:])
    with dest.open('x') as f:f.write(ids.pop()+'\n')
    print('Registered',k,flush=True)
if __name__=='__main__':run()
