"""A MuJoCo-only observation and waypoint interface for six simultaneous café tests.
The external agent receives calibrated cameras, current hand feedback and a clock.
It chooses every target. No pick procedure, goal coordinates or model checkpoint.
"""
from contextlib import ExitStack
import hashlib,json,time,os,sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw
from cafe import HEIGHT,INSTRUCTIONS
from lessons import open_scene
from benchmark.geometry import _tcp,_camera
from benchmark.guided import Scene,sheet
from benchmark.supervise import CHECKS

def save(p,s):
    t=p.with_suffix('.part')
    t.write_text(json.dumps(s,indent=2,allow_nan=False)+'\n')
    t.replace(p)

def rgbd(env):
    sim=env.sim
    cam='agentview'
    rgb,raw=sim.render(camera_name=cam,width=256,height=256,depth=True)
    raw=raw[::-1].copy().astype(float)
    ext=sim.model.stat.extent
    near=sim.model.vis.map.znear*ext
    far=sim.model.vis.map.zfar*ext
    depth=near/(1-raw*(1-near/far))
    xyz,basis,fovy=_camera(sim,cam)
    v,u=np.indices((256,256))
    f=128./np.tan(np.deg2rad(fovy/2))
    rays=np.stack(((u-127.5)/f,(v-127.5)/f,np.ones_like(depth)),axis=-1)
    pts=xyz.copy()+depth[:,:,None]*(rays@basis.T)
    pts[:,:,2]-=HEIGHT
    return rgb[::-1].copy(),(pts*1000).astype(np.float32)

def xyz_hand(r):
    p,rot=_tcp(r.env)
    return (p-[0,0,HEIGHT])*1000,rot.copy()

def describe(r,folder,step):
    p,R=xyz_hand(r)
    view=r.view()
    rgb,points=rgbd(r.env)
    assert np.array_equal(rgb,view['head'])
    np.savez_compressed(folder/f'cam-{step}-{r.i}.npz',rgb=rgb,xyz=points,wrist=view['wrist'])
    return dict(id=r.i,goal=INSTRUCTIONS[r.kind],xyz_mm=p.round(2).tolist(),
                axes=R.round(4).tolist(),gap_mm=round(float(view['proprio'][9])*80,2),
                force_change_N=round(float(np.linalg.norm(r.env.robots[0].ee_force-r.zero)),2),
                previous_grip='close' if r.last>0 else 'open')

def plan_valid(data,ids,n):
    if type(data)!=dict or set(data)!=set(map(str,ids)): raise ValueError('row ids')
    for key,seq in data.items():
        if not isinstance(seq,list) or not 1<=len(seq)<=12: raise ValueError('waypoints')
        for w in seq:
            if type(w)!=list or len(w)!=6: raise ValueError('format')
            ticks,x,y,z,yaw,grip=w
            if type(ticks)!=int or ticks<1 or ticks>n or grip not in ('open','close'):raise ValueError('tick/grip')
            if not all(type(q) in (float,int) and np.isfinite(q) for q in [x,y,z,yaw]):raise ValueError('number')
            if not (-320<=x<=260 and -370<=y<=370 and 0<=z<=420 and -180<=yaw<=180): raise ValueError('limits '+key)
        if sum(w[0] for w in seq)!=n: raise ValueError(f'Row {key} needs {n} ticks')
    return data

def execute(r,seq,end):
    limits=np.asarray(r.env.robots[0].controller.output_max)
    for ticks,x,y,z,yaw,grip in seq:
        start,R0=xyz_hand(r)
        finish=np.array([x,y,z])
        R1=Rotation.from_euler('z',yaw,degrees=True).as_matrix()@np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,-1.]])
        turn=Rotation.from_matrix(R1@R0.T).as_rotvec()
        for tick in range(1,ticks+1):
            if len(r.actions)==end-8:r.previous=r.view()
            current,R=xyz_hand(r)
            frac=tick/ticks
            target=start+frac*(finish-start)
            desired=Rotation.from_rotvec(frac*turn).as_matrix()@R0
            pose=np.r_[(target-current)/1000.,Rotation.from_matrix(desired@R.T).as_rotvec()]
            cmd=np.r_[np.clip(pose/limits,-1.,1.),1. if grip=='close' else -1.]
            r.last=cmd[-1]
            r.obs=r.env.step(cmd)[0]
            r.actions.append(cmd)
            r.score.check(len(r.actions),cmd)
            if r.score.stable>=10 or r.score.dropped:
                r.done=True
                return
    assert len(r.actions)==end

def run(folder,out,preview):
    folder.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    if list(folder.glob('review-*.png')):raise ValueError('Use empty folder for each session')
    with ExitStack() as stack:
        rows=[]
        initial={}
        for kind in INSTRUCTIONS:
            for idx in range(3):
                env=open_scene(kind,'test',idx,render=True)
                stack.callback(env.close)
                r=Scene(len(rows),kind,env)
                rows.append(r)
                initial[str(r.i)]=hashlib.sha256(r.previous['head'].tobytes()+r.previous['wrist'].tobytes()).hexdigest()
        save(out/'initial.json',initial)
        for step,end in zip(CHECKS,(*CHECKS[1:],240)):
            active=[r for r in rows if not r.done]
            if not active: break
            ids=[r.i for r in active]
            path=folder/f'review-{step}.png'
            sheet(active,step,path)
            meta=dict(step=step,end=end,ids=ids,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                      rows=[describe(r,folder,step) for r in active])
            save(folder/f'observe-{step}.json',meta)
            save(folder/'pending.json',meta)
            print('READY',step,end,ids,flush=True)
            if preview: return
            name=folder/f'decision-{step}.json'
            then=time.monotonic()
            warn=None
            while True:
                if time.monotonic()-then>2400: raise TimeoutError('Expired')
                if name.exists():
                    try:
                        data=json.loads(name.read_text())
                        if data['step']!=step or data['sha256']!=meta['sha256']:raise ValueError('Wrong sheet')
                        plans=plan_valid(data['choices'],ids,end-step)
                        break
                    except (KeyError,ValueError,TypeError) as e:
                        if warn!=str(e):
                            warn=str(e)
                            save(folder/f'error-{step}.json',dict(reason=warn))
                time.sleep(.2)
            save(out/f'applied-{step}.json',dict(step=step,sha256=meta['sha256'],choices=plans,elapsed=time.monotonic()-then))
            (folder/'pending.json').unlink()
            for r in active:
                execute(r,plans[str(r.i)],end)
                np.save(out/f'direct-{r.i}.npy',np.array(r.actions),allow_pickle=False)
            save(out/'progress.json',[dict(row=r.i,**r.score.result()) for r in rows])
        assert all(r.done or len(r.actions)==240 for r in rows)
        save(out/'scores.json',[dict(row=r.i,**r.score.result()) for r in rows])
        save(folder/'finished.json',dict(finished=True))
        print('Finished.',flush=True)

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),'--preview' in sys.argv)
