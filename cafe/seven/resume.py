"""Resume without changing the policy, trial order, control loop or scorer.
Keep a second private copy of completed trials outside the GPU container.
"""
import os,json,zlib,io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import server, race
from .bridge import Mail
from moving.bridge import packet

def archive(q,t,meta,cameras):
    key,data=packet(q,t,meta,*cameras)
    q.archive[key]=data
    q.frames[key]=t
    q.latest=(t,key,data)

def run():
    k=os.environ['ADAPT_LANE']; offset=int(os.environ['ADAPT_START'])
    root=Path('/records')
    if not root.is_dir():raise OSError('Missing backup mount')
    name=f'{k}-{offset}'
    (root/(name+'-started.txt')).write_text('synthetic benchmark only')
    previous=json.loads(Path('seven/activation.json').read_text())
    tasks=[]
    with ThreadPoolExecutor(max_workers=1) as writer:
        def persist(seq,blob,obs):
            for key,data in obs.items():
                (root/(name+'-'+key+'.npz')).write_bytes(zlib.decompress(data))
            (root/(name+'-'+str(seq)+'.npz')).write_bytes(blob)
            print('COPY',seq,len(obs),flush=True)
        class BackedMail(Mail):
            paired={(i,law):tick for i,law,tick in previous}
            def start(self,role):
                q=super().start(role);q.archive={};self.current=q
                return q
            def save(self,r,blob):
                super().save(r,blob)
                with np.load(io.BytesIO(blob),allow_pickle=False) as z:
                    decisions=json.loads(z['decisions'].item())
                obs={d['key']:self.current.archive[d['key']] for d in decisions}
                tasks.append(writer.submit(persist,self.current.seq,blob,obs))
                for task in tasks:
                    if task.done():task.result()
        server.Mail=BackedMail
        race.post=archive
        server.run()
    for task in tasks:task.result()
if __name__=='__main__':run()
