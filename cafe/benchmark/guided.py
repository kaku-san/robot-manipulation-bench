"""Two independent virtual arms. Wait for a fresh visual decision before each segment."""
from contextlib import ExitStack
from pathlib import Path
import base64
import json
import sys
import zlib
import numpy as np
from PIL import Image,ImageDraw
from cafe import Cafe,Score,INSTRUCTIONS
from .geometry import _tcp,osc_action
from .supervise import CHECKS,control,validate
from .worker import session,CHECKPOINT
from .live_bridge import Bridge


class Scene:
    def __init__(self,i,k,env):
        self.i,self.kind,self.env=i,k,env
        self.obs=env.initial_obs if hasattr(env,"initial_obs") else env.init()
        self.score=Score(env)
        if self.score.tipped or self.score.lost:
            raise RuntimeError("Unstable starting scene")
        self.previous=self.view()
        self.zero=env.robots[0].ee_force.copy()
        self.last=-1.
        self.actions=[]
        self.guidance=[]
        self.first=None
        self.instruction=None
        self.done=False

    def view(self):
        return self.env.view(self.obs)

    def advance(self,step,end,choice,query):
        if len(self.actions)!=step or self.done:
            raise ValueError("Unexpected segment start")
        if choice["instruction"]!=self.instruction:
            self.instruction=choice["instruction"]
            self.first=None
        overrides=0
        for t in range(step,end):
            if t%4==0:
                view=self.view()
                if t==end-8:
                    self.previous=view
                if self.first is None:
                    self.first=view["head"].copy()
                targets=query(self.first,view,self.instruction,42+t//4)
            raw=osc_action(self.env,targets,t%4)
            cmd=control(raw,choice,self.last)
            self.last=float(cmd[6])
            overrides+=int(raw[6]!=self.last)
            self.obs=self.env.step(cmd)[0]
            self.actions.append(cmd)
            self.score.check(t+1,cmd)
            if self.score.stable>=10 or self.score.dropped:
                self.done=True
                break
        self.guidance.append(dict(step=step,**choice,grip_overrides=overrides,until=len(self.actions)))

    def emit(self):
        trace=base64.b64encode(zlib.compress(np.asarray(self.actions,dtype="<f8").tobytes())).decode()
        for n in range(0,len(trace),700):
            print("CAFE_TRACE",self.kind,n//700,trace[n:n+700],flush=True)
        print("CAFE_RESULT",json.dumps(self.score.result()),flush=True)
        for decision in self.guidance:
            print("GUIDED_INTERVAL",self.i,json.dumps(decision),flush=True)


def sheet(states,step,path):
    image=Image.new("RGB",(1024,320*len(states)),"#f9f8f2")
    draw=ImageDraw.Draw(image)
    for j,r in enumerate(states):
        now=r.view()
        y=320*j
        tcp,_=_tcp(r.env)
        difference=np.linalg.norm(r.env.robots[0].ee_force-r.zero)
        opening=now["proprio"][9]
        title=f"Row {r.i}   {r.kind.upper()}   |   {max(0,step-8)}  earlier view + wrist                             |    {step}  CURRENT view + wrist"
        draw.text((9,y+5),title,fill="#143932",font_size=16)
        for a,frame in enumerate((r.previous["head"],r.previous["wrist"],now["head"],now["wrist"])):
            image.paste(Image.fromarray(frame),(256*a,y+30))
        details=(f"Finger opening {opening:.0%}   |   Last command {'close' if r.last>0 else 'open'}"
                 f"   |   Hand height above worktop {(tcp[2]-.8)*100:.1f} cm"
                 f"   |   Wrist force change {difference:.2f} N")
        draw.text((9,y+291),details,fill="#143932",font_size=15)
    image.save(path)


def play(link,query):
    with ExitStack() as stack:
        states=[]
        for i,k in enumerate(INSTRUCTIONS):
            env=Cafe(k,render=True)
            stack.callback(env.close)
            states.append(Scene(i,k,env))
        for step,end in zip(CHECKS,(*CHECKS[1:],240)):
            active=[r for r in states if not r.done]
            if not active:
                break
            ids=[r.i for r in active]
            path=Path(f"camera-{step}.png")
            sheet(active,step,path)
            link.set_status(f"Waiting for camera review at {step}")
            choices=validate(link.review(path,step,ids),ids)
            print("GUIDED_DECISION",step,json.dumps(choices),flush=True)
            for r in active:
                link.set_status(f"Advancing {r.kind}, steps {step} to {end}")
                r.advance(step,end,choices[str(r.i)],query)
                print("GUIDED_PROGRESS",r.kind,len(r.actions),flush=True)
                if r.done or end==240:
                    r.emit()
        if not all(r.done or len(r.actions)==240 for r in states):
            raise RuntimeError("Partial trials")
        link.set_status("Completed")
        print("GUIDED_DONE",flush=True)


if __name__=="__main__":
    with Bridge() as link:
        link.set_status("Loading Versal-9B")
        with session(Path(sys.argv[1]),CHECKPOINT,right_only=True) as query:
            play(link,query)
