"""Trace brief or delayed close requests without attributing causal wins."""
import numpy as np,sys,zipfile,io,json,contextlib
from .audit import LIVE,OUT,read,write
from .metrics import get,total
def main(partial):
    dest=LIVE if partial else OUT
    trial=read(dest/'trials.csv'); rows=[]
    with contextlib.ExitStack() as stack:
        archives={} if partial else {k:stack.enter_context(zipfile.ZipFile(OUT/(k+'.zip'))) for k in 'PNX'}
        for r in trial:
            if r['tracked']!='1':continue
            key=r['run'];k=key[0]
            f=f'runs/{int(key[1:]):02}.npz'
            src=LIVE/k/f if partial else io.BytesIO(archives[k].read(f))
            with np.load(src,allow_pickle=False) as z:
                modes=z['mode'];q=z['requested']; actions=z['actions']
                record=json.loads(z['report'].item())
            pre=np.flatnonzero(q[:,6]>0);close=np.flatnonzero(modes=='close')
            j=int(close[0]) if len(close) else None
            indirect=int(j is not None and q[j,6]<0 and actions[j,6]>0)
            if indirect:assert int(r['retained']) or any(x['event']=='close_armed'for x in record['events'])
            rows.append(dict(**{c:r[c]for c in ('run','setup','model','scene','kind','grip','split','lift','hold','clean20','strict')},
                             first_requested_s=float(pre[0])/20 if len(pre) else None,
                             first_aligned_close_s=j/20 if j is not None else None,
                             request_retained=int(int(r['retained'])>0),closed_using_memory=indirect,
                             arm_events=r['armed'],cancelled=sum(e['event']=='close_cancelled'for e in record['events']),
                             expired=sum(e['event']=='close_expired'for e in record['events'])))
    write(dest/'closing.csv',rows)
    for code in 'P2 N2 X2'.split():
        a=get(rows,setup=code)
        print(code,len(a),*[total(a,k) for k in ('request_retained','closed_using_memory','lift','strict')])
if __name__=='__main__':main('--partial'in sys.argv)
