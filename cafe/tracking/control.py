"""Local motion checks. Inputs are calibrated depth points, live hand pose,
the requested action and grip aperture. No object IDs, hidden poses or rewards.
Position units are mm in tabletop coordinates. Simulation only.
"""
import numpy as np
from scipy.spatial.transform import Rotation

TOP=np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,-1.]])

def join(pi,plan,start,live,age,previous,rotation=None):
    """Skip obsolete samples only if the previous plan moved the hand.
    Versal returns absolute poses anchored at capture. Match the current
    pose within the elapsed prefix. pi0.5 returns relative increments.
    """
    move=np.linalg.norm(live-start)
    if not previous or move<.003:return 0
    if pi:return int(min(age, len(plan)-4))
    stop=min(len(plan['xyz_camera'])-4,age)
    xyz=plan['xyz_camera'][:stop+1]
    cost=np.linalg.norm(xyz-live,axis=1)
    # Resolve nearly identical poses in favor of the more recent sample.
    if rotation is not None:
        cost+=.012*np.linalg.norm(plan['rotmat_camera'][:stop+1]-rotation,axis=(1,2))
    cost+=np.arange(stop,-1,-1)*.00035
    return int(np.argmin(cost))

def fit(xy):
    # Lower sidewall, with a trimmed second fit to ignore the inner lip.
    if len(xy)<20:return None
    for j in range(2):
        A=np.column_stack([2.*xy,np.ones(len(xy))])
        coef,_,rank,_=np.linalg.lstsq(A,(xy*xy).sum(1),rcond=None)
        center=coef[:2]
        rad=float(np.sqrt(max(0.,coef[2]+center@center)))
        if rank!=3 or not 15<rad<53:return None
        err=np.abs(np.linalg.norm(xy-center,axis=1)-rad)
        if j==0:
            xy=xy[err<=4.5]
            if len(xy)<14:return None
    if np.median(err)>3.5:return None
    return center,rad

class Tracker:
    """Detect a cylinder on the source surface. Optical tracking continues
    through short occlusions using movement of the visible tabletop edge.
    No goal position, transport sequence, task identity or lift command."""
    def __init__(self):
        self.xy=None;self.v=np.zeros(2);self.radius=0.;self.h=0.
        self.edge=None;self.seen=-100;self.t=None
        self.phase='search';self.near=False;self.squeeze=0;self.free=0
        self.clear=False;self.low=0.
    def observe(self,points,t):
        # Scene calibration: the source is the negative-y half of the workspace.
        x,y,z=points.reshape(-1,3).T
        side=(y<-52)&(y>-350)&(abs(x)<345)
        surface=x[side&(abs(z)<5)]
        edge=float(surface.max()) if len(surface)>150 else None
        if edge is not None and not 180<edge<345:edge=None
        wall=side&(z>10)&(z<55)
        if self.xy is not None:
            wall &= ((x-self.xy[0])**2+(y-self.xy[1])**2 < (self.radius+23)**2)
        result=fit(np.stack([x[wall],y[wall]],axis=1))
        if self.xy is None:
            if result is None:return
            center,rad=result
            h=z[side&(((x-center[0])**2+(y-center[1])**2)<(rad+8)**2)&(z>5)&(z<235)]
            if len(h)<40:return
            height=float(np.percentile(h,99.5))
            if not 50<height<220:return
            self.xy,self.radius,self.h=center,rad,height
            self.seen=t; self.phase='approach'
        else:
            dt=max(1,t-self.t)
            # Bounded change per observation, even if the edge is occluded.
            shift=self.v*dt
            if edge is not None and self.edge is not None and abs(edge-self.edge)<5+3*dt:
                shift=np.array([edge-self.edge,0.])
            pred=self.xy+shift
            if result is not None and abs(result[1]-self.radius)<6 and np.linalg.norm(result[0]-pred)<10:
                pred=.4*pred+.6*result[0]
                self.seen=t
            self.v=np.clip(.68*self.v+.32*(pred-self.xy)/dt,-3.,3.)
            self.xy=pred
        self.t=t;self.edge=edge
    def estimate(self,t):
        if self.xy is None or t-self.seen>16:return None
        return self.xy+self.v*(t-self.t)
    def describe(self,t):
        xy=self.estimate(t) if self.phase not in ('hold','released') else None
        return dict(phase=self.phase,xy_mm=xy.round(1).tolist() if xy is not None else None,
          height_mm=round(self.h,1),radius_mm=round(self.radius,1),velocity_mm_s=(self.v*20).round(1).tolist(),
          age_steps=t-self.seen if self.t is not None else None)
    def apply(self,t,raw,p,R,width,active,force_open=False):
        a=raw.copy();xy=self.estimate(t)
        if not active:return a,'idle'
        # Once closed, transport and release belong to the caller.
        if self.phase=='hold':
            if raw[6]<0 or width<6:
                self.phase='released';self.near=False
            else:
                a[3:6]=np.clip(Rotation.from_matrix(TOP@R.T).as_rotvec()/.5,-.45,.45)
                a[:3]=np.clip(a[:3],-.68,.68)
                if p[2]>self.low+25:self.clear=True
                if not self.clear:
                    a[:2]=0.
                    a[2]=max(a[2],0.)
                return a,'steady'
        if self.phase=='released':return a,'released'
        if self.phase=='closing':
            self.squeeze+=1
            if force_open:
                self.phase='approach';self.squeeze=0
                a[6]=-1.
                return a,'override_open'
            if self.squeeze>=8:
                self.phase='hold' if width>9 else 'approach'
                self.squeeze=0
                self.low=p[2];self.clear=False
                a[:6]=0.
                if self.phase=='approach':a[6]=-1.
                return a,'handoff'
            a[:6]=0.
            if xy is not None:a[:2]=np.clip((xy-p[:2])/50,-.13,.13)
            a[6]=1.
            return a,'settle'
        if xy is None:
            a[6]=-1.
            if self.near and a[2]<0:a[2]=0.
            return a,'unseen'
        err=xy+self.v*2-p[:2];gap=np.linalg.norm(err)
        a[6]=-1.
        if gap>120:
            self.near=False
            if raw[2]<0 and p[2]<self.h+42:a[2]=0.
            return a,'outside'
        self.near=True
        # Align above the target. Follow the planner in z unless it requests
        # closure near the object. Choose an observed neck/side band, never
        # use the simulator's true dimensions.
        orient=Rotation.from_matrix(TOP@R.T).as_rotvec()
        a[3:6]=np.clip(orient/.5,-.5,.5)
        a[:2]=np.clip(.95*err/50,-.8,.8)
        floor=self.h+32
        band=self.h*(.82 if self.h>110 else .57)
        if gap>14 or np.linalg.norm(orient)>.2 or width<68:
            a[2]=np.clip(max(raw[2],(floor-p[2])/50),-.45,.6)
            return a,'center'
        if raw[6]<0:
            a[2]=np.clip(max(raw[2],(band-p[2])/50),-.48,.7)
            return a,'follow'
        a[2]=np.clip((band-p[2])/50,-.6,.5)
        if abs(p[2]-band)<9 and gap<9 and width>=68:
            a[6]=1.
            self.phase='closing';self.squeeze=0
            return a,'close'
        return a,'align_z'

