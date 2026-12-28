"""One trial at a time. Only the monotonic clock can delay a physics tick."""
import io, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from types import SimpleNamespace
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
from cafe import Score,HEIGHT,OPEN
from cafetest.direct import xyz_hand,rgbd
from benchmark.geometry import osc_action,_tcp
from benchmark.supervise import control
from four.scenes import CASES,GOALS
from four.baseline import fixed
from .environment import spawn
from .bridge import packet,dumps

PRIMARY=240
HORIZON=400
FPS=20
SUPERVISED="DFHJM"

def targets(r,waypoints):
    limits=np.asarray(r.env.robots[0].controller.output_max)
    for duration,x,y,z,yaw,pitch,roll,grip in waypoints:
        start,R0=xyz_hand(r)
        R1=Rotation.from_euler('ZYX',[yaw,pitch,roll],degrees=True).as_matrix()@np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,-1.]])
        turn=Rotation.from_matrix(R1@R0.T).as_rotvec()
        for tick in range(1,duration+1):
            cur,R=xyz_hand(r)
            frac=tick/duration
            pos=start+frac*(np.array([x,y,z])-start)
            desired=Rotation.from_rotvec(turn*frac).as_matrix()@R0
            inc=np.r_[(pos-cur)*.001,Rotation.from_matrix(desired@R.T).as_rotvec()]
            yield np.r_[np.clip(inc/limits,-1.,1.), 1. if grip=='close' else -1.]

def camera(r):
    rgb,pts=rgbd(r.env)
    wrist=r.env.sim.render(camera_name='robot0_eye_in_hand',width=256,height=256)[::-1].copy()
    return rgb,wrist,pts

def post(q,t,meta,cameras):
    key,data=packet(q,t,meta,*cameras)
    q.frames[key]=t
    q.latest=(t,key,data)

def skill_weights(kind):
    with np.load("skill-check/coefficients.npz",allow_pickle=False) as f:
        return {x:f[kind+'_'+x] for x in ("center","coeff","rotations","grip","limits")}

def test(code,i,mail,policy=None,n=HORIZON):
    env=spawn(i)
    with ThreadPoolExecutor(max_workers=1) as pool:
        try:return play(code,i,mail,policy,n,env,pool)
        finally:
            mail.active=None
            env.close()

