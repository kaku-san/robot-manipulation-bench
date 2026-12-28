"""Phase 3. Surface-specific alignment, effort control and measured release.
This code has no object handle, trial ID, exact item pose, score or reward.
All length measurements in the control loop are in millimeters.
"""
import numpy as np
from scipy.spatial.transform import Rotation
from tracking.control import TOP,Tracker

class Fingers:
    """Read only the two simulated fingers, including the collision surface.
    One height per finger is an idealized tactile strip. No partner identity.
    """
    def __init__(self,sim):
        self.lookup={}
        for g in range(sim.model.ngeom):
            name=sim.model.geom_id2name(g) or ''
            for i in range(2):
                if 'finger'+str(i+1)+'_' in name and name.endswith('collision'):
                    self.lookup[g]=i
        assert set(self.lookup.values())=={0,1}

    def sample(self,data):
        patches=[[],[]]
        for c in data.contact[:data.ncon]:
            a,b=self.lookup.get(c.geom1),self.lookup.get(c.geom2)
            if (a is None)==(b is None):continue
            patches[b if a is None else a].append(float(c.pos[2])*1000.)
        return tuple(float(np.median(q)) if q else None for q in patches)

def limit(a,speed):
    size=np.linalg.norm(a)
    return a if size<=speed else a*(speed/size)

