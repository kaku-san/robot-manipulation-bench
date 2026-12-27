"""Run local Versal inference in a second Python environment on the same host."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = "LatentVerseTech/versal9b"
REV = "ddce17e3543c4ed3877619afc312e7bdc8b34474"
WEIGHTS = "3d50e95df4010e2c9b187ec509a17c74e4ba71726204ae38ed6e257285e2a570"
CHECKPOINT = ROOT / "checkpoints/versal9b"


def download(path, metadata_only=False):
    from huggingface_hub import snapshot_download
    names = ["action_stats.json", "config.json", "versal_config.json", "model.safetensors.sha256"]
    snapshot_download(MODEL, revision=REV, local_dir=path, token=False,
                      allow_patterns=names if metadata_only else None)
    if not metadata_only:
        verify(path)


def verify(path):
    path = Path(path)
    weights = path / "model.safetensors"
    if not weights.is_file() or weights.stat().st_size != 38095276920:
        raise FileNotFoundError("Expected the original 38.10 GB 9B weights. Run python -m benchmark.worker download first.")
    if json.loads((path / "versal_config.json").read_text())["model_name"] != "versal9b":
        raise ValueError("The selected release must be versal9b.")
    with weights.open("rb") as fh:
        digest = hashlib.sha256()
        for block in iter(lambda: fh.read(8 << 20), b""):
            digest.update(block)
    if digest.hexdigest() != WEIGHTS:
        raise ValueError("9B checkpoint differs from the pinned release.")


def load(path, device):
    import torch
    if device == "mps":
        if not torch.backends.mps.is_available() or torch.mps.recommended_max_memory() < 22e9:
            raise RuntimeError("Insufficient recommended Metal working set for this experimental port.")
    else:
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            raise RuntimeError("Use an NVIDIA GPU with BF16 support.")
    from .portable import import_engine
    Engine = import_engine()
    from inference.speed import configure
    from unittest.mock import patch
    # The public constructor forces CUDA graphs on GPUs. Non-FlashAttention
    # vision requires host reads. Use the upstream eager mode during init so
    # graph wrappers are never created or re-enabled by task_graph_scope.
    def eager(model, *, family, vae=None, mode=None):
        return configure(model, family=family, vae=vae, mode="baseline")
    verify(path)
    with patch("inference.loader.configure_speed", eager):
        engine = Engine(str(path), device=device, speed_mode="standard")
    if engine.speed_info["mode"] != "baseline":
        raise RuntimeError("Expected upstream baseline inference.")
    print("Loaded", engine.model_name, "on", device, engine.speed_info, flush=True)
    if engine.model_name != "versal9b" or engine.codec is None:
        raise ValueError("Missing the 9B action codec.")
    return engine


def right_arm_mask():
    """Match the active columns of one full step of the single-Panda training set."""
    mask = np.zeros(38, dtype=bool)
    mask[:10] = mask[20:29] = True
    return mask


def infer(engine, first, view, instruction, seed, *, right_only=False):
    from PIL import Image
    images = {"vit_0": Image.fromarray(first), "vit_1": Image.fromarray(view["head"]),
              "vit_2": Image.fromarray(view["wrist"])}
    mask = right_arm_mask() if right_only else None
    output = engine.predict_action(images=images, prompt=instruction, action_dim_mask=mask,
                                   intrinsic=view["intrinsic"], proprio=view["proprio"],
                                   wrist_intrinsic={"right": view["wrist_intrinsic"]},
                                   wrist_extrinsic={"right": view["wrist_extrinsic"]},
                                   seed=seed, num_timesteps=10, cfg_text_scale=4.0)
    chunk = output["actions_normalized"]
    if chunk.shape != (50, 38) or not np.isfinite(chunk).all():
        raise ValueError("Invalid action output.")
    if mask is not None and np.any(chunk[:, ~mask] != 0):
        raise ValueError("The engine did not constrain the inactive arm")
    right = engine.decode_action_chunk(chunk, proprio_camera=view["proprio"], branch="camera")["right"]
    return {k: right[k] for k in ("xyz_camera", "rotmat_camera", "gripper")}


def serve(folder, path, device, smoke=False, adapter_path=None, *, right_only=False):
    # Keep stdout reserved for the line protocol. No network listener or pickle.
    pipe = sys.stdout
    with contextlib.redirect_stdout(sys.stderr):
        if smoke:
            from .portable import tiny_engine
            engine = tiny_engine(device)
            from inference.loader import _build_codec
            engine.codec = _build_codec(path / "action_stats.json")
        else:
            engine = load(path, device)
        if adapter_path is not None:
            from . import adapter
            trained = adapter.attach(engine)
            sha = adapter.restore(trained, adapter_path)
            if not all(bool(m.b.detach().abs().max()) for m in trained.values()):
                raise ValueError("Adapter has an untrained projection")
            print("ACTIVE_ADAPTER", sha, flush=True)
        print("ready", file=pipe, flush=True)
        for line in sys.stdin:
            request = json.loads(line)
            with np.load(folder / "views.npz", allow_pickle=False) as data:
                result = infer(engine, data["first"], dict(data), request["prompt"], request["seed"],
                               right_only=right_only)
            np.savez(folder / "targets.npz", **result)
            print("ok", file=pipe, flush=True)


@contextlib.contextmanager
def session(python, checkpoint, device="cuda:0", *, smoke=False, adapter_path=None, right_only=False):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        cmd = [str(Path(python).absolute()), "-Bu", "-m", "benchmark.worker",
               "probe-worker" if smoke else "serve", "--folder", tmp, "--device", device,
               "--checkpoint", str(Path(checkpoint).absolute())]
        if adapter_path is not None:
            cmd += ["--adapter", str(Path(adapter_path).absolute())]
        if right_only:
            cmd += ["--right-only"]
        child_env = {**os.environ, "HF_HUB_OFFLINE": "1"}
        child_env.pop("OPENAI_API_KEY", None)
        proc = subprocess.Popen(cmd, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                text=True, env=child_env)
        def expect(key):
            while True:
                line = proc.stdout.readline()
                if not line:
                    raise RuntimeError("Policy worker stopped. Incomplete trials are excluded.")
                if line.strip() == key:
                    return
                print(line.rstrip(), file=sys.stderr)
        def query(first, view, instruction, seed):
            np.savez(folder / "views.npz", first=first, **view)
            proc.stdin.write(json.dumps({"prompt": instruction, "seed": seed}) + "\n")
            proc.stdin.flush()
            expect("ok")
            with np.load(folder / "targets.npz", allow_pickle=False) as f:
                return dict(f)
        try:
            expect("ready")
            yield query
        finally:
            proc.stdin.close()
            try:
                proc.wait(12)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait()
            proc.stdout.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["download", "metadata", "serve", "probe-worker", "probe"])
    p.add_argument("--device", choices=["mps", "cuda:0", "cpu"], default="cuda:0")
    p.add_argument("--checkpoint", type=Path, default=CHECKPOINT)
    p.add_argument("--folder", type=Path)
    p.add_argument("--input", type=Path)
    p.add_argument("--adapter", type=Path)
    p.add_argument("--right-only", action="store_true", help="Constrain unused left-arm channels")
    opts = p.parse_args()
    if opts.mode in {"download", "metadata"}:
        download(opts.checkpoint, opts.mode == "metadata")
    elif opts.mode == "probe":
        from .inkling import INSTRUCTION
        with session(sys.executable, opts.checkpoint, opts.device, smoke=True, right_only=opts.right_only) as query:
            with np.load(opts.input, allow_pickle=False) as f:
                right = query(f["head"], dict(f), INSTRUCTION, 42)
            for key, shape in {"xyz_camera": (50, 3), "rotmat_camera": (50, 3, 3), "gripper": (50,)}.items():
                if right[key].shape != shape or not np.isfinite(right[key]).all():
                    raise ValueError(f"Invalid decoded {key}.")
        print("Passed on real LIBERO camera input with tiny random weights. No Versal-9B score.")
    else:
        serve(opts.folder, opts.checkpoint, opts.device, opts.mode == "probe-worker", opts.adapter,
              right_only=opts.right_only)
