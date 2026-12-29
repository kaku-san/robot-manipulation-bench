"""Phase 7. Uses estimated geometry, wrist force, and fingertip measurements only."""
import numpy as np
from adapt.guard import Guard as Previous, Fingers

class Guard(Previous):
    def __init__(self,law='fixed',stage=4,shape='bounded'):
        super().__init__(law,('base','base','sense','base'))
        self.stage7=stage
        self.shape7=shape
        self.close_until=-1
        self.trends=[]
        self.risk_until=-1
        self.warn=False
        self.veto=False
        self.extra=[]
    def sense(self,t,force):
        if not self.stage7:return super().sense(t,force)
        self.read_force=float(np.linalg.norm(force))
        if (self.state=='carry' and not self.ready and self.held>=2 and
                None not in self.pads and not self.brake and self.mass is None):
            self.loads.append(self.read_force)
            if len(self.loads)==5:
                self.mass=float(np.median(self.loads)*1000/9.81)
                self.event(t,'weigh',g=round(self.mass,2))
        elif self.mass is None:self.loads.clear()
    def restart(self,t,p,reason):
        self.close_until=self.risk_until=-1
        self.trends.clear()
        return super().restart(t,p,reason)
    def band(self):
        if self.stage7<2 or self.h<=110:return super().band()
        n=self.neck or 40
        depth={'bounded':min(26.,max(24.,.65*n)),'profile':float(np.clip(.55*n,21.,28.)),
               'neck':21.,'shoulder':26.,'body':n+16.,'lower':29.}[self.shape7]
        return max(0.,self.h-depth)
    def align(self,t,raw,p,R,width,active):
        if self.stage7>=3 and self.state=='approach':
            xy=self.estimate(t)
            gap=np.inf if xy is None else np.linalg.norm(xy+2*self.v-p[:2])
            if self.close_until>=0 and (t>self.close_until or gap>55 or t-self.seen>3 or self.veto or not active):
                self.event(t,'close_expired' if t>self.close_until else 'close_cancelled')
                self.close_until=-1
            if active and self.live_request and raw[6]>0 and gap<=36 and t-self.seen<=3 and not self.veto:
                if self.close_until<0:self.event(t,'close_armed')
                self.close_until=t+16
            if self.close_until>=t and raw[6]<0:
                raw=raw.copy();raw[6]=1.
                if self.close_until==t+15:self.event(t,'close_retained')
        return super().align(t,raw,p,R,width,active)
    def apply(self,t,raw,p,R,width,active,force_open=False):
        self.veto=force_open or (self.new_plan and raw[6]<0)
        if self.stage7>=4 and self.state=='carry' and None not in self.pads:
            # Four 50 ms samples. Project patch movement, opening and pressure 100 ms ahead.
            self.trends=(self.trends+[(self.reference+p[2]-sum(self.pads)/2,width-self.span,min(self.normal))])[-4:]
            if len(self.trends)==4:
                x=np.array(self.trends)
                speed=(x[-2:].mean(0)-x[:2].mean(0))/2
                d,w,f=x[-1]+2*speed
                at_risk=(d>2.35 and speed[0]>.12) or (abs(w)>1.65 and abs(speed[1])>.12) or (f<1.3 and speed[2]<-.22)
                if self.shape7=='bounded':
                    danger=[d>2.35 and speed[0]>.12,abs(w)>1.65 and abs(speed[1])>.12,f<1.3 and speed[2]<-.22]
                    at_risk=sum(danger)>=2
                if at_risk and not self.brake:
                    if t>self.risk_until:self.event(t,'slip_forecast',patch=round(float(d),2),opening=round(float(w),2),pressure=round(float(f),2))
                    self.risk_until=t+5
        else:self.trends.clear()
        self.warn=bool(t<=self.risk_until)
        a,m=super().apply(t,raw,p,R,width,active,force_open)
        if self.state!='approach':self.close_until=-1
        if self.warn and m=='transport':
            a[:2]*=.70
            self.speed=a[:2].copy()
        self.extra.append([self.close_until,self.risk_until,int(self.warn)])
        return a,m
    def effort(self,mode,close):
        val=super().effort(mode,close)
        if self.stage7 and self.law=='adaptive' and self.state=='carry' and close and val is not None:
            if self.mass is not None:
                # Minimum effort scales with measured payload, starting during the stationary hold.
                val=max(val,min(7.4,self.mass*.018))
            if self.warn:val+=.60
            prev=val if self.target is None else self.target
            val=min(8.,prev+.65,val)
        return val
