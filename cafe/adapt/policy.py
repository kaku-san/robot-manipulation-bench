import json, os, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
import numpy as np

class Policy:
    def __init__(self,name):
        self.name=name
        self.tmp=tempfile.TemporaryDirectory(dir='/dev/shm' if Path('/dev/shm').is_dir() else None)
        self.path=Path(self.tmp.name)
        self.pi=name=="pi05"
        program=([".vendor/pi05-venv/bin/python","-Bu","-m","standard.pi05",self.tmp.name] if self.pi
             else [".vendor/port-venv/bin/python","-Bu","-m","adapt.infer" if not os.getenv("ADAPT_EAGER") else "moving.infer",self.tmp.name,name])
        self.proc=subprocess.Popen(program,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1,
             env=dict(os.environ,OMP_NUM_THREADS="4",TOKENIZERS_PARALLELISM="false"))
        self.queue=ThreadPoolExecutor(max_workers=1)
        self.wait("ready")
    def wait(self,expected):
        while True:
            line=self.proc.stdout.readline()
            if not line:raise RuntimeError("policy exited "+str(self.proc.poll()))
            if line.strip()==expected:return
            print("POLICY",self.name,line.rstrip()[:180])
    def send(self,q):
        self.proc.stdin.write(json.dumps(q)+"\n")
        self.proc.stdin.flush()
        self.wait("ok")
    def inputs(self,view,first,obs):
        if self.pi:
            return dict(head=view["head"][::-1],wrist=view["wrist"][::-1],
                 **{n:obs[n].copy() for n in ("robot0_eef_pos","robot0_eef_quat","robot0_gripper_qpos")})
        return dict(first=first,**{k:view[k].copy() for k in ("head","wrist","intrinsic","proprio","wrist_intrinsic","wrist_extrinsic")})
    def predict(self,inputs,text,seed):
        start=monotonic()
        np.savez(self.path/"views.npz",**inputs)
        self.send(dict(prompt=text,seed=seed))
        if self.pi:act=np.load(self.path/"actions.npy",allow_pickle=False)
        else:
            with np.load(self.path/"actions.npz",allow_pickle=False) as r:act=dict(r)
        return act,monotonic()-start
    def warm(self):
        dummy=dict(head=np.zeros((256,256,3),np.uint8),wrist=np.zeros((256,256,3),np.uint8),
           intrinsic=np.array([[200,0,128],[0,200,128],[0,0,1]],np.float32),wrist_intrinsic=np.array([[200,0,128],[0,200,128],[0,0,1]],np.float32),
           wrist_extrinsic=np.eye(4,dtype=np.float32),proprio=np.array([0,0,.6,1,0,0,0,1,0,1]+[0]*10,np.float32))
        obs=dict(robot0_eef_pos=np.array([0,0,.9]),robot0_eef_quat=np.array([0,0,0,1]),robot0_gripper_qpos=np.array([.04,-.04]))
        data=self.inputs(dummy,dummy['head'],obs)
        for _ in range(3):
            _,dt=self.predict(data,"Pick up the capped bottle and place it upright on the blue table on the right.",42)
            print("WARM",self.name,round(dt,3))
        report=self.path/'backend.json'
        self.backend=json.loads(report.read_text()) if report.exists() else {'selected':'JAX' if self.pi else 'baseline'}
    def close(self):
        self.queue.shutdown(wait=True)
        self.proc.terminate()
        try:self.proc.wait(timeout=8)
        except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        self.tmp.cleanup()
