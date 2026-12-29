"""Sensor-only predictive interception and payload-aware carry for simulation."""
import numpy as np
from carry.guard import Guard as Prior,Fingers
from force.guard import limit

class Guard(Prior):
    def __init__(self,law='fixed',design=('mixed','neckfit','glide','hybrid')):
        super().__init__(law)
        self.opts=tuple(design)
        self.read_force=0.
        self.loads=[]
        self.mass=None
        self.neck=None
        self.pred_history=[]
        self.diag=[]
        self.correct=np.zeros(2)
        self.grip_z=None
    def observe(self,points,t):
        super().observe(points,t)
        if self.xy is None or self.phase=='search':return
        if self.state=='approach' and t==0:
            x,y,z=points.reshape(-1,3).T
            r=np.hypot(x-self.xy[0],y-self.xy[1])
            profile=[]
            for top in range(4,75,4):
                band=r[(z>self.h-top-4)&(z<=self.h-top)&(r<=self.radius+6)]
                if len(band)>=4:
                    profile.append([top,float(np.percentile(band,85))])
            self.profile_scan=profile
            if self.h>110:
                self.neck=next((top for top,rad in profile if top>=18 and rad>.86*self.radius),None)
        if self.state in ('approach','retry','closing') and self.t==t:
            self.pred_history.append((t,self.xy.copy()))
            self.pred_history=self.pred_history[-5:]
    def sense(self,t,force):
        self.read_force=float(np.linalg.norm(force))
        if self.state=='carry' and not self.ready and self.held>=9 and None not in self.pads and not self.brake:
            self.loads.append(self.read_force)
            if len(self.loads)>=7 and self.mass is None:
                self.mass=float(np.median(self.loads)*1000/9.81)
                self.event(t,'weigh',g=round(self.mass,2))
    def restart(self,t,p,reason):
        if hasattr(self,"want_close"):del self.want_close
        self.loads.clear();self.mass=None;self.pred_history.clear()
        return super().restart(t,p,reason)
    def estimate(self,t):
        xy=super().estimate(t)
        if xy is None or (self.h>110 and self.opts[0] in ('mixed','coast','window')) or self.opts[0]=='base' or len(self.pred_history)<3:return xy
        a,b=self.pred_history[0],self.pred_history[-1]
        if b[0]<=a[0]:return xy
        # Predict through the arm's approach lag. Parent already adds a 2 or 2.6 tick lead.
        vel=np.clip((b[1]-a[1])/(b[0]-a[0]),-2.8,2.8)
        closing=self.state=='closing'
        horizon=(3.6 if closing else 3.0) if self.opts[0]=='lead' else (1.5 if closing else 2.5)
        self.correct=limit(vel*horizon-self.v*(2.6 if closing else 2.),5.)
        return xy+self.correct
    def band(self):
        if self.h<=110 or self.opts[1]=='base':return super().band()
        if self.opts[1]=='neckfit':return self.h-np.clip((self.neck or 40)*.72,26.,27.)
        if self.opts[1]=='barrel':return self.h-(self.neck or 40)-19
        if self.opts[1]=='contour':
            return self.h-float(np.clip((self.neck or 43)-12.,25.5,29.))
        depth={'shape':np.clip((self.neck or 43)*.53,18,28),'cap':13.,'high':18.,'mid':22.,'low':29.}[self.opts[1]]
        return self.h-depth
    def apply(self,t,raw,p,R,width,active,force_open=False):
        if self.h>110 and self.opts[2] in ('turn','turnback','slant'):
            from scipy.spatial.transform import Rotation
            deg={'turn':90,'turnback':-90,'slant':45}[self.opts[2]]
            R=R@Rotation.from_euler('z',deg,degrees=True).as_matrix()
        a,m=super().apply(t,raw,p,R,width,active,force_open)
        if self.opts[2]=='match' and self.h>110 and m=='test_lift':
            a[:2]=limit(self.v/13.,.17)*max(0.,1.-(t-self.since)/6)
        if self.opts[2] in ('glide','gentle') and self.h>110:
            if m=='test_lift':a[2]=min(a[2],.16)
            if m=='confirm' and self.opts[2]=='gentle' and None in self.pads:
                self.target=4.2
            if m=='transport' and self.mass is not None and self.law=='adaptive':
                self.target=min(7.6,max(self.target or 3.,self.mass*.016))
        self.diag.append([self.read_force,self.mass,self.neck,*self.correct])
        return a,m

    def align(self,t,raw,p,R,width,active):
        a,m=super().align(t,raw,p,R,width,active)
        # Wait briefly for slower table motion while keeping the wrist centered.
        if self.opts[0] in ('coast','window') and self.h>110 and m=='close':
            if not hasattr(self,'want_close'):self.want_close=t
            if np.linalg.norm(self.v)>1. if self.opts[0]=='window' else np.linalg.norm(self.v)>1.55:
                if t-self.want_close<36:
                    a[6]=-1.;self.phase='approach'
                    return a,'follow'
        return a,m

    def travel(self,delta):
        if self.opts[3]=='base' or self.mass is None or (self.opts[3]=='hybrid' and self.h<=110 and self.mass<285.):return super().travel(delta)
        self.age+=1
        # Use only measured wrist load, grip displacement, and estimated height.
        z=np.clip((self.mass-210.)/160,0.,1.)
        top=.42-.097*z
        rise=15+7*z
        if self.opts[3]=='slow':
            top*=.66
            rise+=6
        if self.opts[3]=='quick':
            top=min(.48,top*1.18)
            rise*=.77
        frac=min(1.,self.age/rise)
        self.cap=float(top*frac*frac*(3-2*frac))
        risk=min(.3,max(0.,abs(self.change or 0.)-.65)*.20)
        target=limit(delta/112.,self.cap*(1.-risk))
        return self.speed+limit(target-self.speed,.043-.012*z)

    def describe(self,t):
        d=super().describe(t)
        d['wrist_estimate_g']=None if self.mass is None else round(self.mass)
        d['neck_length_mm']=self.neck
        return d
