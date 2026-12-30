"""One-way open-cup experiment on fixed LitchiSim trajectories.

Uses LitchiCore SPH kernels and normalization as in demos/household/bottle_flip.
The open boundary, escape rule and one-way pose playback are specific to this test.
"""
import csv, io, json, math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import warp as wp
from sph_subset import _k_density, _k_accel, _k_integrate

@wp.kernel
def boundary(x:wp.array(dtype=wp.vec3), v:wp.array(dtype=wp.vec3),
             lost:wp.array(dtype=int), tick:wp.array(dtype=int),
             poses:wp.array(dtype=wp.transform), radius:float, rim:float,
             gap:float, dt:float):
    i = wp.tid()
    t = tick[0]
    pose = poses[t+1]
    q = wp.transform_get_rotation(pose)
    p = wp.transform_point(wp.transform_inverse(pose),x[i])
    r = wp.length(wp.vec3(p[0],p[1],0.0))
    if r > radius and p[2] >= rim:
        lost[i] = 1
    if lost[i] != 0:
        # Remove escaped particles from the fluid neighborhood.
        x[i] = wp.vec3(3.0+0.03*float(i%64), 3.0+0.03*float(i/64), 3.0)
        v[i] = wp.vec3(0.0)
        return
    wall = (x[i]-wp.transform_point(poses[t],p))/dt
    u = wp.quat_rotate_inv(q,v[i]-wall)
    if p[2] < 0.006+gap:
        p[2] = 0.006+gap
        u[2] = wp.max(u[2],0.0)
        u[0] *= 0.998
        u[1] *= 0.998
    if r > radius-gap and p[2] < rim:
        normal = wp.vec3(p[0]/r,p[1]/r,0.0)
        p -= (r-radius+gap)*normal
        u -= wp.max(0.0,wp.dot(u,normal))*normal
        u *= 0.998
    x[i] = wp.transform_point(pose,p)
    v[i] = wall+wp.quat_rotate(q,u)

@wp.kernel
def inc(tick:wp.array(dtype=int)):
    tick[0] += 1

root=Path('/records')
cases={int(r['index']):r for r in csv.DictReader(open('fixtures.csv'))}
def path(label):
    if label.startswith('rest-'):
        pos,rot,size=path(label[5:])
        return pos*0.,Rotation.identity(len(pos)),size
    if label in ('still','pour'):
        t=np.arange(301)*.01
        q=Rotation.from_euler('y',np.clip(t-.5,0,1)*(110 if label=='pour' else 0),degrees=True)
        return np.zeros((len(t),3)),q,np.array([.032,.095])
    idx=int(label.split('-')[1])
    c=cases[idx]
    assert c['kind']=='coffee'
    p=np.load(io.BytesIO((root/(label+'.npz')).read_bytes()))['pose']
    assert np.allclose(np.diff(p[:,0]),.01)
    return p[:,1:4]-p[0,1:4], Rotation.from_quat(p[:,[5,6,7,4]]), np.array([int(c['radius'])-4,int(c['height'])])*.001

