"""Bundle raw records or verify a downloaded release without GPU inference.
From root run python -m tracking.evidence [--pack --source ../work/track].
"""
from pathlib import Path
from hashlib import sha256
import argparse, zipfile, tempfile, re, io, json
import numpy as np
from moving.bridge import validate,dumps
from .report import OUT, DEFAULT, analyze, load_npz

PRIVATE=re.compile(rb'[/]Users/|[/]private/var/|hf_[a-zA-Z0-9]{20,}|sk-[a-zA-Z0-9]{20,}|gh[pousr]_[a-zA-Z0-9]{20,}|[A-Za-z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
def observations(f):
    r,d,*_=load_npz(f)
    for j,h in enumerate(d):
        role='hand' if r['code']=='A' else 'supervise'
        validate(role,h['command'])
        assert re.fullmatch('[a-f0-9]{20}',h['key'])
        name=f"{r['code']}-{r['case']}-{j+1:02}.npz"
        yield name,role,h

def check_obs(b,order,role,h):
    with np.load(io.BytesIO(b),allow_pickle=False) as a:
        assert set(a.files)=={'meta','rgb','wrist','xyz'}
        meta=a['meta'].item()
        assert not PRIVATE.search(meta)
        m=json.loads(meta)
        assert m['trial']==order and m['role']==role and m['key']==h['key'] and m['step']==h['seen']
        assert all(a[k].shape==(256,256,3) for k in ('rgb','xyz','wrist'))
        assert a['rgb'].dtype==a['wrist'].dtype==np.uint8 and a['xyz'].dtype==np.int16
        for key in ('step','role','key','trial'):del m[key]
        ref=sha256(dumps([order,h['seen'],m])+a['rgb'].tobytes()+a['wrist'].tobytes()).hexdigest()[:20]
        assert ref==h['key']
def pack(folder,source,partial=False):
    paths=sorted((source/'runs').glob('*.npz'))
    if not partial:assert len(paths)==78
    with zipfile.ZipFile(folder/'runs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as zipruns, \
         zipfile.ZipFile(folder/'observations.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as zipcams:
        for f in paths:
            for name,role,h in observations(f):
                b=(source/role/(h['key']+'.npz')).read_bytes()
                check_obs(b,int(f.stem),role,h)
                zipcams.writestr(name,b)
            with np.load(f,allow_pickle=False) as data:
                for key in ('report','decisions','queries'):assert not PRIVATE.search(data[key].item())
                for key in data.files:
                    if key not in ['report','decisions','queries','mode']:assert data[key].dtype.kind in 'fiu'
            zipruns.write(f,'runs/'+f.name)
def verify(folder,partial=False):
    assert __debug__, 'Run without -O'
    with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(folder/'runs.zip') as zipruns, \
        zipfile.ZipFile(folder/'observations.zip') as zipcams:
        names=[]
        root=Path(d)
        for n in zipruns.namelist():
            assert re.fullmatch('runs/[0-9]{2}\\.npz',n)
            f=root/Path(n).name
            with f.open('xb') as dest:dest.write(zipruns.read(n))
            for name,role,h in observations(f):
                names.append(name)
                check_obs(zipcams.read(name),int(f.stem),role,h)
        assert sorted(names)==sorted(zipcams.namelist())
        print('Matched',len(names),'commands to the observations used.')
        analyze(sorted(root.glob('*.npz')),root/'output',final=not partial)
        for file in (root/'output').iterdir():
            assert file.read_bytes()==(folder/file.name).read_bytes(),file.name
        print('Reports reproduced from recorded data.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=DEFAULT)
    p.add_argument('--folder',type=Path,default=OUT)
    p.add_argument('--pack',action='store_true')
    p.add_argument('--partial',action='store_true')
    a=p.parse_args()
    if a.pack:pack(a.folder,a.source,a.partial)
    verify(a.folder,a.partial)
