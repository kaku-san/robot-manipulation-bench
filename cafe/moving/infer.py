"""A single GPU policy subprocess. The simulator never blocks on a prediction."""
import contextlib, json, sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

def packed(q,k,v,cu_seqlens_q,cu_seqlens_k,max_seqlen_q=None,max_seqlen_k=None,causal=False,**kwargs):
    import torch
    # No padded tokens cross examples. Match FlashAttention's bottom-right causal alignment.
    iq,ik=cu_seqlens_q.tolist(),cu_seqlens_k.tolist()
    results=[]
    for a,b,c,d in zip(iq,iq[1:],ik,ik[1:]):
        Q,K,V=[x.transpose(0,1)[None] for x in (q[a:b],k[c:d],v[c:d])]
        mask=None
        if causal:
            mask=torch.arange(d-c,device=q.device)[None,:] <= torch.arange(b-a,device=q.device)[:,None]+(d-c)-(b-a)
        y=torch.nn.functional.scaled_dot_product_attention(Q,K,V,attn_mask=mask,enable_gqa=Q.size(1)!=K.size(1))
        results.append(y[0].transpose(0,1))
    return torch.cat(results,dim=0)

def load(name):
    from benchmark.portable import import_engine
    Engine=import_engine()
    from inference.speed import configure
    def eager(model,*,family,vae=None,mode=None):
        return configure(model,family=family,vae=vae,mode="baseline")
    if name=="versal16b":
        from modeling.bagelvla import siglip_navit,qwen2_navit
        siglip_navit.flash_attn_varlen_func=packed
        qwen2_navit.flash_attn_varlen_func=packed
    with patch("inference.loader.configure_speed",eager):
        m=Engine(str(Path("checkpoints",name).resolve()),device="cuda:0",speed_mode="standard")
    assert m.model_name==name and m.codec is not None
    return m

def serve(folder,name):
    from benchmark.worker import infer
    wire=sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        engine=load(name)
        print("ready",file=wire,flush=True)
        for line in sys.stdin:
            req=json.loads(line)
            if req.get("tune"):
                from benchmark import adapter
                assert name=="versal9b"
                addon=adapter.attach(engine)
                adapter.restore(addon,Path("series/adapter.safetensors"))
            else:
                with np.load(folder/"views.npz",allow_pickle=False) as view:
                    out=infer(engine,view["first"],view,req["prompt"],req["seed"],right_only=True)
                np.savez(folder/"actions.npz",**out)
            print("ok",file=wire,flush=True)

if __name__=="__main__":serve(Path(sys.argv[1]),sys.argv[2])
