"""Phase 4 destination servo and bounded release memory.

Camera XYZ, tool pose, finger feedback and the command stream are the only
inputs. The simulator's target poses and item IDs are never used here.
"""
import numpy as np
from force.guard import Guard as Previous, Fingers, limit

GRACE=8  # 8 extra 50 ms control intervals

class Guard(Previous):
    def __init__(self,law='adaptive'):
        super().__init__()
        if law not in ('fixed','adaptive'):raise ValueError(law)
        self.law=law
        self.last_surface=-100
        self.frame_tick=0
        self.goal=None
        self.route=False
        self.expire=-1
        self.new_plan=False
        self.live_request=True
        self.pending=False
        self.coast=False
        self.phase4=[]
        self.was_inside=False

    def surface(self,rgb,points):
        # Estimate the blue tabletop independently on every depth refresh.
        old=self.dest
        self.dest=None
        super().surface(rgb,points)
        q=self.dest
        if q is None:
            self.dest=old
            return
        if old is not None:
            # Ignore a severely occluded edge rather than steer into it.
            if np.any(np.ptp(q,axis=0)<.72*np.ptp(old,axis=0)):
                self.dest=old
                return
            self.dest=old+.25*np.clip(q-old,-12.,12.)
        self.last_surface=self.frame_tick

    def select_goal(self,p):
        if self.dest is None or self.frame_tick-self.last_surface>8:return None
        margin=max(30.,self.radius+18.)
        lower,upper=self.dest[0]+margin,self.dest[1]-margin
        if np.any(upper-lower<44):return None
        center=(lower+upper)/2
        # Preserve the requested waypoint if safe. For an untargeted
        # VLA request, keep the wrist on its current lane to limit swing.
        if self.aim is not None:
            candidate=self.aim
        else:
            candidate=np.array([self.anchor[0] if self.verified else p[0],lower[1]+28.])
        half=np.minimum((upper-lower)/2-20.,np.array([140.,70.]))
        return np.clip(candidate,center-half,center+half)

    def landing(self,p):
        if self.goal is None or self.dest is None:return False
        edge=max(30.,self.radius+18.)
        return bool(self.frame_tick-self.last_surface<=8 and
             np.all(p[:2]>=self.dest[0]+edge) and np.all(p[:2]<=self.dest[1]-edge)
             and np.linalg.norm(p[:2]-self.goal)<=18.)

    def effort(self,mode,close):
        # During the 400 ms opening window avoid replaying accumulated
        # squeeze from the incremental position servo. Negative = outward.
        if mode=='release' and self.frame_tick-self.since<GRACE:
            return -5.
        if close and self.state=='carry' and self.law=='fixed':
            return 4.5 if self.h>110 else 3.3
        return super().effort(mode,close)

    def describe(self,t):
        z=super().describe(t)
        z.update(destination_mm=None if self.dest is None else self.dest.mean(axis=0).round(1).tolist(),
            landing_xy_mm=None if self.goal is None else self.goal.round(1).tolist(),
            routing=self.route,inside=self.was_inside,extra_open_ticks=max(0,self.expire-t+1))
        return z

    def action(self,t,raw,p,R,width,active,force_open=False):
        self.frame_tick=t
        self.goal=self.select_goal(p)
        cmd=raw.copy()
        carry=self.state=='carry'
        prior=self.route
        old_expire=self.expire
        ok=carry and self.goal is not None and None not in self.pads
        if not carry:self.route=False
        if not ok or self.new_plan or self.brake or (self.live_request and raw[6]>0):
            self.expire=-1
        self.new_plan=False
        if ok and self.ready and not self.brake and (self.live_request or force_open):
            if raw[6]<0:self.expire=t+GRACE
        self.pending=bool(ok and t<=self.expire and not self.brake)
        self.coast=bool(self.pending and raw[6]>=0)
        if self.coast:cmd[6]=-1.
        if carry and not self.pending and not self.live_request and not force_open:
            cmd[6]=1.
        # A VLA or planner supplies the initial travel or place request.
        # Once in motion the camera servo keeps steering between model updates.
        if ok and (self.route or np.linalg.norm(raw[:2])>.02 or raw[6]<0):
            self.route=True
            delta=self.goal-p[:2]
            cmd[:2]=limit(delta/155.,.32)
            cmd[2]=np.clip((self.low+39.-p[2])/50.,-.12,.12)
        elif carry:
            cmd[:3]=0.
        if not ok and carry:cmd[6]=1.
        a,mode=super().action(t,cmd,p,R,width,active,force_open)
        if self.state=='carry' and self.brake:
            self.expire=-1
        if self.state not in ('carry','set_down'):
            self.route=False;self.expire=-1
        if self.route and not prior:self.event(t,'route_engaged')
        if self.coast and t==old_expire-GRACE+1:self.event(t,'window_used')
        inside=self.landing(p)
        if inside and not self.was_inside and self.verified:self.event(t,'zone_entered')
        if mode=='lower':
            a[:2]=limit((self.goal-p[:2])/65.,.05)
            self.velocity[:]=0.
        if mode=='release' and width>=77 and sum(v is not None for v in self.pads)==1:
            # Shift up to half a millimeter toward the finger still touching.
            sign=1. if self.pads[0] is not None else -1.
            a[:2]=-R[:2,0]*sign*.01
        if mode=='transport' and (self.goal is None or not ok):
            self.velocity[:]=0.;a[:2]=0.
        self.was_inside=inside
        # Pre-action readings, post-decision flags. Never send law to planner.
        self.phase4.append([*(self.goal if self.goal is not None else (None,None)),
            *(self.dest.mean(axis=0) if self.dest is not None else (None,None)),self.frame_tick-self.last_surface,
            int(self.route),int(inside),int(self.live_request),int(self.pending),int(self.coast),
            int(cmd[6]<0),max(0,self.expire-t)])
        return a,mode
