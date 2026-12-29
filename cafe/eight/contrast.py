"""Within-model, matched first predictions and closed-loop trajectories.
Use new scenes only. Compare original vs tuned solo models before any planner action.
"""
from .audit import *
def compare_signals(v1,v2):
    a1,d1,q1,t1,x1,u1,p1,w1,mode1,pred1=v1
    a2,d2,q2,t2,x2,u2,p2,w2,mode2,pred2=v2
    assert a1['initial']==a2['initial'] and not d1 and not d2
    assert a1['model']==a2['model'] and not a1['backend']['tuned'] and a2['backend']['tuned']
    assert q1[0]['step']==q2[0]['step']==0 and q1[0]['seed']==q2[0]['seed']
    assert q1[0]['instruction']==q2[0]['instruction']
    # PI predicts normalized operational-space actions. Versal predicts absolute targets.
    def dist(x,y):return np.linalg.norm(x-y,axis=-1)
    def rms(x):return round(float(np.sqrt(np.mean(x**2))),5)
    pi=a1['model']=='pi05'
    n=min(100,len(t1),len(t2))
    a=max(q1[0]['used'],q2[0]['used'])
    assert n>a
    sl=slice(a,n)
    raw=dist(p1[sl,:3],p2[sl,:3])
    applied=dist(u1[sl,:3],u2[sl,:3])
    reach=dist(t1[:n,4:7],t2[:n,4:7])
    return dict(same_frame=a1['initial'],seed=q1[0]['seed'],prompt=q1[0]['instruction'],
        chunk=len(pred1[0]),chunk_xyz_unit='normalized translation' if pi else 'mm in camera frame',
        chunk_xyz_rms=rms(dist(pred1[0,:,:3],pred2[0,:,:3])*(1 if pi else 1000)),
        first_raw_changed=int(not np.array_equal(pred1[0],pred2[0])),
        base_first_ms=q1[0]['used']*50,tuned_first_ms=q2[0]['used']*50,
        first_common_tick=a,last_tick=n-1,
        request_xyz_rms=rms(raw),executed_xyz_rms=rms(applied),
        base_tuned_xyz_differ_pct=round(float(np.mean(applied>1.e-6)*100),2),
        grip_sign_diff_ticks=int(np.sum((u1[sl,6]>0)!=(u2[sl,6]>0))),
        hand_path_rms_mm=rms(reach),hand_peak_mm=round(float(np.max(reach)),3),
        hand_final_mm=round(float(reach[-1]),3))
def run():
    rows=a.read(OUT/'matrix.csv')
    out=[]
    for k in GROUPS:
        with zipfile.ZipFile(OUT/(k+'.zip')) as archive:
            for s in NAMES[12:]:
                def one(cond):
                    r=next(v for v in rows if v['condition']==k+cond+'2' and v['scene']==s)
                    return r,a.unpack(archive.read('runs/%02d.npz'%int(r['run'][1:])))
                base,u=one('B');tuned,v=one('T')
                out.append(dict(scene=s,model=GROUPS[k],base_run=base['run_id'],tuned_run=tuned['run_id'],
                     base_strict=base['strict'],tuned_strict=tuned['strict'],**compare_signals(u,v)))
    assert len(out)==18
    write(OUT/'motion.csv',out)
    for k in GROUPS:
        b=[r for r in out if r['model']==GROUPS[k]]
        print(k, sum(r['first_raw_changed']for r in b),'changed, median path RMS mm',statistics.median(r['hand_path_rms_mm'] for r in b),
              'median requested/applied XYZ',*[statistics.median(r[f]for r in b)for f in ('request_xyz_rms','executed_xyz_rms')])
if __name__=='__main__':run()
