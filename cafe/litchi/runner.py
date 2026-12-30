"""Use the same frozen policies and scorer, replacing the post-reset dynamics."""
import gc, json, os, time, sys
from pathlib import Path
import numpy as np
from nine import run
from moving.environment import Moving, drive
from litchisim.engine.backend import host_mjcf as engine
import warp as wp
import mujoco
old = Moving.step
ticks = 0

def gpu_step(self, action):
    global ticks
    if self.start_time is None:
        return old(self, action)  # preserve the robosuite settling sequence
    m,d = self.sim.model._model,self.sim.data._data
    # Warp does not support the original PGS solver. Change only after reset.
    m.opt.solver = mujoco.mjtSolver.mjSOL_NEWTON
    self.timestep += 1
    orig = self.sim.forward
    self.sim.forward = lambda: None
    try:
        for j in range(25):
            q,v = drive(self.index,d.time-self.start_time)
            d.qpos[self.joint_q],d.qvel[self.joint_v]=q,v
            engine.kinematics(m,d)
            self._pre_action(action,j==0)
            engine.advance(m,d)
            ticks += 1
            if ticks%2500==0:print('STEP',ticks,flush=True)
            self._update_observables()
    finally:
        self.sim.forward = orig
    self.cur_time += self.control_timestep
    reward, done, info = self._post_action(action)
    return self._get_observations(),reward,done,info

def attempt(i,arm):
    global ticks
    ticks=0
    start=time.perf_counter()
    print('START',i,arm,flush=True)
    result=run.trial(i,arm)
    assert ticks==25*result['steps']
    result.update(physics_ticks=ticks,elapsed=round(time.perf_counter()-start,3),renderer=os.environ['MUJOCO_GL'])
    print('RESULT',json.dumps(result,allow_nan=False),flush=True)
    if sys.argv[1]=='batch':
        (Path('/records')/f'trial-{i:03d}-{arm}.json').write_text(json.dumps(result,allow_nan=False)+'\n')
    gc.collect()
    return result

if __name__=='__main__':
    wp.config.quiet=True
    wp.init()
    print(wp.get_device('cuda:0').name,mujoco.__version__,wp.__version__)
    Moving.step=gpu_step
    if sys.argv[1]=='probe':
        for i in (18,19):
            attempt(i,'local')
    elif sys.argv[1]=='batch':
        from .plan import blocks
        path=Path('/records')
        assert sys.argv[2]=='scored'
        for b in map(int,sys.argv[3:]):
            results=[]
            for i,arm in blocks()[b]:
                r=attempt(i,arm)
                results.append(r)
                if len(results)>2:
                    assert (r['initial'],r['image'])==(results[-3]['initial'],results[-3]['image'])
            assert sum(a['kind']=='bottle' for a in results)==5
            (path/f'scored-{b:02d}.json').write_text(json.dumps(results,allow_nan=False)+'\n')
            print('CHECKPOINT',b,flush=True)
