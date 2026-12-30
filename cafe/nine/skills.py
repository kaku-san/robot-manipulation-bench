"""Small local movement policies. Inputs are pre-action hand and tracker signals only."""
from pathlib import Path
import json
import numpy as np
from seven.guard import Guard
from force.guard import limit

CURVE_X = np.arange(.05,1.,.10)

class Learned(Guard):
    def __init__(self, weights):
        super().__init__('fixed')
        self.weights=weights
        self.hand=[]
        self.changes=0
        self.close_wait=0
        self.span_xy=0.

    def params(self):
        # Match Phase 8's geometry split. Never read the fixture name or mass.
        return self.weights['bottle' if self.h>110 else 'coffee']

    def apply(self,t,raw,p,R,width,active,force_open=False):
        self.hand=(self.hand+[p[:2].copy()])[-3:]
        if self.state!='carry' or not self.ready:
            self.span_xy=0.
        return super().apply(t,raw,p,R,width,active,force_open)

    def align(self,t,raw,p,R,width,active):
        phase,squeeze=self.phase,getattr(self,'squeeze',0)
        a,m=super().align(t,raw,p,R,width,active)
        if m=='close' and self.close_wait<3 and len(self.hand)==3:
            # Demonstrations give two-tick travel near closure. Compare in
            # the moving frame, waiting up to 150 ms for a relative settle.
            movement=self.hand[-1]-self.hand[0]-2*self.v
            if np.linalg.norm(movement)>self.params()['close_mm']:
                self.changes+=1
                self.close_wait+=1
                self.phase,self.squeeze=phase,squeeze
                a[6]=-1.
                return a,'wait_close'
        if m=='close':
            self.close_wait=0
        return a,m

    def travel(self,delta):
        # Interpolate learned normalized speed at the current fraction of the carry.
        # Retain the original start ramp, acceleration caps and soft stop.
        reference=super().travel(delta)
        dist=float(np.linalg.norm(delta))
        self.span_xy=max(self.span_xy,dist,1.)
        progress=1.-dist/self.span_xy
        scale=float(np.interp(progress,CURVE_X,self.params()['curve']))
        top=.32 if self.h>110 else .38
        rate=.027 if self.h>110 else .039
        target=limit(delta/110.,min(self.cap,top*max(.25,scale)))
        desired=self.speed+limit(target-self.speed,rate)
        self.changes+=int(np.linalg.norm(desired-reference)>1.e-7)
        return desired

    def landing(self,p):
        if not super().landing(p):
            return False
        # Only qualify a request to lower. Original release and contact
        # verification still apply. Do not restart a descent for lateral drift.
        if self.state=='carry' and len(self.hand)==3:
            if np.linalg.norm(self.hand[-1]-self.hand[0])>self.params()['release_mm']:
                self.changes+=1
                return False
        return True

def trained(arm):
    path=Path(__file__).resolve().parent/'results/weights.json'
    return Learned(json.loads(path.read_text())[arm])
