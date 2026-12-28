"""Small, task-specific visual imitation control for the café comparison.

One fixed camera, a known item class and 240 aligned control ticks. Only the
initial RGB frame, time and current hand pose are available to the controller.
Each class has its own coefficients. It cannot recognize a task, choose a new
destination, recover from a slip, or reason about the weight or contents.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

cv2.setNumThreads(1)
ROOT = Path(__file__).resolve().parent / "skill-check"
ITEMS = ("bottle", "coffee")
COUNT = {"train": 12, "validation": 2, "test": 3}
HORIZON = 240


def centroid(rgb, item):
    """Segment the bottle by green paint or the cup by contrast with tan.

    The features are an RGB silhouette's mean column and row in pixels. There
    is no object coordinate, segmentation ID, depth, or camera calibration.
    """
    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[-1] != 3:
        raise ValueError("Expected an RGB photograph")
    r, g, b = rgb.astype(np.int16).transpose(2, 0, 1)
    if item == "bottle":
        mask = (g - r > 10) & (g - b > 6)
    elif item == "coffee":
        tan = (r - g > 24) & (g - b > 24) & (r - b > 74)
        mask = ~tan
    else:
        raise ValueError(item)
    count, _, stats, centers = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    height, width = mask.shape
    candidates = []
    for k in range(1, count):
        x, y, w, h, size = stats[k]
        if 0 < x and 0 < y and x+w < width and y+h < height and size >= 70:
            candidates.append((int(size), k))
    if not candidates:
        raise RuntimeError(f"Cannot see the {item} in the initial image")
    return centers[max(candidates)[1]].copy()


def fit(records):
    """Fit an affine map per tick. Pool orientation and grip across examples."""
    pixels = np.stack([d["pixel"] for d in records])
    xyz = np.stack([d["xyz"] for d in records])
    center = pixels.mean(axis=0)
    design = np.column_stack([np.ones(len(pixels)), pixels-center])
    coeff, _, rank, _ = np.linalg.lstsq(design, xyz.reshape(len(xyz), -1), rcond=None)
    if rank != 3:
        raise ValueError("Need variation along both image axes")
    rotations = np.mean([d["rotation"] for d in records], axis=0)
    targets = Rotation.from_matrix(rotations).as_matrix()
    commands = np.stack([d["controls"] for d in records])
    grip = np.where(commands[:, :, 6].mean(axis=0) > 0., 1., -1.)
    limits = records[0]["limits"]
    if not all(np.array_equal(d["limits"], limits) for d in records):
        raise ValueError("Controller mismatch")
    return dict(center=center, coeff=coeff.reshape(3, HORIZON, 3), rotations=targets,
                grip=grip, limits=limits)


class Skill:
    """Instance inputs are restricted to the fit, one RGB view and item label."""
    def __init__(self, weights, rgb, item):
        self.pixel = centroid(rgb, item)
        feature = np.r_[1., self.pixel - weights["center"]]
        self.xyz = np.einsum("i,itj->tj", feature, weights["coeff"])
        self.rotations = weights["rotations"]
        self.grip = weights["grip"]
        self.limits = weights["limits"]

    def action(self, tick, position, orientation):
        error = self.xyz[tick] - position
        turn = Rotation.from_matrix(self.rotations[tick] @ orientation.T).as_rotvec()
        return np.r_[np.clip(np.r_[error, turn] / self.limits, -1., 1.), self.grip[tick]]


def head(scene):
    return scene.sim.render(camera_name="agentview", height=256, width=256)[::-1].copy()


def demonstrate(case):
    """Only this training-data generator has access to the privileged teacher."""
    from lessons import open_scene, teacher
    from benchmark.geometry import _tcp
    item, index = case
    with closing(open_scene(item, "train", index, render=True)) as scene:
        pixel = centroid(head(scene), item)
        limits = np.array(scene.robots[0].controller.output_max, dtype=float)
        xyz, rotation = [], []

        def capture(t, obs, a):
            p, r = _tcp(scene)
            delta = a[:6] * limits
            xyz.append(p + delta[:3])
            rotation.append(Rotation.from_rotvec(delta[3:]).as_matrix() @ r)

        controls = teacher(scene, item, capture=capture)
        print("Clean training demonstration", item, index, pixel.round(2), flush=True)
        return dict(pixel=pixel, xyz=np.asarray(xyz), rotation=np.asarray(rotation),
                    controls=controls, limits=limits, score=scene.teacher_score,
                    item=item, index=index)


def trial(case):
    from lessons import open_scene
    from benchmark.geometry import _tcp
    from cafe import Score
    item, split, index, weights = case
    bank = "train" if split == "validation" else "test"
    with closing(open_scene(item, bank, index, render=True)) as scene:
        # Only the driver and scorer have simulator handles. The controller
        # never receives a scene, a score, a trial index or a teacher trace.
        policy = Skill(weights, head(scene), item)
        score = Score(scene)
        controls = []
        for t in range(HORIZON):
            action = policy.action(t, *_tcp(scene))
            controls.append(action)
            scene.step(action)
            score.check(t + 1, action)
            if score.stable >= 10 or score.dropped:
                break
        result = score.result()
        print("Trial", item, split, index, result, flush=True)
        return dict(item=item, split=split, bank=bank, index=index, pixel=policy.pixel,
                    score=result, controls=np.asarray(controls))


def membership(split):
    start = COUNT["train"] if split == "validation" else 0
    return [(item, i) for i in range(start, start+COUNT[split]) for item in ITEMS]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(name, data):
    (ROOT/name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def record(row):
    split = row.get("split", "train")
    name = f"{split}-{row['item']}-{row['index']}.npy"
    np.save(ROOT/name, row["controls"], allow_pickle=False)
    return dict(item=row["item"], bank=row.get("bank", "train"), index=row["index"],
                centroid_px=row["pixel"].tolist(), score=row["score"], commands=name)


def train(pool):
    if (ROOT/"coefficients.npz").exists():
        raise FileExistsError("Frozen fit already exists")
    demos = list(pool.map(demonstrate, membership("train")))
    models = {item:fit([d for d in demos if d["item"] == item]) for item in ITEMS}
    params = {f"{k}_{key}":v for k,m in models.items() for key,v in m.items()}
    np.savez(ROOT/"coefficients.npz", **params)
    save_json("fit.json", dict(
        method="Per-class linear regression per tick from initial RGB silhouette centroid to demonstrated hand targets. Mean orientation and majority gripper schedule.",
        observations=["initial front RGB", "item label", "tick", "measured hand pose"],
        limits="Fixed cameras and colors, known object class, fixed clock. No force feedback, replanning or failure recovery.",
        sha256=digest(ROOT/"coefficients.npz"), source_sha256=digest(Path(__file__)),
        training=[record(d) for d in demos], validation=membership("validation"),
        test=membership("test")))


def evaluate(pool, split):
    manifest = json.loads((ROOT/"fit.json").read_text())
    frozen = ROOT/"coefficients.npz"
    if digest(frozen) != manifest["sha256"] or digest(Path(__file__)) != manifest["source_sha256"]:
        raise ValueError("Fit or code changed after training")
    if split == "test" and not (ROOT/"validation.json").exists():
        raise RuntimeError("Run validation before the one-shot held-out evaluation")
    if (ROOT/f"{split}.json").exists():
        raise FileExistsError(f"{split} was already evaluated")
    with np.load(frozen, allow_pickle=False) as file:
        weights = {item:{key[len(item)+1:]:file[key] for key in file if key.startswith(item+"_")}
                   for item in ITEMS}
    cases = [(item, split, i, weights[item]) for item, i in manifest[split]]
    trials = [record(row) for row in pool.map(trial, cases)]
    save_json(f"{split}.json", dict(
        split=split, sha256=manifest["sha256"], source_sha256=manifest["source_sha256"],
        successes=sum(row["score"]["clean"] for row in trials),
        total=len(trials), trials=trials))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("train", "validation", "test", "all"))
    args = ap.parse_args()
    ROOT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=3, mp_context=mp.get_context("spawn")) as pool:
        if args.stage in ("all", "train"):
            train(pool)
        for split in ("validation", "test"):
            if args.stage in ("all", split):
                evaluate(pool, split)


if __name__ == "__main__":
    main()