def simulate(label,fill):
    xyz,rot,(radius,rim)=path(label)
    spacing=.004
    volume=112e-6 if fill=='regular' else .9*math.pi*radius**2*(rim-.006)
    axis=np.arange(-9,10)*spacing
    xy=np.array([[a,b] for a in axis for b in axis if a*a+b*b<=(radius-spacing*.5)**2])
    count=round(volume/spacing**3)
    layers=math.ceil(count/len(xy))
    np.random.default_rng(250).shuffle(xy)
    cloud=np.array([[a,b,.006+spacing*(j+.5)] for j in range(layers) for a,b in xy])[:count]
    cloud+=np.random.default_rng(1024).uniform(-.00004,.00004,cloud.shape)
    n=len(cloud)
    sub=200
    dt=.01/sub
    quat=rot.as_quat()
    for t in range(1,len(quat)):
        if quat[t]@quat[t-1]<0:quat[t]*=-1
    # Settle the water for 0.4 s before following the recorded motion.
    knots=np.vstack([np.repeat(np.r_[xyz[0],quat[0]][None,:],40,axis=0),np.c_[xyz,quat]])
    gridtime=np.arange(sub*(len(knots)-1)+1)/sub
    motion=np.array([np.interp(gridtime,np.arange(len(knots)),v) for v in knots.T]).T.copy()
    motion[:,3:]/=np.linalg.norm(motion[:,3:],axis=1)[:,None]
    poses=wp.array(motion.astype('f'),dtype=wp.transform)
    x=wp.array(rot[0].apply(cloud).astype('f'),dtype=wp.vec3)
    v=wp.zeros(n,dtype=wp.vec3)
    a=wp.empty_like(v)
    density=wp.empty(n,dtype=float)
    lost=wp.zeros(n,dtype=int)
    tick=wp.zeros(1,dtype=int)
    grid=wp.HashGrid(48,48,48)
    grid.reserve(n)
    mass=998.*volume/n
    h=2*(volume/n)**(1/3)
    norm=mass*315/(64*math.pi*h**9)
    pnorm=-45*mass/(math.pi*h**6)
    grid.build(x,h)
    wp.load_module(module=_k_density.module,device='cuda:0')
    wp.load_module(device='cuda:0')
    with wp.ScopedCapture(device='cuda:0') as cap:
        for _ in range(10):
            grid.build(x,h)
            wp.launch(_k_density,n,[grid.id,x,density,h,norm])
            wp.launch(_k_accel,n,[grid.id,x,v,density,a,h,998.,156.,pnorm,-pnorm*.2,wp.vec3(0.,0.,-9.81)])
            wp.launch(_k_integrate,n,[x,v,a,dt])
            wp.launch(boundary,n,[x,v,lost,tick,poses,float(radius),float(rim),spacing*.5,dt])
            wp.launch(inc,1,[tick])
    frames=[]
    escaped=[]
    for t in range(len(knots)-1):
        for _ in range(sub//10):wp.capture_launch(cap.graph)
        j=t+1-40
        if j>=0 and (j%10==0 or j==len(xyz)-1):
            mask=lost.numpy().astype(bool)
            pos=rot[j].inv().apply(x.numpy()-xyz[j])
            assert np.isfinite(pos).all()
            pos[mask]=np.nan
            frames.append(pos)
            escaped.append(int(mask.sum()))
    assert int(tick.numpy()[0])==(len(knots)-1)*sub
    print('check',label,fill,escaped[:5],escaped[-1],np.nanpercentile(frames[0][:,2],[0,50,99,100]),flush=True)
    # Preserve any pre-motion loss for exclusion instead of discarding the clip.
    if escaped[0]:print('INVALID: loss before motion',label,fill,escaped[0])
    assert np.all(np.diff(escaped)>=0)
    result=dict(label=label,fill=fill,ml=round(volume*1e6,2),particles=n,lost=escaped[-1],
                lost_ml=round(escaped[-1]*volume*1e6/n,3),r_mm=round(radius*1000),h_mm=round(rim*1000))
    buf=io.BytesIO()
    np.savez_compressed(buf,mm=np.round(np.nan_to_num(np.array(frames)*1000,nan=-999)).astype('i2'),escaped=escaped)
    stem='water-'+label+'-'+fill
    (root/(stem+'.npz')).write_bytes(buf.getvalue())
    (root/(stem+'.json')).write_text(json.dumps(result)+'\n')
    print(result,flush=True)
    return result

if __name__=='__main__':
    wp.init()
    wp.set_device('cuda:0')
    import sys
    if 'rest' in sys.argv:
        for i in (19,20,23,24):simulate(f'rest-trial-{i:03d}-local','high')
        sys.exit(0)
    if 'resume' in sys.argv:
        for name in sys.argv[2:]:
            label,fill=name.rsplit('-',1)
            simulate(label,fill)
        sys.exit(0)
    assert simulate('still','regular')['lost']==0
    assert simulate('pour','regular')['lost']>0
    for i in (19,20,23,24):
        for run in ('trial','replay'):
            for fill in ('regular','high'):
                simulate(f'{run}-{i:03d}-local',fill)
