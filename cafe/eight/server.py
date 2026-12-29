"""Use the untouched Phase 7 simulation, intervention rules and scorer."""
from concurrent.futures import ThreadPoolExecutor
import time,json,io,zlib,os
from pathlib import Path
import numpy as np
from seven import race
from seven.bridge import Mail
from seven.resume import archive
from .policy import Policy
from .schedule import GROUPS,lane,role
from .scenes import CASES,spawn
from .head import windows

ROOT=Path('/records')
def load(k):
    name=GROUPS[k]
    until=time.monotonic()+450
    while not Path(name+'.verified').is_file():
        if Path(name+'.failed').is_file() or time.monotonic()>until:raise RuntimeError('Failed verification '+name)
        time.sleep(1)
    print('TRAINING',name,flush=True)
    m=Policy(name)
    m.warm()
    x,_=next((x,a)for x,a in windows() if x['split']=='train')
    inputs=m.inputs(x,x['first'],x)
    def sample(toggle):
        m.send(dict(enable=toggle))
        act=m.predict(inputs,x['text'],42)[0]
        return act if m.pi else np.hstack([act[t].reshape(50,-1) for t in ['xyz_camera','rotmat_camera','gripper']])
    a=sample(False); b=sample(True); c=sample(False)
    diff=float(abs(b-a).max()); drift=float(abs(c-a).max())
    rec=json.loads((m.path/'training.json').read_text())
    proof=dict(sha256=rec['delta_sha256'],max_change=diff,base_drift=drift,example=x['episode'])
    print('CHECK',name,proof,flush=True)
    (ROOT/(k+'-check.json')).write_text(json.dumps(proof,allow_nan=False))
    assert diff>max(.00001,drift) and np.isfinite(diff)
    m.backend.update(proof)
    return m

def run():
    k=os.environ['ADAPT_LANE']
    series=list(lane(k)); assert len(series)==54
    race.CASES=CASES;race.spawn=spawn;race.post=archive
    tasks=[]
    with ThreadPoolExecutor(max_workers=1) as writer, ThreadPoolExecutor(max_workers=1) as loader:
        def persist(seq,blob,obs):
            (ROOT/f'{k}-{seq:02}.npz').write_bytes(blob)
            for key,data in obs.items():(ROOT/f'{k}-{key}.npz').write_bytes(zlib.decompress(data))
        class BackedMail(Mail):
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
        mail=BackedMail();mail.serve()
        model=loader.submit(load,k);policy=None
        try:
            for j,(code,i,tuned) in enumerate(series):
                if model.done():model.result()
                if code!='L':
                    if policy is None:
                        mail.stage='training & checking '+GROUPS[k]
                        policy=model.result()
                    policy.send(dict(enable=tuned))
                    policy.backend.update(tuned=tuned)
                need=role(code)
                if need:
                    mail.stage='camera link '+need
                    deadline=time.monotonic()+42
                    while need not in mail.ready or time.monotonic()-mail.heartbeat>14:
                        if time.monotonic()>deadline:raise TimeoutError('relay offline')
                        time.sleep(.15)
                mail.stage=f'{code}/{i}/'+('tuned' if tuned else 'reference')
                print('TRIAL',j+1,mail.stage,flush=True)
                race.test(code,i,mail,policy if code!='L' else None,law='fixed')
        finally:
            mail.done=True;mail.stage='complete' if len(mail.results)==len(series) else 'incomplete'
            print(mail.stage,len(mail.results),flush=True)
            if policy:policy.close()
            for task in tasks:task.result()
            if mail.results:mail.finish.wait(15)
if __name__=='__main__':run()
