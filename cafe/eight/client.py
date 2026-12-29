"""Private Hugging Face proxy. Do not send credentials to the job or follow redirects."""
import sys, json,re,time
from pathlib import Path
from http.client import HTTPSConnection,HTTPException
import numpy as np
from huggingface_hub import get_token
class Client:
    def __init__(self,jobfile):
        self.file=jobfile
        self.c=None;self.token=get_token()
        if not self.token:raise RuntimeError('HF sign-in missing')
        self.ready=False
    def req(self,endpoint,data=None):
        if self.c is None:
            job=self.file.read_text().strip()
            if not re.fullmatch('[a-f0-9]{24}',job):raise RuntimeError('invalid job id')
            self.c=HTTPSConnection(job+'--8000.hf.jobs',timeout=6)
        self.c.request('GET' if data is None else 'POST',endpoint,body=data,
             headers={'Authorization':'Bearer '+self.token,'Cache-Control':'no-cache','Content-Type':'application/octet-stream'})
        res=self.c.getresponse();raw=res.read(8*1024*1024)
        if res.status==200:return raw
        if res.status in (404,408,425,429,500,502,503,504):raise OSError('temporary status '+str(res.status))
        raise RuntimeError('HTTP '+str(res.status))

import io,zlib,threading
from PIL import Image
from seven.bridge import validate
lane=sys.argv[1]
assert lane in ('N','X','P')
base=Path('../work/eight')/lane
offset=int(sys.argv[2]) if len(sys.argv)>2 else 0
root=base if not offset else base/('restart'+str(offset))
stop=threading.Event()
roles=('hand','supervise')
def atomic(path,data):
    f=path.with_name(path.name+'.tmp')
    f.write_bytes(data);f.replace(path)

def call(c,url,body=None):
    try:return c.req(url,body)
    except (OSError,HTTPException,RuntimeError):
        if c.c:c.c.close()
        c.c=None
        raise

def cameras():
    c=Client(root/"job");key='none'
    while not stop.is_set():
        try:
            body=call(c,"/camera/"+key)
            if not body:time.sleep(.04);continue
            data=zlib.decompress(body)
            with np.load(io.BytesIO(data),allow_pickle=False) as v:
                m=json.loads(v["meta"].item())
                if m["role"] not in roles or not re.fullmatch("[0-9a-f]{20}",m["key"]):raise ValueError
                key=m["key"]
                dest=root/m["role"]
                atomic(dest/(key+".npz"),data)
                img=Image.fromarray(np.concatenate([v["rgb"],v["wrist"]],axis=1))
                b=io.BytesIO();img.save(b,format='JPEG',quality=90)
                atomic(dest/(key+".jpg"),b.getvalue())
                m["local_received"]=time.time()
                atomic(dest/"live.json",json.dumps(m).encode())
        except Exception as e:
            print("CAMERA",type(e).__name__,str(e)[:80]);time.sleep(2)

def inputs():
    c=Client(root/"job");ready=set()
    while not stop.is_set():
        try:
            for role in roles:
                d=root/role
                if role not in ready and (d/"ready").is_file():
                    if call(c,"/ready",role.encode())==b"ok":
                        ready.add(role);print("READY",role)
                for f in sorted(d.glob("send-*.json")):
                    if f.is_symlink() or f.stat().st_size>12000:continue
                    try:
                        a=json.loads(f.read_bytes())
                        assert set(a)=={"command","trial","key"} and type(a['trial'])==int and re.fullmatch("[0-9a-f]{20}",a['key'])
                        validate(role,a["command"])
                    except Exception:
                        f.rename(d/("invalid-"+f.name));continue
                    status=call(c,"/decision",json.dumps(a).encode()).decode()
                    print("COMMAND",role,a["trial"],a['key'],status)
                    f.rename(d/(("accepted-" if status=="ok" else "late-")+f.name))
            time.sleep(.03)
        except Exception as e:
            print("INPUT",type(e).__name__,str(e)[:80]);time.sleep(1)

def run():
    c=Client(root/"job");online=False;last=None
    until=time.monotonic()+3650
    while time.monotonic()<until:
        try:
            state=json.loads(call(c,"/status"))
            if not online:
                online=True
                for f in (cameras,inputs):threading.Thread(target=f,daemon=True).start()
            if state['stage']!=last:
                last=state['stage'];print(time.strftime("%H:%M:%S"),last,state['count'])
            atomic(root/"status.json",json.dumps(state).encode())
            for n in range(1,state['count']+1):
                p=base/"runs"/f"{n+offset:02}.npz"
                if p.exists():continue
                data=call(c,f"/result/{n}")
                with np.load(io.BytesIO(data),allow_pickle=False) as z:
                    r=json.loads(z["report"].item())
                    assert len(z["actions"])==r["final"]["steps"] and int(z["edges"][-1])==len(z["jpeg"])
                    print("SAVED",r['code'],r['case'],r['law'],r['final']['steps'],"grasp/lift/clean",*[int(r['final'][k]) for k in ('grasped','lifted','clean')],"commands",r['decision_count'],"lag",r['lag_p95_ms'])
                atomic(p,data)
            if state['count']+offset>=54:(root/'hand'/'done').touch()
            if state['done'] and state['count']+offset==54:
                for role in roles:(root/role/"done").touch()
                stop.set();print("ALL SAVED",state["count"])
                call(c,'/finish',b'ok')
                return
            if state['done']:
                call(c,'/finish',b'ok');print('STOPPED EARLY',state['count']);return
            time.sleep(1.1)
        except Exception as e:
            print("RELAY",type(e).__name__,str(e)[:100]);time.sleep(3)
if __name__=="__main__":run()
