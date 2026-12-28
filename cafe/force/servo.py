"""Phase 3 simulated feedback. No target ID, item state, reward or friction edits."""
import numpy as np

class GripServo:
    """Map an effort request to symmetric targets on the stock finger servos."""
    def __init__(self,env,pads):
        import mujoco
        self.m=env.sim.model._model
        self.d=env.sim.data._data
        self.pads=pads
        self.measure=mujoco.mj_contactForce
        idx=[i for i in range(self.m.nu) if 'gripper_finger_joint' in self.m.actuator(i).name]
        self.left,self.right=idx
        assert np.allclose(self.m.actuator_gainprm[idx,0],1000)
        assert np.allclose(self.m.actuator_forcerange[idx],[[-20,20],[-20,20]])
        assert np.allclose(self.m.actuator_ctrlrange[idx],[[0,.04],[-.04,0]])
        self.target=None
        self.f=np.zeros(6)
        before=env._pre_action
        def actuate(cmd,policy_step=False):
            before(cmd,policy_step)
            if self.target is None:return
            # Joint axes oppose one another. Preserve the centering spring.
            a,b=self.left,self.right
            opening=(self.d.actuator_length[a]-self.d.actuator_length[b])/2
            goal=max(0.,min(.04,opening-self.target*.001))
            self.d.ctrl[a]=goal
            self.d.ctrl[b]=-goal
        env._pre_action=actuate

    def sense(self):
        forces=[0.,0.]
        for j,c in enumerate(self.d.contact):
            i,k=self.pads.lookup.get(c.geom1),self.pads.lookup.get(c.geom2)
            if (i is None)==(k is None):continue
            self.measure(self.m,self.d,j,self.f)
            forces[k if i is None else i]+=max(0.,float(self.f[0]))
        return forces

    def motors(self):
        return [float(-self.d.actuator_force[self.left]),float(self.d.actuator_force[self.right])]
