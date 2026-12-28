"""A moving support surface in MuJoCo. Never assign object, payload or hand positions."""
import math
import numpy as np
from xml.etree.ElementTree import SubElement
from four.scenes import Variant, CASES
from cafe import Cafe, Score, HEIGHT, OPEN


def drive(i, seconds):
    t=max(0., seconds)
    w=2*math.pi/(7.6,8.4,9.2)[i%3]
    A=(1 if i%2==0 else -1)*.055
    blend=math.exp(-4*t)
    return (A*math.sin(w*t)*(1-blend),
            A*(w*math.cos(w*t)*(1-blend)+4*math.sin(w*t)*blend))


class Moving(Variant):
    start_time=None
    def __init__(self,i,render):
        self.index=i
        self.case=CASES[i]
        Cafe.__init__(self,self.case.kind,render=render)
    def create_item(self,world,kind,mass,start):
        tbl=world.find("body[@name='table']")
        # Shorten the moving top so it clears the robot pedestal at both travel limits.
        for geo in tbl.findall("geom"):
            if geo.get("name") in ("table_visual","table_collision"):
                geo.set("size",".275 .165 .0225")
        SubElement(tbl,"joint",type="slide",axis="1 0 0",name="carriage")
        return super().create_item(world,kind,mass,start)
    def step(self,action):
        if self.start_time is None:
            return super().step(action)
        import mujoco
        # Use the two halves of MuJoCo's Euler step. A second call to
        # mj_forward from the OSC feedback layer would solve the same contacts again.
        m,d = self.sim.model._model,self.sim.data._data
        self.timestep+=1
        orig=self.sim.forward
        self.sim.forward=lambda:None
        try:
            for j in range(25):
                q,v=drive(self.index,d.time-self.start_time)
                d.qpos[self.joint_q]=q
                d.qvel[self.joint_v]=v
                mujoco.mj_step1(m,d)
                self._pre_action(action,j==0)
                mujoco.mj_step2(m,d)
                self._update_observables()
        finally:
            self.sim.forward=orig
        self.cur_time+=self.control_timestep
        reward,done,info=self._post_action(action)
        return self._get_observations(),reward,done,info


def spawn(i,render=True):
    env=Moving(i,render)
    import os
    m=env.sim.model
    s,c,it,ls,tol=map(float,os.environ.get("SPEED_CFG","0 0 12 50 1e-8").split())
    assert m.opt.integrator==0 and m.opt.timestep==.002
    m.opt.solver=int(s)
    m.opt.cone=int(c)
    m.opt.iterations=int(it)
    m.opt.tolerance=tol
    m.opt.ls_iterations=int(ls)
    env.horizon=10000
    env.initial_obs=env.init()
    env.joint_q=env.sim.model.get_joint_qpos_addr("carriage")
    env.joint_v=env.sim.model.get_joint_qvel_addr("carriage")
    env.start_time=env.sim.data.time
    c=Score(env)
    assert not (c.lost or c.tipped or abs(env.xyz()[2]-HEIGHT)>.007)
    return env


def probe(i,n):
    import time
    from cafetest.direct import rgbd
    env=spawn(i)
    s=Score(env)
    pos=[];times=[]
    for k in range(n):
        a=time.monotonic()
        obs=env.step(OPEN)[0]
        s.check(k+1,OPEN)
        b=time.monotonic()
        if k%4==0:
            env.view(obs)
            rgbd(env)
        times.append(((b-a)*1000,(time.monotonic()-b)*1000))
        pos.append([*env.xyz(),env.sim.data.qpos[env.joint_q]])
    print(i,'n',n,'step and render p50 p95 max ms',np.percentile(times,[50,95,100],axis=0).round(2).tolist(),
          'effective Hz',round(1000/np.sum(times,axis=1).mean(),2),
          'travel mm',np.round(np.ptp(pos,0)*1000,1),'beads lost',len(s.lost),'tilt',round(s.tilt,2),flush=True)
    env.close()


if __name__=="__main__":
    import sys
    for i in (0,4):
        probe(i,int(sys.argv[1]))
