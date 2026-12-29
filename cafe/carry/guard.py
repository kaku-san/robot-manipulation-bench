"""Phase 5 local controller. Observed dimensions, finger feedback and camera only."""
import numpy as np
from land.guard import Guard as Land, Fingers
from force.guard import limit

DEFAULT = ('shoulder','balanced','decel','settle')

class Guard(Land):
    def __init__(self,law='adaptive',design=DEFAULT):
        super().__init__(law)
        self.geometry,self.profile,self.recovery,self.release_style=design
        if self.recovery not in ('brake','decel','assist','selective'):
            raise ValueError(self.recovery)
        if self.release_style not in ('normal','sustain','settle','centered'):
            raise ValueError(self.release_style)
        self.design=tuple(design)
        self.samples=[]
        self.z_tail=[]
        self.retreat_xy=None
        self.age=0
        self.speed=np.zeros(2)
        self.settling=[]
        self.resets=0
        self.start_span=self.start_ref=None
        self.assist=0.

    def band(self):
        if self.geometry=='neck':return super().band()
        if self.geometry=='upper':return self.h*(.60 if self.h>110 else .77)
        if self.geometry=='middle':return self.h*(.44 if self.h>110 else .56)
        if self.geometry=='deep':return max(0.,self.h-32.) if self.h>110 else .64*self.h
        if self.geometry=='rim':return max(0.,self.h-12.) if self.h>110 else .84*self.h
        if self.geometry=='shoulder':return max(0.,self.h-26.) if self.h>110 else .60*self.h
        raise ValueError(self.geometry)

    def travel(self,delta):
        age=self.age+1
        self.age=age
        profile=('smooth' if self.h>110 else 'swift') if self.profile=='balanced' else self.profile
        if profile=='slow':
            ceiling=min(.21,.012*age)
            target=limit(delta/220.,ceiling)
            rate=.012
        else:
            rise,cruise,reach={'smooth':(24,.32,130.),'swift':(16,.38,135.)}[profile]
            def ease(z):
                x=min(1.,max(0.,z))
                return x*x*(3.-2.*x)
            ceiling=cruise*ease(age/rise)
            target=limit(delta/reach,min(ceiling,.04+cruise*ease(np.linalg.norm(delta)/95.)))
            rate=.027 if profile=='smooth' else .039
        self.cap=ceiling
        return self.speed+limit(target-self.speed,rate)

    def effort(self,mode,close):
        if self.release_style!='normal' and mode in ('release','withdraw'):
            return -5.
        f=super().effort(mode,close)
        boost=self.recovery=='assist' or (self.recovery=='selective' and self.h<=110)
        if boost and self.law=='adaptive' and close and self.state=='carry':
            if self.brake or (self.drop or 0.)>=2.:
                self.assist=min(1.8,self.assist+.18)
            else:
                self.assist=max(0.,self.assist-.022)
            if self.target is not None:
                f=min(8.,f+self.assist,self.target+.65)
        else:self.assist=0.
        return f

    def recover(self,t,a,p,width):
        # Reduce commanded speed to zero over at most five intervals.
        # A missing finger or stale view cancels motion immediately.
        both=None not in self.pads and width>9
        braking=self.speed-limit(self.speed,.08)
        if self.ready and both and self.route and self.goal is not None:
            a[:2]=braking
            self.anchor[:2]=p[:2]
        if (not both or min(self.normal)<.2 or np.linalg.norm(a[:2])>.005
                or self.resets>=2 or self.start_span is None):
            self.settling.clear()
            return
        offset=sum(self.pads)/2.-p[2]
        self.settling.append((offset,width))
        self.settling=self.settling[-6:]
        if (len(self.settling)==6 and abs(width-self.start_span)<3.5
                and abs(offset-self.start_ref)<9.
                and np.all(np.ptp(self.settling,axis=0)<[1.4,.6])):
            # Only a stable, bounded change of patch can be re-referenced.
            # The inherited brake still needs four fresh clear readings.
            self.reference,self.span=np.median(self.settling,axis=0)
            self.resets+=1
            self.event(t,'patch_settled',count=self.resets)
            self.settling.clear()

    def action(self,t,raw,p,R,width,active,force_open=False):
        before=self.state
        center=self.release_style=='centered'
        # Permit a small offset if descent has stalled very close to the
        # original pickup surface. No contact with the table is assumed.
        if self.release_style in ('centered','settle') and before=='set_down':
            self.z_tail=(self.z_tail+[p[2]])[-4:]
        else:self.z_tail=[]
        stalled=(len(self.z_tail)==4 and t-self.since>=10 and
            np.ptp(self.z_tail)<.9 and self.low+2.<p[2]<=self.low+7.
            and None not in self.pads and min(self.normal)>.2 and self.landing(p))
        if center and before=='release' and width<79.25:self.free_run=0
        low=self.low
        if stalled:self.low=p[2]-1.
        a,m=super().action(t,raw,p,R,width,active,force_open)
        if stalled:
            self.low=low
            self.event(t,'descent_stall',mm=round(float(p[2]-low),2))
        if center:
            if m=='lower':
                a[:2]=0.
            if m=='release':self.retreat_xy=p[:2].copy()
            if m=='withdraw' and self.retreat_xy is not None:
                a[:2]=limit((self.retreat_xy-p[:2])/27.,.1)
                a[2]=min(.23,a[2])
        if before=='probe' and self.verified:
            self.resets=0
            self.start_span,self.start_ref=self.span,self.reference
        if (self.profile!='original' and m=='transport' and self.goal is not None
                and self.route and None not in self.pads):
            a[:2]=self.travel(self.goal-p[:2])
        else:self.age=0
        if self.recovery!='brake' and m=='slip_brake':
            self.recover(t,a,p,width)
        else:self.settling.clear()
        self.speed=a[:2].copy() if m=='transport' or (m=='slip_brake' and self.ready
            and None not in self.pads and self.goal is not None) else np.zeros(2)
        self.samples.append([self.age,*a[:2],self.resets])
        return a,m
