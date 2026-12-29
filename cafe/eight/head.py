"""Fit the model's final action projection by regularized least squares on
flow-matching targets. All input encoders, hidden layers and control code are fixed.
No execution-time nearest-neighbor lookup, scripts or learned postprocessor.
"""
import hashlib,json,time,sys,os,io
from pathlib import Path
import numpy as np
from .data import examples
TIMES=(.26,.65,.96)
def windows():
    for rec,arr in examples():
        frame=arr['frame']
        # Use the same 12 starting points for each model. Capture transitions.
        steps=arr['osc'][:,6]>0
        switches=np.flatnonzero(np.diff(steps.astype('i')))+1
        required={0,len(frame)-1}
        for t in switches:
            for lead in (4,12):required.add(int(np.argmin(abs(frame-t+lead))))
        order=sorted(required)[:12]
        while len(order)<min(12,len(frame)):
            order.append(max((i for i in range(len(frame)) if i not in order),key=lambda i:min(abs(frame[i]-frame[j]) for j in order)))
        for j in sorted(order):
            x={k:arr[k][j] for k in ('head','wrist','intrinsic','wrist_intrinsic','wrist_extrinsic','proprio','robot0_eef_pos','robot0_eef_quat','robot0_gripper_qpos')}
            x.update(first=arr['head'][0],text=str(arr['text']),t=int(frame[j]),kind=rec['kind'],split=rec['split'],episode=rec['episode'])
            yield x,arr
def solve(samples,base,columns):
    # Rows hold the actual hidden vectors and residual velocities for this base.
    def stack(sub):
        rows=[r for r in samples if r[0]==sub]
        total={k:sum(len(v[2])for v in rows if v[1]==k)for k in ('coffee','bottle')}
        assert min(total.values())>0
        x=np.concatenate([r[2]for r in rows],0).astype('d')
        y=np.concatenate([r[3]for r in rows],0).astype('d')[:,columns]
        assert np.isfinite(x).all() and np.isfinite(y).all()
        scale=np.concatenate([np.full(len(r[2]),np.sqrt(.5/total[r[1]])) for r in rows])
        return x*scale[:,None],y*scale[:,None],total
    x,y,tb=stack('train')
    u,v,vb=stack('validation')
    assert x.shape[1]==base.shape[0]
    a=x.T@x;b=x.T@y
    unit=float(np.trace(a)/len(a))
    assert unit>0
    def score(y):return float(np.sum(y*y)/len(columns))
    record=dict(train_rows=tb,validation_rows=vb,velocity_mse_before=score(v),train_before=score(y),fits=[])
    best=float('inf')
    for coef in [.08,.32,1.28,5.12,20.48]:
        d=np.linalg.solve(a+np.eye(len(a))*unit*coef,b)
        # Limit the size of the learned change for the iterative sampler.
        strength=min(1.,.18*np.linalg.norm(base[:,columns])/max(np.linalg.norm(d),1.e-12))
        update=d*strength
        val=score(u@update-v)
        info=dict(lambda_ratio=coef,strength=float(strength),train_mse=score(x@update-y),validation_mse=val)
        record['fits'].append(info)
        if val<best:
            best=val
            delta=np.zeros(base.shape,dtype=np.float32)
            delta[:,columns]=update
            record['selected']=info
    assert np.linalg.norm(delta)>0 and np.isfinite(delta).all()
    return delta,record
def fit(name,base,cols,extract,output):
    samples=[];start=time.monotonic()
    for i,(item,arr) in enumerate(windows()):
        x,y=extract(item,arr,8200+i)
        samples.append((item['split'],item['kind'],x,y))
        if i%24==0:print('TRAIN',name,i+1,item['episode'],x.shape,round(time.monotonic()-start,2),flush=True)
    delta,rec=solve(samples,base,cols)
    rec.update(model=name,columns=list(map(int,cols)),shape=list(base.shape),trainable=int(base.shape[0]*len(cols)),
        seconds=round(time.monotonic()-start,2),objective='action velocity, class balanced',train_windows=sum(v[0]=='train'for v in samples),validation_windows=sum(v[0]=='validation'for v in samples))
    np.save(output/'delta.npy',delta,allow_pickle=False)
    rec['delta_sha256']=hashlib.sha256((output/'delta.npy').read_bytes()).hexdigest()
    print('FIT',name,json.dumps(rec),flush=True)
    return np.load(output/'delta.npy',allow_pickle=False),rec

def store(name,record,folder):
    lane=os.environ['ADAPT_LANE']
    dest=Path('/records')
    (dest/(lane+'-delta.npy')).write_bytes((folder/'delta.npy').read_bytes())
    data=json.dumps(record,indent=2,allow_nan=False)
    (folder/'training.json').write_text(data)
    (dest/(lane+'-training.json')).write_text(data)
    print('CHECKPOINT',name,record['delta_sha256'],flush=True)
