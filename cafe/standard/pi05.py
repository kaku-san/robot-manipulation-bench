"""OpenPI π0.5-LIBERO in a separate process, using the upstream JAX policy.

The model settings and transforms follow the pinned PI config.py pi05_libero,
policy_config.py and examples/libero/main.py. This avoids installing the
training datasets, training loaders or a network policy server.
"""
from __future__ import annotations
import base64
import concurrent.futures
import contextlib
import json
import math
import os
from pathlib import Path
import sys
import time
import urllib.request

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".vendor" / "openpi"
CACHE = ROOT / ".vendor" / "pi05-assets"
RELEASE = CACHE / "openpi-assets/checkpoints/pi05_libero"
REV = "215abfb217dbac7d5f1273282331b9b1866c0479"
# Google Cloud object path, byte length, immutable object generation, CRC32C.
ASSETS = (
    ("openpi-assets/checkpoints/pi05_libero/assets/physical-intelligence/libero/norm_stats.json", 1914, "1757354341826612", "l595yA=="),
    ("openpi-assets/checkpoints/pi05_libero/params/_METADATA", 23493, "1757354341847223", "Pv6Rvg=="),
    ("openpi-assets/checkpoints/pi05_libero/params/_sharding", 17952, "1757354341829429", "LEfJOw=="),
    ("openpi-assets/checkpoints/pi05_libero/params/array_metadatas/process_0", 9062, "1757354341837422", "PlgOXQ=="),
    ("openpi-assets/checkpoints/pi05_libero/params/d/98a77a52a8eb845ae4830eb7fe983979", 42307, "1757354341898666", "SGdLxw=="),
    ("openpi-assets/checkpoints/pi05_libero/params/manifest.ocdbt", 120, "1757354341840925", "SGdLxw=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/0eaaecefaa9720d30a32cc56e65fd345", 2449323387, "1757354342041664", "RnXVZg=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/155391c1cbf93a1be16266de052e5b48", 2307885530, "1757354341926731", "Zdn1CA=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/2b6985f48e9da86f68627a7608c5bc25", 1077, "1757354341840735", "SGdLxw=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/475fab3ee8821662585a8cde3eb32e22", 2150232827, "1757354341938583", "yuEuTQ=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/6c54da5a6f62c20a09c0f3f8c3329e00", 1608436908, "1757354341906218", "gpmyhg=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/896bf93c5cf2e8ddd274a6ea0a2feec0", 2240080987, "1757354341915025", "4+0XtA=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/bc613ff288a162563e622d01bb60622a", 217, "1757354341886074", "SGdLxw=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/bda87d9791f23df771cd2d15293780cc", 2926522, "1757354341848154", "Ibt0iQ=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/d/efbb46173882cb35ed41ffe0c2db8a5e", 1680102856, "1757354341921326", "nhZ3lQ=="),
    ("openpi-assets/checkpoints/pi05_libero/params/ocdbt.process_0/manifest.ocdbt", 322, "1757354341843968", "SGdLxw=="),
    ("big_vision/paligemma_tokenizer.model", 4264023, "1711547605575873", "cKDEzw=="),
)


def fetch(asset):
    import google_crc32c
    key, size, generation, crc = asset
    target = CACHE / key
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    for attempt in range(4):
        try:
            url = "https://storage.googleapis.com/" + key + "?generation=" + generation
            checksum = google_crc32c.Checksum()
            if target.is_file() and target.stat().st_size == size:
                with target.open("rb") as f:
                    for chunk in iter(lambda: f.read(4 << 20), b""):
                        checksum.update(chunk)
                if base64.b64encode(checksum.digest()).decode() == crc:
                    return
            checksum = google_crc32c.Checksum()
            with urllib.request.urlopen(url, timeout=150) as src, part.open("wb") as out:
                for chunk in iter(lambda: src.read(4 << 20), b""):
                    out.write(chunk)
                    checksum.update(chunk)
            if part.stat().st_size != size or base64.b64encode(checksum.digest()).decode() != crc:
                raise OSError("Unexpected asset size or checksum for " + key)
            part.replace(target)
            print("PI05 verified", key, size, file=sys.stderr, flush=True)
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def configure():
    sys.path[:0] = [str(SOURCE / "src"), str(SOURCE / "packages/openpi-client/src")]
    os.environ["OPENPI_DATA_HOME"] = str(CACHE)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"


