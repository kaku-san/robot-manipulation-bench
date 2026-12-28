"""Check the published moving results without CUDA, a simulator or a network."""
from pathlib import Path
from zipfile import ZipFile
import csv,io,json
import numpy as np
from .report import LABELS,NAMES,ITEMS,ORDER,SCORES,DEST,validate

def read(name):
    return json.loads((DEST/(name+'.json')).read_text())

def rows(name):
    with (DEST/(name+'.csv')).open() as f:return list(csv.DictReader(f))

def check():
    audit=read('audit')
    assert audit['trace_columns']==LABELS
    results=read('scores')
    decisions=read('decisions')
    queries=read('inference')
    summary=rows('summary')
    trials=rows('scores')
    ids={r['code']+'-'+r['scene']:r for r in trials}
    assert len(ids)==len(trials)==audit['attempts']
    assert set(ids)==set(results)==set(decisions)==set(queries)
    assert len(summary)==len(ORDER)
    assert {r["code"] for r in summary}==set(ORDER)
    assert {r["order"] for r in results.values()}==set(range(1,len(results)+1))
    seen={};ticks=0;arrival=0
    with np.load(DEST/'commands.npz',allow_pickle=False) as z,ZipFile(DEST/'observations.zip') as archive:
        for code in ORDER:
            s=next(s for s in summary if s['code']==code)
            assert s['controller']==NAMES[code]
            rs=[results[code+'-'+case] for case in ITEMS]
            assert len(rs)==int(s['attempts'])==6
            for tag,label in [('primary','12s'),('final','20s')]:
                for key in SCORES:
                    assert sum(int(r[tag][key]) for r in rs)==int(s[label+'_'+key])
            for r in rs:
                key=code+'-'+r['case']
                d=decisions[key];q=queries[key]
                a=z[key+'_actions'];t=z[key+'_trace']
                validate(r,d,q,a,t);ticks+=len(t)
                assert r['initial']==seen.setdefault(r['case'],r['initial'])
                if code in 'AKCEGIL':assert not d
                for tag,label in [('primary','12s'),('final','20s')]:
                    for field in SCORES:
                        assert int(ids[key][label+'_'+field])==int(r[tag][field])
                for x in d:
                    arrival+=1
                    filename=key+'-'+str(x['seen'])+'.npz'
                    with np.load(io.BytesIO(archive.read(filename)),allow_pickle=False) as packet:
                        meta=json.loads(packet['meta'].item())
                        assert (meta['key'],meta['step'],meta['trial'])==(x['key'],x['seen'],r['order'])
                        assert packet['rgb'].shape==packet['wrist'].shape==packet['xyz'].shape==(256,256,3)
                        assert meta["role"]==("hand" if code=="B" else "supervise")
                if q and d:
                    for req in q:
                        sent=[m for m in d if m['used']<=req['step']]
                        if sent:assert req['instruction']==sent[-1]['command']['instruction']
        assert len(archive.namelist())==arrival
    assert ticks==audit['ticks'] and seen==audit["initial_rgb_sha256"]
    assert arrival==audit['agent_decisions']==audit['accepted_frames']
    print("PASS",len(results),"attempts,",ticks,"commands,",arrival,"applied agent decisions and matching frames")
if __name__=="__main__":check()
