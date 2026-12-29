"""Use the pinned Versal action decoder fast path only after a paired check.
Vision must stay eager because the portable attention path reads host lengths.
"""
import contextlib, json, sys, time
from pathlib import Path
import numpy as np
from moving.infer import load
from benchmark.worker import infer

def tune(engine,view,prompt,seed):
    import torch
    from inference import speed
    from inference.action_graph import ActionGraph
    m=engine.model
    def call():
        torch.cuda.synchronize()
        t=time.perf_counter()
        ans=infer(engine,view['first'],view,prompt,seed,right_only=True)
        torch.cuda.synchronize()
        return ans,1000*(time.perf_counter()-t)
    call()
    a,tt=call(); _,tt2=call()
    report=dict(baseline_ms=round((tt+tt2)/2,2),selected='baseline')
    fn=m.generate_action_upvla_vpp
    def reset():
        m.generate_action_upvla_vpp=fn
        m._robot_fullgraph_wrappers=[]
        speed.configure(m,family=engine.family,mode='baseline')
    for mode in ['decoder_graph','safe']:
        try:
            speed.configure(m,family=engine.family,mode='safe')
            if mode=='decoder_graph':
                from inference import act_decoder
                act_decoder.configure(m,True)
                graph=ActionGraph(m,engine.family)
                m.generate_action_upvla_vpp=graph
                m._robot_fullgraph_wrappers=[graph]
            call()
            b,u=call(); _,v=call()
            pos=float(np.max(np.linalg.norm(a['xyz_camera']-b['xyz_camera'],axis=1))*1000)
            turn=float(np.max(np.linalg.norm(a['rotmat_camera']-b['rotmat_camera'],axis=(1,2))))
            grip=float(np.max(np.abs(a['gripper']-b['gripper'])))
            report[mode]=dict(ms=round((u+v)/2,2),max_mm=round(pos,4),rot=round(turn,4),grip=round(grip,4),
                 captures=int(graph.captures) if mode=='decoder_graph' else 0)
            if (pos<=6 and turn<=.075 and grip<=.1 and u+v<.95*(tt+tt2)):
                report['selected']=mode
                break
        except Exception as e:
            report[mode]=dict(error=type(e).__name__,message=str(e)[:180])
        reset()
    return report

def serve(folder,name):
    wire=sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        engine=load(name);selected=False
        print('ready',file=wire,flush=True)
        for line in sys.stdin:
            req=json.loads(line)
            with np.load(folder/'views.npz',allow_pickle=False) as item:view=dict(item)
            if not selected:
                report=tune(engine,view,req['prompt'],req['seed'])
                print('PAIR_CHECK',name,report,flush=True)
                (folder/'backend.json').write_text(json.dumps(report,allow_nan=False))
                selected=True
            out=infer(engine,view['first'],view,req['prompt'],req['seed'],right_only=True)
            np.savez(folder/'actions.npz',**out)
            print("ok",file=wire,flush=True)
if __name__=='__main__':serve(Path(sys.argv[1]),sys.argv[2])
