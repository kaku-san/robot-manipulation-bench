"""Supervision protocol. No material properties or grading signals enter the review."""
import re

CHECKS=(0,32,68,108,152,196,224)
GRIPS=("OPEN","CLOSE","FOLLOW","LATCH")
PACES=("NORMAL","GENTLE")


def validate(choices,ids):
    if not isinstance(choices,dict) or set(choices)!={str(i) for i in ids}:
        raise ValueError("Expected one choice per active row")
    for v in choices.values():
        if (not isinstance(v,dict) or set(v)!={"instruction","grip","pace"} or
            v["grip"] not in GRIPS or v["pace"] not in PACES or
            not isinstance(v["instruction"],str) or
            not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ,.'-]{2,179}",v["instruction"])):
            raise ValueError("Invalid subtask, pace or gripper option")
    return choices


def control(raw,choice,previous):
    import numpy as np
    cmd=np.array(raw,dtype=float,copy=True)
    if cmd.shape!=(7,) or not np.isfinite(cmd).all() or np.max(abs(cmd))>1:
        raise ValueError("Malformed command")
    grip=choice['grip']
    if grip=='OPEN':
        cmd[6]=-1.
    elif grip=='CLOSE' or (grip=='LATCH' and previous>0):
        cmd[6]=1.
    if choice['pace']=='GENTLE':
        cmd[:6]*=.55
    return cmd
