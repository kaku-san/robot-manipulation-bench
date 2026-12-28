"""Optional CPU diagnostic. No learned policy, scoring, rendering, or network.

Replay Phase 1 actions until the first reported verification in each trial.
Compare only locally repeated starts that match the recorded hand and item
within 2 mm, tilt within 3 degrees and opening within 2 mm, with two contacts.
Test the same grasp with three prescribed speed profiles. Stop at the first
missing finger, 15 degree tilt or item height <=25 mm. This uses known
recordings, no live inference. Never include it in benchmark scores.
"""
import io,zipfile,json,argparse
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from .guard import TOP,limit
from scipy.spatial.transform import Rotation
from moving.environment import spawn
from cafe import HEIGHT,Score
from cafetest.direct import xyz_hand
from .race import measure_contact
from .stability import write,field
from .compare import BASE, OUT

def branch(id_,actions,reference,aux,kind):
    env=spawn(id_,render=False)
    try:
        robot=SimpleNamespace(env=env)
        for u in actions:obs=env.step(u)[0]
        score=Score(env)
        anchor,R=xyz_hand(robot)
        start=(env.xyz()-[0,0,HEIGHT])*1000
        tilt,f=measure_contact(env,score)
        dx=float(np.linalg.norm(anchor-reference[4:7]))
        dy=float(np.linalg.norm(start-reference[7:10]))
        dt=abs(float(tilt-aux[0]))
        dw=abs(float(np.subtract(*obs['robot0_gripper_qpos'])*1000-aux[2]))
        eligible=dx<=2 and dy<=2 and dt<=3 and dw<=2 and f==2 and start[2]>25 and tilt<15
        summary=dict(error_hand_mm=field(dx),error_item_mm=field(dy),error_tilt_deg=field(dt),
            error_opening_mm=field(dw),bilateral=int(f==2),initial_height_mm=field(start[2]),
            initial_tilt_deg=field(tilt),eligible=int(eligible))
        if not eligible:return summary,None
        v=np.zeros(2)
        samples=[]
        # No slip interlock here. Isolate the effect of horizontal acceleration.
        for k in range(85):
            p,R=xyz_hand(robot)
            e=Rotation.from_matrix(TOP@R.T).as_rotvec()
            moving=kind!='still' and k>=40
            if moving:
                cap=(.096,.24,.48)[min((k-40)//15,2)] if kind=='ramp' else .48
                v+=limit(np.array([0.,cap])-v,.025 if kind=='ramp' else .10)
            else:v=limit((anchor[:2]-p[:2])/50,.09)
            u=np.r_[v,np.clip((anchor[2]-p[2])/50,-.15,.15),np.clip(e/.5,-.45,.45),1.]
            env.step(u)
            h=xyz_hand(robot)[0]
            xyz=(env.xyz()-[0,0,HEIGHT])*1000
            tilt,f=measure_contact(env,score)
            good=f==2 and tilt<15 and xyz[2]>25
            samples.append([*h,*xyz,tilt,f,good])
            if not good:break
        return summary,np.array(samples)
    finally:env.close()

def run(base,out):
    rows=[]
    with zipfile.ZipFile(base/'runs.zip') as arc:
        for path in sorted(arc.namelist()):
            with np.load(io.BytesIO(arc.read(path)),allow_pickle=False) as z:
                r=json.loads(z['report'].item())
                v=next((e['step']-1 for e in r['events'] if e['event']=='verified'),None)
                if v is None:continue
                case=r['case']
                i=int(case[1])+(3 if case.startswith('C') else 0)
                prefix=(i,z['actions'][:v],z['trace'][v-1],np.r_[z['aux'][v-1,:2],z['aux'][v,2]])
                first,t=branch(*prefix,'still')
                row=dict(trial=r['code']+'-'+case,tick=v,**first)
                if first['eligible']:
                    n=int(np.sum(t[:40,-1]))
                    row.update(stable_ticks_first_40=n,passed=int(n==40))
                    if n==40:
                        for kind in ['still','fast','ramp']:
                            if kind=='still':test=t
                            else:
                                check,test=branch(*prefix,kind)
                                assert check==first
                                np.testing.assert_allclose(test[:40],t[:40],rtol=0,atol=1e-7)
                            row[kind+'_stable_ticks']=int(np.sum(test[40:,-1]))
                            row[kind+'_dy_mm']=field(test[-1,4]-t[39,4])
                            row[kind+'_survived']=int(row[kind+'_stable_ticks']==45)
                rows.append(row)
                print(row['trial'],row['eligible'],row.get('stable_ticks_first_40'),row.get('ramp_survived'))
    write(out,'isolated.csv','trial tick error_hand_mm error_item_mm error_tilt_deg error_opening_mm bilateral initial_height_mm initial_tilt_deg eligible stable_ticks_first_40 passed still_stable_ticks still_dy_mm still_survived fast_stable_ticks fast_dy_mm fast_survived ramp_stable_ticks ramp_dy_mm ramp_survived',rows)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--baseline',type=Path,default=BASE)
    ap.add_argument('--folder',type=Path,default=OUT)
    opt=ap.parse_args()
    run(opt.baseline,opt.folder)
