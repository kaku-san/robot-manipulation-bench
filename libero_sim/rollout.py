"""Put predicted actions back into LIBERO. Simulation only, one task, no robot."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / ".vendor" / "libero-lab"
if not (SIM / "assets/scenes/libero_tabletop_base_style.xml").is_file():
    raise SystemExit("Run libero_sim/assets.py first.")
sys.path.insert(0, str(ROOT))
os.environ.update(LIBERO_CONFIG_PATH=str(SIM / "config"), NUMBA_DISABLE_JIT="1",
                  MPLCONFIGDIR=str(SIM / "mpl"), HF_HUB_OFFLINE="1")
import cv2
import h5py
import numpy as np
from PIL import Image
import torch
import libero.libero as libero
libero._assets_path_cache = str(SIM / "assets")
from libero.libero.envs import OffScreenRenderEnv
from gripper import DATA, DATA_SHA, TASK, model_and_prompt, hf_hub_download
from head import command
from peft import PeftModel

OUT = ROOT / "runs" / "bowl"


def setup_model():
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model, processor, prompt, choices = model_and_prompt(device)
    adapter = PeftModel.from_pretrained(model, OUT / "adapter").eval()
    head = np.load(OUT / "head.npz")
    w, b = head["weights"], head["bias"]

    @torch.no_grad()
    def act(pair, use_lora):
        x = processor(text=[prompt], images=[pair], return_tensors="pt").to(device)
        vision = model.model.get_image_features(
            x.pixel_values, x.pixel_attention_mask, return_dict=True).pooler_output.reshape(1, 32, -1)
        action = command(vision.cpu().numpy(), w, b)[0]
        if use_lora:
            h = model.model(input_ids=x.input_ids, image_hidden_states=vision,
                            use_cache=False).last_hidden_state
            logits = h[:, -1] @ model.lm_head.weight.index_select(0, choices).T
            action[6] = 2 * logits.argmax(-1).item() - 1
        return action
    return act


def run(env, demo, i, policy, act):
    env.seed(3)
    env.env.reset()
    initial = demo["states"][0]
    if initial.shape != env.get_sim_state().shape:
        raise ValueError("Incompatible simulator state. Check simulator versions.")
    obs = env.set_init_state(initial)
    steps = demo["actions"][:]
    if env.check_success():
        raise ValueError("Task unexpectedly successful at reset.")
    video = cv2.VideoWriter(str(OUT / f"{i}-{policy}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
                            20, (768, 438))
    if not video.isOpened():
        raise RuntimeError("Could not create the video.")
    commands = []
    start = time.perf_counter()
    try:
        for t, recorded in enumerate(steps):
            imgs = [obs[k][::-1].copy() for k in ("agentview_image", "robot0_eye_in_hand_image")]
            if policy == "replay":
                action = recorded
            else:
                action = act([Image.fromarray(x) for x in imgs], policy == "hybrid")
                # Diagnostic runs give the robot one part of the correct answer.
                if policy == "given_arm":
                    action[:6] = recorded[:6]
                elif policy == "given_grip":
                    action[6] = recorded[6]
            if not (action.shape == (7,) and np.isfinite(action).all()):
                raise ValueError("Invalid robot command")
            commands.append(action.copy())
            frame = cv2.resize(np.hstack(imgs), (768, 384), interpolation=cv2.INTER_CUBIC)
            frame = cv2.copyMakeBorder(frame, 54, 0, 0, 0, cv2.BORDER_CONSTANT, value=(20, 46, 43))
            label = {"replay": "Recorded actions", "head": "Numeric head", "hybrid": "Numeric arm + LoRA grip",
                     "given_arm": "Recorded arm + learned grip", "given_grip": "Learned arm + recorded grip"}[policy]
            cv2.putText(frame, f"LIBERO   /   {label}    /   step {t+1}    /   " +
                        ("close" if action[6] > 0 else "open"), (18, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, .71, (253, 245, 223), 2, cv2.LINE_AA)
            video.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
            obs, _, done, _ = env.step(action)
            success = bool(env.check_success())
            if done or success:
                break
    finally:
        video.release()
    np.savetxt(OUT / f"{i}-{policy}.csv", commands, delimiter=",", fmt="%.6f")
    return dict(demo=i, policy=policy, steps=len(commands), success=success,
                close_steps=int(np.sum(np.stack(commands)[:, -1] > 0)),
                wall_seconds=round(time.perf_counter()-start, 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demos", nargs="+", type=int, default=[24, 8, 23])
    parser.add_argument("--policies", nargs="+", choices=["head", "hybrid", "replay", "given_arm", "given_grip"],
                        default=["replay", "head", "hybrid"])
    args = parser.parse_args()
    diagnostic = any(p.startswith("given_") for p in args.policies)
    report = "diagnostic.json" if diagnostic else "rollouts.json"
    OUT.mkdir(parents=True, exist_ok=True)
    path = hf_hub_download(DATA, f"libero_spatial/{TASK}_demo.hdf5", repo_type="dataset", revision=DATA_SHA)
    act = setup_model() if set(args.policies) != {"replay"} else None
    bddl = Path(libero.__file__).parent / "bddl_files" / "libero_spatial" / f"{TASK}.bddl"
    env = OffScreenRenderEnv(bddl_file_name=str(bddl), camera_heights=128, camera_widths=128)
    results = []
    try:
        with h5py.File(path, "r") as f:
            for i in args.demos:
                for policy in args.policies:
                    row = run(env, f[f"data/demo_{i}"], i, policy, act)
                    print(row, flush=True)
                    results.append(row)
                    (OUT / report).write_text(json.dumps(results, indent=2) + "\n")
    finally:
        env.close()


if __name__ == "__main__":
    main()