HOLD=40       # 20 Hz, two continuous seconds following a verified lift
BAND=5.       # measured hand distance from fixed anchor in mm
RAMP=15       # requested lateral ticks per stage
CAPS=(.096,.24,.48)  # fractions of the normalized controller range
class Guard(Tracker):
    def __init__(self):
        super().__init__()
        self.normal=[0.,0.]
        self.target=None
        self.aim=None
        self.free_run=0;self.blocked=False
        self.motion=[]
        self.held=self.run_ticks=0
        self.brake=self.ready=False
        self.cap=self.drop=self.change=None
        self.state='approach'
        self.pads=(None,None)
        self.readings=[]
        self.events=[]
        self.history=[]
        self.closings=0
        self.tries=0
        self.verified=False
        self.streak=0
        self.missing=0
        self.dest=None
        self.velocity=np.zeros(2)
        self.safe_height=0.
        self.open_run=0

    def event(self,t,name,**data):
        self.events.append(dict(step=t+1,event=name,attempt=self.closings,**data))

    def surface(self,rgb,points):
        if self.dest is not None:return
        r,g,b=rgb.astype(float).transpose(2,0,1)
        tbl=points[(b>r*1.45)&(b>g*1.1)&(b>55)&(abs(points[...,2])<6)]
        if len(tbl)<1000:return
        left,right=np.percentile(tbl[:,:2],[3,97],axis=0)
        if min(right-left)>140:self.dest=np.stack((left+24,right-24))

    def over_table(self,p):
        return self.dest is not None and bool(np.all(p[:2]>self.dest[0]) and np.all(p[:2]<self.dest[1]))

    def band(self):
        # Keep the pads below a cap on a tall profile and clear the palm
        # above a wide open vessel. All geometry is measured by the tracker.
        return max(0.,self.h-21.) if self.h>110 else .70*self.h

    def landing(self,p):
        if self.dest is None:return False
        margin=max(30.,self.radius+18.)
        return bool(np.all(p[:2]>=self.dest[0]+margin) and np.all(p[:2]<=self.dest[1]-margin)
            and (self.aim is None or np.linalg.norm(p[:2]-self.aim)<=25))

    def effort(self,mode,close):
        if not close or self.state not in ('closing','probe','carry','set_down'):return None
        if self.state=='closing' and all(v is None for v in self.pads):return 7. if self.h>110 else 4.5
        if self.state=='set_down':return 3.
        base=3.3 if self.h<=110 else 4.5
        drift=max(0.,(self.drop or 0.)-.3)
        # Increase the preload when the contact moves down or the hand
        # opens under load. Reduce it for excessive measured pad pressure.
        risk=min(2.,drift*.23+max(0.,self.change or 0.)*.26)
        goal=base+risk
        prev=base if self.target is None or self.state=='closing' else self.target
        correction=.17*(goal-min(self.normal))
        return float(np.clip(goal+correction,max(2.5,prev-.65),min(8.,prev+.65)))

    def describe(self,t):
        info=super().describe(t)
        if self.state not in ('approach','retry','relocate'):info['xy_mm']=None
        info.update(phase=self.state,verified=self.verified,attempts=self.closings,retries=self.tries,
            finger_signals=[x is not None for x in self.pads])
        if self.state=='carry':
            info.update(hold_seconds=self.held/20, stationary_passed=self.ready,
                braking=self.brake, previous_limit=self.cap)
        info.update(pad_normal_N=[round(v,2) for v in self.normal],aim_z_mm=round(self.band(),1))
        return info

    def observe(self,points,t):
        if self.state in ('approach','closing','retry','relocate'):
            if self.state=='relocate':
                # The open fingers are still above the previous position.
                # Exclude points above the measured object before refitting.
                points=points[points[...,2]<=self.old_h+12.]
            super().observe(points,t)

    def restart(self,t,p,reason):
        self.event(t,reason)
        self.verified=False
        self.velocity[:]=0
        self.streak=self.missing=self.open_run=0
        self.safe_height=max(p[2]+15,self.h+46,120.)
        self.safe_height=min(self.safe_height,280.)
        self.safe_height=max(self.safe_height,self.h+28.)
        self.safe_height=float(self.safe_height)
        self.old_h=self.h
        self.old_radius=self.radius
        self.old_xy=p[:2].copy()
        self.since=t
        self.state='retreat' if self.tries<2 else 'stop'
        if self.state=='stop':self.event(t,'retry_limit')

    def align(self,t,raw,p,R,width,active):
        a=raw.copy()
        if not active:return a,'idle'
        xy=self.estimate(t)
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
        band=self.band()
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


    def action(self,t,raw,p,R,width,active,force_open=False):
        both=all(a is not None for a in self.pads)
        any_touch=any(a is not None for a in self.pads)
        center=sum(self.pads)/2 if both else None
        e=Rotation.from_matrix(TOP@R.T).as_rotvec()
        def motion(mode,xy=(0.,0.),dz=0.,close=True):
            return np.r_[limit(np.asarray(xy),.48),np.clip(dz,-.45,.45),
                    np.clip(e/.5,-.45,.45),1. if close else -1.],mode
        if self.state=='stop':return motion('safe_stop',close=False)
        if self.state=='withdraw':
            return motion('withdraw',dz=(self.low+85-p[2])/50,close=False)
        if self.state=='retreat':
            if t-self.since<6 and width<68:return motion('unpinch',close=False)
            if width>68 and p[2]>self.safe_height-12 and t-self.since>=8:
                Tracker.__init__(self)
                self.state='relocate';self.since=t
                self.tries+=1;self.event(t,'rescan')
            return motion('back_off',dz=(self.safe_height-p[2])/50,close=False)
        if self.state=='relocate':
            q=self.estimate(t)
            ok=(q is not None and t-self.seen<=2 and abs(self.h-self.old_h)<max(16,self.old_h*.20)
                and abs(self.radius-self.old_radius)<10 and np.linalg.norm(q-self.old_xy)<240)
            if ok:
                self.state='retry';self.event(t,'target_found')
            elif t-self.since>35:
                self.state='stop';self.event(t,'no_target')
            elif self.xy is not None and not ok:Tracker.__init__(self)
            return motion('rescan',close=False)
        if self.state in ('approach','retry'):
            command=raw.copy()
            if self.state=='retry':
                xy=self.estimate(t)
                if xy is None:
                    self.state='relocate';self.since=t
                    return motion('search_again',close=False)
                if np.linalg.norm(xy-p[:2])>105:
                    return motion('recenter',xy=(xy-p[:2])/50,dz=(self.h+45-p[2])/50,close=False)
                command[:6]=0.;command[6]=1.  # A retry supplies its own close request.
            a,mode=self.align(t,command,p,R,width,active)
            if mode=='close':
                # Refine the inherited 9 mm gate. A moving surface can push
                # the item sideways while the fingers travel through air.
                if np.linalg.norm(self.estimate(t)+self.v*2-p[:2])>4 or abs(p[2]-self.band())>4:
                    self.phase='approach'
                    a[6]=-1.
                    return a,'fine_align'
                self.closings+=1
                self.event(t,"aligned",band=round(self.band(),2),height=round(self.h,2),radius=round(self.radius,2))
                if self.tries:self.event(t,'retry_started')
                self.state='closing';self.since=t;self.streak=0;self.low=p[2]
                self.event(t,'close_requested',retry=bool(self.tries))
            return a,mode
        if self.state=='closing':
            self.streak=self.streak+1 if both and width>9 else 0
            if self.streak>=3:
                self.state='probe';self.since=t;self.low=p[2]
                self.origin=center;self.aperture=width
                self.missing=0;self.streak=0
                self.event(t,'two_pads',opening=round(width,2))
            elif t-self.since>=16 or (t-self.since>=6 and width<6):
                self.restart(t,p,'no_pinch')
                return motion('miss',close=False)
            else:
                xy=self.estimate(t)
                v=limit((xy+self.v*2.6-p[:2])/50,.13) if xy is not None else (0.,0.)
                return motion('confirm',xy=v,dz=np.clip((self.low-p[2])/50,-.05,.05))
        if self.state=='probe':
            self.missing=0 if both else self.missing+1
            rise=p[2]-self.low
            patch=center-self.origin if both else 0.
            ok=(both and rise>=32 and patch>=24 and abs(patch-rise)<12 and
                 abs(width-self.aperture)<=8 and np.linalg.norm(e)<.17)
            self.streak=self.streak+1 if ok else 0
            if self.streak>=4:
                self.verified=True;self.state='carry';self.missing=0;self.open_run=0
                self.event(t,'verified',rise=round(rise,2),touch_rise=round(patch,2))
                self.anchor=p.copy()
                self.reference=center-p[2]
                self.span=width
                self.velocity[:]=0.
                self.held=self.run_ticks=self.bad=self.clear=0
                self.brake=self.ready=False
                self.stage=-1
                self.begin=t
            elif self.missing>=3 or t-self.since>28 or width<7:
                self.restart(t,p,'probe_failed')
                return motion('failed_probe',close=False)
            else:
                return motion('test_lift',dz=np.clip((self.low+39-p[2])/50,-.11,.33))
        if self.state=='carry':
            # No object coordinates, tilt or evaluator contacts are read.
            self.cap=0.
            self.missing=0 if both else self.missing+1
            if self.missing>=3 or width<7:
                self.restart(t,p,'lost_grip')
                return motion('lost_grip',close=False)
            self.change=float(width-self.span)
            self.drop=float(self.reference-(center-p[2])) if both else None
            suspect=not both or self.drop>=3. or abs(self.change)>=2.
            self.bad=self.bad+1 if suspect else 0
            self.clear=0 if suspect else self.clear+1
            if not self.brake and (not both or self.bad>=2):
                self.brake=True
                self.event(t,'slip_warning',cause=('contact' if not both else
                    'patch' if self.drop>=3. else 'width'),during='move' if self.ready else 'hold')
                self.velocity[:]=0.
                self.stage=-1
                self.run_ticks=self.open_run=0
                if self.ready:self.anchor=p.copy()
            if self.brake and self.clear>=4:
                self.brake=False
                self.event(t,'signal_clear')
            if not self.ready:
                # Count elapsed intervals, not readings. At the first proof
                # sample t==begin the stationary timer is still at zero.
                if not both or np.linalg.norm(p-self.anchor)>BAND:
                    self.held=0
                    self.begin=t+1
                elif t>self.begin:
                    self.held=min(HOLD,self.held+1)
                if self.held>=HOLD and not self.brake and not suspect:
                    self.ready=True
                    self.event(t,'hold_passed')
            if not self.ready or self.brake:
                self.open_run=0
                # Small corrective actions toward a fixed set point only.
                return motion('slip_brake' if self.brake else 'still',
                    xy=limit((self.anchor[:2]-p[:2])/50,.09),
                    dz=np.clip((self.anchor[2]-p[2])/50,-.15,.15))
            zone=self.landing(p)
            if raw[6]<0 and not zone and self.over_table(p) and not self.blocked:
                self.event(t,'open_blocked')
                self.blocked=True
            self.open_run=self.open_run+1 if raw[6]<0 and zone else 0
            if self.open_run>=2 and both:
                self.state='set_down';self.since=t;self.event(t,'place_requested')
            else:
                # Count only ticks with an actual policy request to move.
                # Do not generate the route or advance the ramp while idle.
                stage=min(self.run_ticks//RAMP,2)
                self.cap=CAPS[stage]
                if np.linalg.norm(raw[:2])>.02:
                    self.run_ticks+=1
                    if stage!=self.stage:
                        self.stage=stage
                        self.event(t,'speed_stage',stage=stage+1,cap=self.cap)
                v=limit(raw[:2],self.cap)
                self.velocity+=limit(v-self.velocity,.025)
                dz=np.clip(raw[2],-.18,.18)
                dz=np.clip(dz,(self.low+34-p[2])/50,(self.low+63-p[2])/50)
                return motion('transport',self.velocity,dz)
        if self.state=='set_down':
            if not self.landing(p):
                self.state='carry';self.open_run=0
                return motion('level')
            if p[2]<=self.low+2 and t-self.since>=5 and both:
                self.free_run=0
                self.state='release';self.since=t;self.event(t,'release')
                return motion('release',close=False)
            if not any_touch or width<7 or t-self.since>=32:
                self.restart(t,p,'lost_lowering')
                return motion('lost_lowering',close=False)
            return motion('lower',dz=np.clip((self.low+1-p[2])/50,-.16,.12))
        if self.state=='release':
            self.free_run=self.free_run+1 if not any_touch and width>=min(76.,self.span+4) else 0
            if self.free_run>=3:
                self.state='withdraw';self.verified=False
                self.event(t,'clearance_verified',width=round(width,2))
            elif t-self.since==20:self.event(t,'withdraw_blocked')
            return motion('release',close=False)
        raise ValueError(self.state)

    def apply(self,t,raw,p,R,width,active,force_open=False):
        self.cap=self.drop=self.change=None
        a,mode=self.action(t,raw,p,R,width,active,force_open)
        self.target=self.effort(mode,a[-1]>0)
        self.motion.append([self.held if self.verified else 0,int(self.brake and self.verified),
            self.cap,None if self.drop is None else round(self.drop,4),
            None if self.change is None else round(self.change,4),self.run_ticks if self.verified else 0])
        self.readings.append([None if a is None else round(a,3) for a in self.pads])
        self.history.append([int(self.pads[0] is not None),int(self.pads[1] is not None),
                   int(self.verified),self.tries,self.closings,int(self.over_table(p))])
        return a,mode
