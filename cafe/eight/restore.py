"""Restore a saved Phase 8 final-layer delta to its original checkpoint, once.
The caller supplies the pinned base model and the directory with private .npy files.
No remote downloads and no GPU jobs.
"""
import hashlib,json
import numpy as np
from pathlib import Path
from .schedule import GROUPS

def load_delta(folder,lane):
    p=Path(folder)
    if lane not in GROUPS:raise ValueError(lane)
    r=json.loads((p/(lane+'-training.json')).read_text())
    raw=p/(lane+'-delta.npy')
    if hashlib.sha256(raw.read_bytes()).hexdigest()!=r['delta_sha256']:raise ValueError('Unexpected update hash')
    d=np.load(raw,allow_pickle=False)
    if list(d.shape)!=r['shape'] or d.dtype!=np.float32 or not np.isfinite(d).all():raise ValueError('Invalid update')
    if np.flatnonzero(np.any(d!=0,axis=0)).tolist()!=r['columns']:raise ValueError('Wrong action dimensions')
    if r['model']!=GROUPS[lane]:raise ValueError('Wrong model')
    return d

def apply_versal(engine,folder):
    """Use with a fresh engine from moving.infer.load before compiling the decoder."""
    import torch
    lane={'versal9b':'N','versal16b':'X'}[engine.model_name]
    d=load_delta(folder,lane)
    w=engine.model.llm2act.weight
    if w.shape!=d.T.shape:raise ValueError('Wrong projection shape')
    with torch.inference_mode():
        w.copy_((w.float()+torch.from_numpy(d.T).to(w.device)).to(w.dtype))

def apply_pi05(net,folder):
    """Use before wrapping a pristine pi05_libero net in the OpenPI policy."""
    import jax.numpy as jnp
    d=load_delta(folder,'P')
    w=net.action_out_proj.kernel
    if w.value.shape!=d.shape:raise ValueError('Wrong projection shape')
    w.value=(w.value.astype(jnp.float32)+jnp.asarray(d)).astype(w.value.dtype)
