"""Planner interface. Conditions depend on current observations, never the score."""
import numpy as np
from force.guard import limit
from tracking.control import TOP
from scipy.spatial.transform import Rotation

def local(t,tr,p,R):
    # Standalone scripted feedback baseline. No waypoints from the evaluator.
    a=np.r_[np.zeros(6),-1.]
    xy=tr.estimate(t)
    if tr.state=='carry':
        a[1]=.3
    elif tr.state in ('closing','probe'):
        a[-1]=1.
    elif xy is not None and tr.state in ('approach','retry'):
        target=xy+2.*tr.v
        a[:2]=limit((target-p[:2])/65,.54)
        a[3:6]=np.clip(Rotation.from_matrix(TOP@R.T).as_rotvec()/.5,-.4,.4)
        a[2]=np.clip((tr.h+48-p[2])/50.,-.5,.5)
        if np.linalg.norm(target-p[:2])<36:a[6]=1.
    return a

def request(choice,tracked,tr):
    # An agent may pre-authorize opening at arrival. The live guard still
    # checks the two fingers, the destination and deliberate set-down.
    grip=choice['grip']
    if grip=='PICK_PLACE':
        if not tracked:raise ValueError('conditional plan requires local controller')
        return 'OPEN' if tr.state in ('carry','set_down','release','withdraw') else 'CLOSE'
    return grip

# Registered before trials. No camera, score, planner text, or pace sent to script.
SCRIPT=dict(instruction='Pick up the moving object, lift and hold upright for two seconds, then carry it upright to the stationary blue table and release gently.',grip='PICK_PLACE',pace=1.)
FALLBACK=80