def play(code,i,mail,policy,n,env,pool):
    case=CASES[i]
    kind=case.kind
    role='hand' if code=='B' else 'supervise' if code in SUPERVISED else ''
    r=SimpleNamespace(env=env)
    obs=env.initial_obs
    score=Score(env)
    goal=GOALS[kind]
    choice=dict(instruction=goal,grip='FOLLOW',pace=1.)
    first=None
    previous=None
    seq=iter(())
    current=None
    pending=None
    offset=0
    submitted=-100
    idx=0
    queries=[];measure=[];actions=[];decisions=[];frames=[];arrivals=[]
    refused='';idle=0;changed=0;active_ticks=0;lift_at=None;grasp_at=None
    first_applied=None
    primary=None
    last=-1.
    if code=='K':
        from skill import Skill
        weights=skill_weights(kind)
        learned=None
    zero=env.robots[0].ee_force.copy()
    v0=env.view(obs)
    initial=hashlib.sha256(v0['head'].tobytes()+v0['wrist'].tobytes()).hexdigest()
    camera(r)  # allocate render buffers only. First live frame is captured below.
    q=mail.start(role)
    start=monotonic()
    def snapshot():
        return dict(**score.result(),agent_commands=len(decisions),changed_grip=changed,
              policy_ticks=active_ticks,hold_ticks=idle,elapsed=round(monotonic()-start,4))
    for t in range(n):
        target=start+t/FPS
        if target>monotonic():time.sleep(max(0.,target-monotonic()))
        now=monotonic()
        if t and now-start>=n/FPS:break
        if primary is None and t and (now-start>=PRIMARY/FPS or t==PRIMARY):primary=snapshot()
        view=None;rgb=None
        if not t and code=='A':
            try:seq=targets(r,fixed(*rgbd(env),kind))
            except (ValueError,RuntimeError) as e:refused=str(e)[:110]
        if not t and code=='K':
            try:learned=Skill(weights,env.view(obs)['head'],kind)
            except RuntimeError as e:refused=str(e)[:110]
        if role:
            while not q.received.empty():
                at,key,cmd=q.received.get_nowait()
                seen=q.frames[key]
                if decisions and seen<=decisions[-1]['seen']:continue
                rec=dict(key=key,received_s=round(at-start,4),seen=seen,used=t,command=cmd)
                decisions.append(rec)
                if role=='hand':seq=targets(r,cmd)
                else:choice=cmd
            if t%8==0:
                cams=camera(r)
                rgb=cams[0]
                pos,axes=xyz_hand(r)
                fingers=obs['robot0_gripper_qpos']
                meta=dict(goal=goal,seconds=round(monotonic()-start,3),remaining=n-t,
                  xyz_mm=pos.round(2).tolist(),axes=axes.round(4).tolist(),
                  gap_mm=round(float(fingers[0]-fingers[1])*1000,2),
                  force_change_N=round(float(np.linalg.norm(env.robots[0].ee_force-zero)),2),
                  fingers='open' if last<0 else 'close',applied=len(decisions))
                pool.submit(post,q,t,meta,cams)
        command=None
        if policy:
            if pending is not None and pending.done():
                current,dt=pending.result()
                queries[-1].update(used=t,inference_ms=round(dt*1000,2))
                offset=0
                pending=None
            if pending is None and t-submitted>=4:
                view=env.view(obs)
                rgb=view["head"]
                text=choice["instruction"]
                if previous!=text:first=rgb.copy()
                previous=text
                seed=42+100*i+idx
                inputs=policy.inputs(view,first,obs)
                pending=policy.queue.submit(policy.predict,inputs,text,seed)
                queries.append(dict(step=t,seed=seed,instruction=text))
                idx+=1;submitted=t
            if current is not None and offset<(10 if policy.pi else 50):
                command=np.clip(current[offset],-1.,1.) if policy.pi else osc_action(env,current,offset)
                offset+=1
        elif code=='K':
            if learned is not None and t<240:command=learned.action(t,*_tcp(env))
        else:command=next(seq,None)
        if command is None:
            command=np.r_[np.zeros(6),last]
            idle+=1
        else:
            active_ticks+=1
            if first_applied is None:first_applied=round(monotonic()-start,4)
        if role=='supervise':
            g=command[6]
            command=control(command,dict(grip=choice["grip"],pace='NORMAL'),last)
            command[:6]*=choice["pace"]
            changed+=int(np.sign(g)!=np.sign(command[6]))
        if t%5==0:
            if rgb is None:rgb=env.sim.render(camera_name='agentview',width=256,height=256)[::-1].copy()
            frames.append(rgb)
        before=monotonic()-start
        last=float(command[6])
        obs=env.step(command)[0]
        score.check(t+1,command)
        if score.grasped and grasp_at is None:grasp_at=t+1
        if score.carried and lift_at is None:lift_at=t+1
        p,_=xyz_hand(r)
        measure.append([t+1,now-start,before,monotonic()-start,*p,*((env.xyz()-[0,0,HEIGHT])*1000),
           int(score.grasped),int(score.carried),score.stable,len(score.lost),len(decisions),env.sim.data.qpos[env.joint_q]*1000])
        actions.append(command)
        if score.stable>=10 or score.dropped:break
    mail.active=None
    wall=monotonic()-start
    final=snapshot()
    if primary is None:primary=final.copy()
    if pending is not None:pending.result()
    assert abs(env.sim.data.time-env.start_time-len(actions)/20)<1e-5
    lag=1000*(np.asarray(measure)[:,1]-np.arange(len(measure))/FPS)
    info=dict(code=code,case=case.id,initial=initial,primary=primary,final=final,
        first_grasp_step=grasp_at,first_lift_step=lift_at,first_command_s=first_applied,
        refusal=refused,decision_count=len(decisions),first_decision_s=decisions[0]['received_s'] if decisions else None,
        predictions=sum("used" in v for v in queries),frames=len(q.frames),wall_s=round(wall,4),
        lag_p95_ms=round(float(np.percentile(lag,95)),2),max_lag_ms=round(float(max(lag)),2),
        late_ticks=int((lag>50).sum()))
    chunks=[0];film=io.BytesIO()
    for frame in frames:
        Image.fromarray(frame).save(film,format='JPEG',quality=88)
        chunks.append(film.tell())
    data=io.BytesIO()
    np.savez(data,report=dumps(info),decisions=dumps(decisions),queries=dumps(queries),actions=np.array(actions),
             trace=np.asarray(measure),jpeg=np.frombuffer(film.getvalue(),np.uint8),edges=np.asarray(chunks))
    mail.save(info,data.getvalue())
