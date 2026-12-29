"""Read-only backfill if full trajectory downloads fall behind the live trials."""
import time,sys,io,json,os
import concurrent.futures as cf
import numpy as np
from .client import root,base,Client,call,offset

def get(n):
    dest=base/'runs'/f'{offset+n:02}.npz'
    if dest.is_file():return
    c=Client(root/'job')
    try:
        data=call(c,f'/result/{n}')
        with np.load(io.BytesIO(data),allow_pickle=False) as z:
            r=json.loads(z['report'].item())
            assert len(z['actions'])==r['final']['steps'] and int(z['edges'][-1])==len(z['jpeg'])
        sub=dest.with_suffix('.verified')
        sub.write_bytes(data)
        if dest.exists():assert dest.read_bytes()==data
        sub.replace(dest)
        print('BACKFILL',n,flush=True)
    finally:
        if c.c:c.c.close()
def monitor():
    c=Client(root/'job');tasks={}
    end=time.monotonic()+2400
    with cf.ThreadPoolExecutor(2) as pool:
        while time.monotonic()<end:
            try:
                if len(list((base/'runs').glob('*.npz')))>=100:break
                state=json.loads(call(c,'/status'))
                for n in list(tasks):
                    if tasks[n].done():
                        task=tasks.pop(n)
                        task.result()
                gaps=[n for n in range(1,state['count']+1) if not (base/'runs'/f'{offset+n:02}.npz').exists()]
                if len(gaps)>2 or state['done']:
                    print('QUEUE',state['count'],len(gaps),flush=True)
                    for n in gaps[::-1][:3]:
                        if len(tasks)>=2:break
                        if n not in tasks:tasks[n]=pool.submit(get,n)
                if state['done'] and not gaps:break
                time.sleep(6)
            except Exception as ex:
                print('CHECK',str(ex)[:125],flush=True);time.sleep(6)
if __name__=='__main__':monitor()
