"""One trial at a time. Only the monotonic clock can delay a physics tick."""
import io, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from types import SimpleNamespace
import numpy as np
from PIL import Image
from cafe import Score,HEIGHT
from cafetest.direct import xyz_hand,rgbd
from benchmark.geometry import osc_action,_tcp
from benchmark.supervise import control
from four.scenes import GOALS
from adapt.scenes import CASES,spawn
from .plan import local, request, SCRIPT, FALLBACK
from .schedule import group,role as get_role


from moving.bridge import packet,dumps

PRIMARY=240
HORIZON=400
FPS=20


from moving.race import targets,camera,post
from benchmark.geometry import _camera
from tracking.control import join
from .guard import Guard,Fingers
from force.servo import GripServo

def measure_contact(env,score):
    # Evaluation only. Never passed to motion code.
    m=env.sim.model
    obj=m.body_name2id("item")
    fingers=set()
    for c in env.sim.data.contact[:env.sim.data.ncon]:
        a,b=c.geom1,c.geom2
        if obj not in (m.geom_bodyid[a],m.geom_bodyid[b]):continue
        name=m.geom_id2name(b if m.geom_bodyid[a]==obj else a) or ""
        for digit in (1,2):
            if "finger"+str(digit) in name:fingers.add(digit)
    tilt=float(np.rad2deg(np.arccos(np.clip(score.rotation()[2,2],-1,1))))
    return tilt,len(fingers)

def test(code,i,mail,policy=None,n=HORIZON,law="adaptive"):
    env=spawn(i)
    with ThreadPoolExecutor(max_workers=1) as pool:
        try:return play(code,i,mail,policy,n,env,pool,law)
        finally:
            mail.active=None
            env.close()