def build_transforms():
    from openpi import transforms as tr
    from openpi.models import pi0_config, tokenizer
    from openpi.policies import libero_policy
    from openpi.shared import normalize
    # PI's specific LIBERO config disables discrete state input and uses
    # quantile normalization. No extra absolute-to-delta transform is used.
    cfg = pi0_config.Pi0Config(pi05=True, action_horizon=10, discrete_state_input=False)
    stats = normalize.load(RELEASE / "assets/physical-intelligence/libero")
    inputs = [
        libero_policy.LiberoInputs(model_type=cfg.model_type),
        tr.Normalize(stats, use_quantiles=True),
        tr.ResizeImages(224, 224),
        tr.TokenizePrompt(tokenizer.PaligemmaTokenizer(cfg.max_token_len),
                          discrete_state_input=cfg.discrete_state_input),
        tr.PadStatesAndActions(cfg.action_dim),
    ]
    outputs = [tr.Unnormalize(stats, use_quantiles=True), libero_policy.LiberoOutputs()]
    return cfg, inputs, outputs


def prepare():
    from openpi.models import pi0
    from openpi.policies import policy
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(fetch, ASSETS))
    cfg, _, _ = build_transforms()
    print("PI05 prepared", REV, cfg.action_horizon, sum(a[1] for a in ASSETS), flush=True)


def observation(views, prompt):
    from openpi_client import image_tools

    def image(key):
        raw = views[key]
        if raw.dtype != np.uint8 or raw.shape != (256, 256, 3):
            raise ValueError("Expected a raw 256 x 256 RGB MuJoCo render")
        # PI's LIBERO camera convention rotates the OpenGL frame by 180 degrees.
        rotated = np.ascontiguousarray(raw[::-1, ::-1])
        return image_tools.convert_to_uint8(image_tools.resize_with_pad(rotated, 224, 224))

    q = np.asarray(views["robot0_eef_quat"], dtype=np.float64)
    if q.shape != (4,) or not np.isclose(np.linalg.norm(q), 1., atol=1e-4):
        raise ValueError("Expected normalized xyzw quaternion")
    w = float(np.clip(q[3], -1, 1))
    denom = math.sqrt(1 - w*w)
    rot = q[:3] * (2 * math.acos(w) / denom) if denom else np.zeros(3)
    state = np.concatenate((views["robot0_eef_pos"], rot, views["robot0_gripper_qpos"]))
    if state.shape != (8,) or not np.isfinite(state).all() or not isinstance(prompt, str):
        raise ValueError("Invalid LIBERO state or prompt")
    return {"observation/image": image("head"), "observation/wrist_image": image("wrist"),
            "observation/state": state, "prompt": prompt}


def serve(folder):
    import jax
    import jax.numpy as jnp
    from openpi.models import model
    from openpi.policies.policy import Policy
    if jax.default_backend() != "gpu":
        raise RuntimeError("Expected the CUDA policy worker")
    print("PI05 loading", REV, jax.devices(), file=sys.stderr, flush=True)
    cfg, inputs, outputs = build_transforms()
    params = model.restore_params(RELEASE / "params", dtype=jnp.bfloat16)
    policy = Policy(cfg.load(params), transforms=inputs, output_transforms=outputs)
    del params
    print("ready", flush=True)
    for line in sys.stdin:
        request = json.loads(line)
        with np.load(folder / "views.npz", allow_pickle=False) as views:
            obs = observation(views, request["prompt"])
        # Reset the real upstream policy's PRNG for deterministic paired trials.
        policy._rng = jax.random.key(int(request["seed"]))
        actions = np.asarray(policy.infer(obs)["actions"])
        if actions.shape != (10, 7) or not np.isfinite(actions).all():
            raise ValueError("Invalid π0.5 action chunk")
        # The policy outputs OSC deltas directly. Do not change gripper sign.
        np.save(folder / "actions.npy", actions, allow_pickle=False)
        print("ok", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected --prepare or a temporary query directory")
    configure()
    if sys.argv[1] == "--prepare":
        prepare()
    else:
        serve(Path(sys.argv[1]))
