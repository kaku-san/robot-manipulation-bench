"""Single-example Versal-9B flow matching for action-only adapters.

Requires the pinned upstream baseline engine with the base network frozen
and in eval mode. The vision/text context never participates in backprop.
The conditional and text-free examples use the same sequence as deployment.
"""
import numpy as np
from PIL import Image
import torch


SHAPE = (50, 38)
RIGHT_GRIPPER = 9  # Zero-based, in Versal's compact 38-column action layout.


def check_gripper_weight(value):
    """Check before model loading as well as for callers using the loss directly."""
    weight = float(value)
    if not np.isfinite(weight) or weight <= 0:
        raise ValueError("Gripper weight must be positive and finite")
    return weight


@torch.no_grad()
def prefix(engine, first, view, instruction):
    """Prepare an immutable observation prefix. None means drop text for CFG."""
    from data.verse.wrist_calibration import encode_wrist_extrinsic_3_6d, parse_wrist_intrinsic_4d
    model, runner = engine.model, engine.inferencer
    if (engine.model_name != "versal9b" or model.training or engine.speed_info["mode"] != "baseline"
            or getattr(model, "_robot_fullgraph_wrappers", None)):
        raise ValueError("Use Versal-9B in eval mode with eager baseline inference.")
    head = Image.fromarray(view["head"])
    wrist = Image.fromarray(view["wrist"])
    # Match update_context_images_batch in the native Qwen3.5 action path.
    # Missing left wrist advances the rotary position without adding tokens.
    entries = [(im, "full") for im in (Image.fromarray(first), head, wrist, None)]
    with torch.autocast(engine.device.type, dtype=torch.bfloat16):
        ctx = runner.update_context_images_batch(entries, runner.init_gen_context(),
                                                 trailing_text=instruction)
        runner.set_action_conditions(
            ctx, intrinsic=engine.encode_intrinsic(view["intrinsic"], image_size=head.size),
            proprio=np.asarray(view["proprio"], dtype=np.float32),
            wrist_extrinsic={"right": encode_wrist_extrinsic_3_6d(
                np.asarray(view["wrist_extrinsic"], dtype=np.float32).reshape(4, 4))},
            wrist_intrinsic={"right": parse_wrist_intrinsic_4d(
                np.asarray(view["wrist_intrinsic"], dtype=np.float32).reshape(-1),
                image_size=wrist.size)})
        packed = model.prepare_action_latent_upvla_vpp(
            curr_kvlens=ctx["kv_lens"], curr_rope=ctx["ropes"], action_shapes=[SHAPE],
            new_token_ids=runner.new_token_ids, intrinsic_latent=[ctx["intrinsic_latent"]],
            wrist_extrinsic_latent=[ctx["wrist_extrinsic_latent"]],
            wrist_intrinsic_latent=[ctx["wrist_intrinsic_latent"]],
            proprio_latent=[ctx["proprio_latent"]])
    # Inference draws initial noise here. Training draws fresh noise per example.
    packed.pop("packed_action_init_noises")
    return dict(packed, past_key_values=ctx["past_key_values"])


class _ActionView:
    """Call the pinned decoder with autograd, leaving its inference methods intact."""
    def __init__(self, module):
        self._module = module

    def __getattr__(self, name):
        return getattr(self._module, name)

    def forward_inference(self, **kwargs):
        # The original query path forks the observation cache without updating it.
        return self._module.forward_inference.__wrapped__(self._module, **kwargs)


def velocity(engine, context, noisy_action, timestep):
    """One velocity evaluation, rather than the whole Euler sampling loop."""
    model = engine.model
    view = _ActionView(model)
    # Only two native methods wrap the differentiable action query in no_grad.
    # Use a local view to bypass these decorators without patching the model.
    view.language_model = _ActionView(model.language_model)
    query = model._forward_action_flow_upvla_vpp.__wrapped__
    with torch.autocast(engine.device.type, dtype=torch.bfloat16, cache_enabled=False):
        return query(view, x_t=noisy_action, timestep=timestep.expand(SHAPE[0]), **context)


def loss_from_prefix(engine, context, target, mask, *, gripper_weight=1.):
    """Resample a noise level and noise tensor for one normalized action window."""
    gripper_weight = check_gripper_weight(gripper_weight)
    target, mask = np.asarray(target, dtype=np.float32), np.asarray(mask)
    if (target.shape != SHAPE or mask.shape != SHAPE or not np.isfinite(target).all()
            or not np.isin(mask, [0, 1]).all() or not mask.any()):
        raise ValueError("Expected finite 50x38 targets and a nonempty binary mask.")
    active = torch.as_tensor(mask, dtype=torch.bool, device=engine.device)
    data = torch.as_tensor(target, dtype=torch.float32, device=engine.device)
    data = data.masked_fill(~active, 0.)
    sampler = engine.model.action_flow_sampler
    raw_t = sampler.sample_fm_time(bsz=1)
    t = sampler.process_timestep(raw_t, engine.model.timestep_shift).to(engine.device)
    noise = torch.randn_like(data)
    estimate = velocity(engine, context, (1 - t) * data + t * noise, t)
    # Versal learns velocity toward noise. Generation integrates in reverse.
    error = estimate.float() - (noise - data)
    if gripper_weight == 1.:
        return (error.square() * active).sum() / active.sum()
    # Scale the active right gripper only. Padded steps and absent arms stay masked.
    weights = active.float()
    weights[:, RIGHT_GRIPPER] *= gripper_weight
    return (error.square() * weights).sum() / weights.sum()


def loss(engine, first, view, instruction, target, mask):
    """One scalar loss. Pass instruction=None for a text-dropped example."""
    return loss_from_prefix(engine, prefix(engine, first, view, instruction), target, mask)
