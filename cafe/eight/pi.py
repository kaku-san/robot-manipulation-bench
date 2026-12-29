"""π0.5-LIBERO. Fine-tune the seven active output columns in the native action expert."""
from pathlib import Path
import contextlib,json,sys
import numpy as np
from standard import pi05
from .head import fit,store,TIMES
def run(folder,wire):
    pi05.configure()
    import jax,jax.numpy as jnp
    import flax.nnx as nnx
    from openpi.models import model as om,pi0
    from openpi import transforms
    from openpi.policies.policy import Policy
    assert jax.default_backend()=='gpu'
    cfg,ip,op=pi05.build_transforms()
    pre=transforms.compose(ip)
    m=cfg.load(om.restore_params(pi05.RELEASE/'params',dtype=jnp.bfloat16))
    g,params=nnx.split(m)
    @jax.jit
    def features(weights,data,key):
        net=nnx.merge(g,weights)
        obs=om.preprocess_observation(None,om.Observation.from_dict(data),train=False)
        actions=data['actions']
        noise=jax.random.normal(key,(len(TIMES),)+actions.shape[1:])
        t=jnp.array(TIMES,dtype=jnp.float32)
        noisy=t[:,None,None]*noise+(1.-t[:,None,None])*actions
        prefix,pm,pa=net.embed_prefix(obs)
        # Keep the batch size constant and reuse the observation for each noise level.
        def at_time(x,u):
            suffix,sm,sa,cond=net.embed_suffix(obs,x[None],u[None])
            mask=jnp.concatenate([pm,sm],axis=1)
            attn=pi0.make_attn_mask(mask,jnp.concatenate([pa,sa],axis=0))
            (_,out),_=net.PaliGemma.llm([prefix,suffix],mask=attn,positions=jnp.cumsum(mask,axis=1)-1,adarms_cond=[None,cond])
            h=out[:,-net.action_horizon:]
            return h[0].astype(jnp.float32),net.action_out_proj(h)[0].astype(jnp.float32)
        h,y=jax.vmap(at_time)(noisy,t)
        return h,noise-actions-y
    def extract(x,arr,seed):
        view=dict(x,head=x['head'][::-1],wrist=x['wrist'][::-1])
        data=pi05.observation(view,x['text'])
        data['actions']=arr['osc'][x['t']:x['t']+10].copy()
        data=jax.tree.map(lambda v:jnp.asarray(v)[None],pre(data))
        h,y=features(params,data,jax.random.key(seed))
        return np.asarray(h).reshape(-1,h.shape[-1]),np.asarray(y).reshape(-1,y.shape[-1])
    w=m.action_out_proj.kernel
    orig=w.value
    delta,rec=fit('pi05',np.asarray(orig,dtype=np.float32),list(range(7)),extract,folder)
    tuned=(orig.astype(jnp.float32)+jnp.asarray(delta)).astype(orig.dtype)
    rec['changed_values']=int(jnp.sum(tuned!=orig));assert rec['changed_values']>0
    store('pi05',rec,folder)
    # NNX policy creation snapshots parameters. Wrap the two versions independently.
    versions=[]
    for kernel in [orig,tuned]:
        net=nnx.merge(g,params)
        net.action_out_proj.kernel.value=kernel
        versions.append(Policy(net,transforms=ip,output_transforms=op))
    current=0
    print('ready',file=wire,flush=True)
    for line in sys.stdin:
        req=json.loads(line)
        if 'enable' in req:current=int(req['enable'])
        else:
            with np.load(folder/'views.npz',allow_pickle=False) as views:
                obs=pi05.observation(views,req['prompt'])
            policy=versions[current];policy._rng=jax.random.key(int(req['seed']))
            out=np.asarray(policy.infer(obs)['actions'])
            assert out.shape==(10,7) and np.isfinite(out).all()
            np.save(folder/'actions.npy',out,allow_pickle=False)
        print('ok',file=wire,flush=True)
if __name__=='__main__':
    wire=sys.stdout
    with contextlib.redirect_stdout(sys.stderr):run(Path(sys.argv[1]),wire)