def play(code,i,mail,policy,n,env,pool,law):
    case=CASES[i]
    kind=case.kind
    role=get_role(code)
    scripted=group(code)==7
    tracked=group(code) in (2,3,4,5,7)
    paired=getattr(mail,'paired',{}).get((i,law)) if scripted else None
    script_at=(FALLBACK if paired is None else paired) if scripted else None
    script_applied=False
    sensing=tracked or bool(role)
    timed=code not in ('A','L') and code[-1]!='0'
    tr=Guard(law if tracked else 'fixed') if sensing else None
    pads=Fingers(env.sim) if sensing else None
    servo=GripServo(env,pads) if tracked else None
    effort=[]
    aux=[];raw_actions=[];requests=[];modes=[];snapshots=[];issued=None
    level=longest=0; skipped=0; slot=-1
    assert (policy is None)==(code in ('A','L'))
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
    zero=env.robots[0].ee_force.copy()
    v0=env.view(obs)
    initial=hashlib.sha256(v0['head'].tobytes()+v0['wrist'].tobytes()).hexdigest()
    camera(r)  # allocate render buffers only. First live frame is captured below.
    q=mail.start(role)
    q.minimal=not tracked
    start=monotonic()
    def snapshot():
        return dict(**score.result(),agent_commands=len(decisions),changed_grip=changed,
              level_ticks=longest,stable_lift=bool(longest>=5),skipped=skipped,
              policy_ticks=active_ticks,hold_ticks=idle,elapsed=round(monotonic()-start,4))
    for t in range(n):
        target=start+t/FPS
        if target>monotonic():time.sleep(max(0.,target-monotonic()))
        now=monotonic()
        if t and now-start>=n/FPS:break
        if primary is None and t and (now-start>=PRIMARY/FPS or t==PRIMARY):primary=snapshot()
        view=None;rgb=None
        tracked_xy=None
        if sensing:
            tr.frame_tick=t
            tr.sense(t,env.robots[0].ee_force-zero)
            tr.pads=pads.sample(env.sim.data)
            tr.normal=servo.sense() if tracked else [0.,0.]
            if t%2==0:
                rgb,pts=rgbd(env)
                tr.surface(rgb,pts)
                tr.observe(pts,t)
            tracked_xy=tr.estimate(t)
        if scripted and t==script_at:
            choice=SCRIPT.copy()
            tr.new_plan=True
            script_applied=True
            tr.event(t,'script_applied',paired=paired is not None)
        if role:
            while not q.received.empty():
                at,key,cmd=q.received.get_nowait()
                seen=q.frames[key]
                if decisions and seen<=decisions[-1]['seen']:continue
                rec=dict(key=key,received_s=round(at-start,4),seen=seen,used=t,command=cmd)
                decisions.append(rec)
                tr.new_plan=True
                if role=='hand':
                    seq=targets(r,cmd)
                    tr.aim=next((np.array(w[1:3],float) for w in cmd if w[-1]=='open' and w[2]>0),None)
                else:choice=cmd
            if t%6==0:
                wrist=env.sim.render(camera_name='robot0_eye_in_hand',width=256,height=256)[::-1].copy()
                cams=rgb,wrist,pts
                rgb=cams[0]
                pos,axes=xyz_hand(r)
                fingers=obs['robot0_gripper_qpos']
                meta=dict(goal=goal,assisted=tracked,track=tr.describe(t),seconds=round(monotonic()-start,3),remaining=n-t,
                  xyz_mm=pos.round(2).tolist(),axes=axes.round(4).tolist(),
                  gap_mm=round(float(fingers[0]-fingers[1])*1000,2),
                  force_change_N=round(float(np.linalg.norm(env.robots[0].ee_force-zero)),2),
                  fingers='open' if last<0 else 'close',applied=len(decisions))
                pool.submit(post,q,t,meta,cams)
        command=None;sequence_index=-1
        if policy:
            if pending is not None and pending.done():
                current,dt=pending.result()
                queries[-1].update(used=t,inference_ms=round(dt*1000,2))
                origin,basis,_=_camera(env.sim,'agentview')
                live=(basis.T@(_tcp(env)[0]-origin)).copy()
                age=t-submitted
                offset=join(policy.pi,current,issued,live,age,slot>=0,basis.T@_tcp(env)[1]) if timed else 0
                skipped+=offset
                queries[-1].update(offset=offset,age_ticks=age,shift_mm=round(float(np.linalg.norm(live-issued)*1000),3))
                slot=len(queries)-1
                snapshots.append(np.asarray(current if policy.pi else np.column_stack([current["xyz_camera"],
                   current['rotmat_camera'].reshape(50,9),current['gripper'].reshape(50,1)]),dtype=np.float32))
                pending=None
            if pending is None and t-submitted>=4:
                view=env.view(obs)
                rgb=view["head"]
                issued=view["proprio"][:3].copy()
                text=choice["instruction"]
                if previous!=text:first=rgb.copy()
                previous=text
                seed=42+100*(6 if i in (6,7,8) else i)+idx
                inputs=policy.inputs(view,first,obs)
                pending=policy.queue.submit(policy.predict,inputs,text,seed)
                queries.append(dict(step=t,seed=seed,instruction=text))
                idx+=1;submitted=t
            if current is not None and offset<(10 if policy.pi else 50):
                command=np.clip(current[offset],-1.,1.) if policy.pi else osc_action(env,current,offset)
                sequence_index=offset;offset+=1
        elif code=='L':
            cur,rot=xyz_hand(r)
            command=local(t,tr,cur,rot)
        else:command=next(seq,None)
        if tracked:tr.live_request=command is not None
        if command is None:
            command=np.r_[np.zeros(6),last]
            idle+=1
        else:
            active_ticks+=1
            if first_applied is None:first_applied=round(monotonic()-start,4)
        raw_actions.append(command.copy())
        if role=='supervise' or scripted:
            if not tracked and choice['grip']=='PICK_PLACE':raise ValueError('bad plan')
            g=command[6]
            command=control(command,dict(grip=request(choice,tracked,tr),pace='NORMAL'),last)
            command[:6]*=choice["pace"]
            changed+=int(np.sign(g)!=np.sign(command[6]))
        requests.append(command.copy())
        width=float(np.subtract(*obs['robot0_gripper_qpos'])*1000)
        pos,axes=xyz_hand(r)
        if tracked:
            command,mode=tr.apply(t,command,pos,axes,width,first_applied is not None,
                   (role=='supervise' or scripted) and request(choice,tracked,tr)=='OPEN')
        else:mode='off'
        if tracked:servo.target=tr.target
        modes.append(mode)
        xy_before=tracked_xy.copy() if tracked_xy is not None else np.zeros(2)
        if t%5==0:
            if rgb is None:rgb=env.sim.render(camera_name='agentview',width=256,height=256)[::-1].copy()
            frames.append(rgb)
        before=monotonic()-start
        last=float(command[6])
        obs=env.step(command)[0]
        if tracked:
            effort.append([servo.target,*tr.normal,*servo.motors(),tr.band(),int(tr.landing(pos)),*(tr.aim if tr.aim is not None else [None,None])])
        score.check(t+1,command)
        if score.grasped and grasp_at is None:grasp_at=t+1
        if score.carried and lift_at is None:lift_at=t+1
        tilt,contacts=measure_contact(env,score)
        level=level+1 if contacts==2 and tilt<15 and env.xyz()[2]>HEIGHT+.025 else 0
        longest=max(level,longest)
        aux.append([tilt,contacts,width,level,slot,sequence_index,*xy_before,int(tracked_xy is not None),
                   tr.h if tracked else 0, t-tr.seen if tracked else -1,*pos])
        p,_=xyz_hand(r)
        measure.append([t+1,now-start,before,monotonic()-start,*p,*((env.xyz()-[0,0,HEIGHT])*1000),
           int(score.grasped),int(score.carried),score.stable,len(score.lost),len(decisions),env.sim.data.qpos[env.joint_q]*1000])
        actions.append(command)
        if score.stable>=10 or score.dropped:break
    if group(code)==3:
        if not hasattr(mail,'paired'):mail.paired={}
        mail.paired[i,law]=decisions[0]['used'] if decisions else None
    mail.active=None
    wall=monotonic()-start
    final=snapshot()
    if primary is None:primary=final.copy()
    if pending is not None:pending.result()
    assert abs(env.sim.data.time-env.start_time-len(actions)/20)<1e-5
    lag=1000*(np.asarray(measure)[:,1]-np.arange(len(measure))/FPS)
    info=dict(code=code,case=case.id,model=policy.name if policy else "direct",timed=timed,tracked=tracked,initial=initial,primary=primary,final=final,
        first_grasp_step=grasp_at,first_lift_step=lift_at,first_command_s=first_applied,
        refusal=refused,decision_count=len(decisions),first_decision_s=decisions[0]['received_s'] if decisions else None,
        predictions=sum("used" in v for v in queries),frames=len(q.frames),wall_s=round(wall,4),
        lag_p95_ms=round(float(np.percentile(lag,95)),2),max_lag_ms=round(float(max(lag)),2),
        late_ticks=int((lag>50).sum()))
    info.update(phase="seven",settings=[tr.stage7,tr.shape7] if tracked else None,script=SCRIPT if scripted else None,script_at=script_at,script_applied=script_applied,paired_tick=paired,close_risk=tr.extra if tracked else [],load_trace=tr.diag if tracked else [],backend=getattr(policy,"backend",None),servo_trace=tr.samples if tracked else [],law=law,landing=tr.phase4 if tracked else [],effort=effort,motion=tr.motion if tracked else [],touch_mm=tr.readings if tracked else [],history=tr.history if tracked else [],events=tr.events if tracked else [])
    chunks=[0];film=io.BytesIO()
    for frame in frames:
        Image.fromarray(frame).save(film,format='JPEG',quality=88)
        chunks.append(film.tell())
    data=io.BytesIO()
    np.savez(data,report=dumps(info),decisions=dumps(decisions),queries=dumps(queries),actions=np.array(actions),
             trace=np.asarray(measure),aux=np.asarray(aux),raw=np.asarray(raw_actions),mode=np.asarray(modes),
             requested=np.asarray(requests),predictions=np.asarray(snapshots),jpeg=np.frombuffer(film.getvalue(),np.uint8),edges=np.asarray(chunks))
    mail.save(info,data.getvalue())
