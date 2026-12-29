from .head import fit,store,TIMES
import os,sys,json,contextlib
from pathlib import Path
import numpy as np
from unittest.mock import patch
from benchmark.worker import right_arm_mask,infer
import hashlib
ROOT=Path.cwd()
STATS_SHA = "6977ebcfbf9f17660da323f285a98747ceede4b5c449d0de74f129e6a877a0ba"
def _codec(checkpoint):
    """Use upstream sampling, both frame conventions, and frozen quantiles."""
    sys.path.insert(0, str(ROOT / ".vendor/Versal"))
    try:
        from data.action_space import UnifiedSlotCodec, select_statistics_for_dataset
    finally:
        sys.path.pop(0)
    raw = (Path(checkpoint) / "action_stats.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != STATS_SHA:
        raise ValueError("Expected the released Versal-9B action statistics")
    stats = json.loads(raw)
    # Rebind the original source columns only. Recorded positions are ALREADY
    # at the TCP, so do not add the checkpoint's source-robot 13 cm offset.
    for slot in stats["slot_config"]["slots"]:
        if slot["name"].startswith("right_"):
            slot["proprio"]["key"] = "state"
            slot["action"]["key"] = "action"
            slot.pop("tcp_offset_eef_m", None)
    return UnifiedSlotCodec(**stats["slot_config"], statistics=select_statistics_for_dataset(stats, None))

class CaptureDone(Exception):pass

def extract(engine,codec,item,arr,seed):
    import torch
    m=engine.model
    t=item['t']
    data=codec.encode(dict(state=arr['state'],action=arr['action']),base_index=t,action_horizon=50,mask_padding_loss=True,
                 wrist_extrinsics={'right':item['wrist_extrinsic']})
    np.testing.assert_allclose(data['proprio'][:10],item['proprio'][:10],atol=1e-4)
    valid=min(50,len(arr['state'])-t)
    use=data['action_loss_mask'].astype(bool)
    assert np.array_equal(use[:valid],np.tile(right_arm_mask(),(valid,1))) and not use[valid:].any()
    target=torch.tensor(np.where(use,data['action'],0.),device=engine.device,dtype=torch.float32)
    native=m._forward_action_flow_upvla_vpp
    rng=torch.Generator(device=engine.device).manual_seed(seed)
    H=[];Y=[]
    def capture(*args,**kwargs):
        assert not args
        idx=kwargs['packed_action_token_indexes']
        def take(layer,inputs,output):
            H.append(inputs[0][idx][:valid].detach().float().cpu().numpy())
        h=m.llm2act.register_forward_hook(take)
        try:
            for noise_level in TIMES:
                noise=torch.randn(target.shape,device=target.device,generator=rng)
                inp=kwargs.copy()
                inp['x_t']=(noise_level*noise+(1-noise_level)*target).to(kwargs['x_t'].dtype)
                inp['timestep']=torch.full_like(kwargs['timestep'],noise_level)
                prediction=native(**inp).float()
                Y.append((noise-target-prediction)[:valid].detach().cpu().numpy())
        finally:h.remove()
        raise CaptureDone()
    with torch.no_grad(),patch.object(m,'_forward_action_flow_upvla_vpp',capture):
        try:infer(engine,item['first'],item,item['text'],seed,right_only=True)
        except CaptureDone:pass
    assert len(H)==len(Y)==len(TIMES)
    return np.concatenate(H),np.concatenate(Y)
def serve(folder,name):
    import torch
    from moving.infer import load
    from adapt.infer import tune
    wire=sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        engine=load(name)
        engine.model.requires_grad_(False).eval()
        w=engine.model.llm2act.weight
        base=w.detach().clone()
        codec=_codec(Path('checkpoints')/name)
        delta,rec=fit(name,base.float().cpu().numpy().T,np.flatnonzero(right_arm_mask()),
            lambda s,a,seed:extract(engine,codec,s,a,seed),folder)
        learned=(base.float()+torch.from_numpy(delta.T).to(w.device)).to(w.dtype)
        rec['changed_values']=int((learned!=base).sum().item());assert rec['changed_values']>0
        store(name,rec,folder)
        del delta,codec
        torch.cuda.empty_cache()
        selected=False;current=False
        print('ready',file=wire,flush=True)
        for line in sys.stdin:
            req=json.loads(line)
            if 'enable' in req:
                current=req['enable']
                with torch.inference_mode():w.copy_(learned if current else base)
                assert torch.equal(w,learned if current else base)
                print('ok',file=wire,flush=True);continue
            with np.load(folder/'views.npz',allow_pickle=False) as item:view=dict(item)
            if not selected:
                report=tune(engine,view,req['prompt'],req['seed'])
                (folder/'backend.json').write_text(json.dumps(report,allow_nan=False))
                selected=True
            out=infer(engine,view['first'],view,req['prompt'],req['seed'],right_only=True)
            np.savez(folder/'actions.npz',**out)
            print('ok',file=wire,flush=True)
if __name__=='__main__':serve(Path(sys.argv[1]),sys.argv[2])
