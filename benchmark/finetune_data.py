"""Bowl-only supervised examples using Inkling's published libero4_v1 split.

Preparation runs with the simulator Python, PyArrow, and pinned Versal source.
The training process uses only NumPy to read the resulting arrays. No benchmark
traces, rewards, test frames or task solutions are inputs to this module.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np

from . import inkling

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "runs/versal"
SOURCE = "physical-intelligence/libero"
REVISION = "a4336d589d589045d1c56423ffdf3b88a0e19b1f"
SPLIT_SHA = "d921113db13b7cb3ef92431d1053268e408c91b03c2c8e20b9981f816e6267ec"
STATS_SHA = "6977ebcfbf9f17660da323f285a98747ceede4b5c449d0de74f129e6a877a0ba"
COUNT = {"train": (41, 4109), "validation": (4, 378)}
CAL_KEYS = ("intrinsic", "wrist_intrinsic", "wrist_extrinsic")
ARRAYS = {"head": ((256, 256, 3), "uint8"), "wrist": ((256, 256, 3), "uint8"),
          "proprio": ((20,), "float32"), "actions": ((50, 38), "float32"),
          "mask": ((50, 38), "bool")}


def _download(repo, revision, dest, filename):
    path = dest / filename
    if not path.is_file():
        from huggingface_hub import hf_hub_download
        hf_hub_download(repo, filename, repo_type="dataset", revision=revision,
                        local_dir=dest, token=False)
    return path


def _split():
    path = _download(inkling.REPO, inkling.REVISION, BASE / "inkling", "splits/episodes.csv")
    if hashlib.sha256(path.read_bytes()).hexdigest() != SPLIT_SHA:
        raise ValueError("Inkling split file failed checksum")
    with path.open(newline="") as f:
        rows = [dict(episode=int(r["episode_index"]), length=int(r["length"]),
                     split=r["libero4_v1_split"]) for r in csv.DictReader(f)
                if r["suite"] == inkling.SUITE and int(r["task_id"]) == inkling.TASK_ID
                and r["instruction"] == inkling.INSTRUCTION]
    _check(rows)
    return rows


def _check(rows):
    if len(rows) != len({r["episode"] for r in rows}) or {r["split"] for r in rows} != set(COUNT):
        raise ValueError("Duplicate episodes or unknown split")
    for key, expected in COUNT.items():
        lengths = [r["length"] for r in rows if r["split"] == key]
        if (len(lengths), sum(lengths)) != expected:
            raise ValueError(f"Incomplete {key} demonstrations")


def _paths(rows):
    cache = BASE / "ft-data"
    def get(name):
        return _download(SOURCE, REVISION, cache, name)
    tasks = {r["task"]: r["task_index"] for r in map(json.loads, get("meta/tasks.jsonl").read_text().splitlines())}
    info = json.loads(get("meta/info.json").read_text())
    if tasks[inkling.INSTRUCTION] != 34 or info["fps"] != 10 or info["chunks_size"] != 1000:
        raise ValueError("Unexpected task metadata")
    files = [f"data/chunk-{i//1000:03d}/episode_{i:06d}.parquet" for i in (r["episode"] for r in rows)]
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(get, files))


def calibration():
    """Measure the fixed camera and grip mount without loading any test start."""
    from scipy.spatial.transform import Rotation
    from . import bowl, geometry
    env, _ = bowl.make_env()
    try:
        env.seed(0)
        obs = env.env.reset()
        view = bowl.cameras(env, obs)
        origin, basis, _ = geometry._camera(env.sim, "agentview")
        pos, tcp = geometry._tcp(env)
        flange = Rotation.from_quat(obs["robot0_eef_quat"]).as_matrix()
        limits = np.asarray(env.robots[0].controller.output_max)
        # The position sensor is at the grip site, but the reported rotation
        # is the flange (90 degrees about Z away from that site on this Panda).
        np.testing.assert_allclose(pos, obs["robot0_eef_pos"], atol=1e-6)
        np.testing.assert_allclose(limits, [.05]*3 + [.5]*3)
        return dict(origin=origin.copy(), basis=basis, flange_tcp=flange.T @ tcp,
                    limits=limits.copy(), **{k: view[k] for k in CAL_KEYS})
    finally:
        env.close()


def pose_columns(state, controls, cal):
    """Convert one demonstration into absolute current and commanded TCP poses.

    LIBERO state is XYZ, flange rotation vector, two finger positions. OSC
    targets are per-step deltas from each measured pose in world axes. Keep
    adjacent control samples as recorded (the source nominally labels them
    10 Hz). No interpolation or invented commands. Evaluation uses one target
    per 20 Hz simulator step, as in the original Versal pilot.
    """
    from scipy.spatial.transform import Rotation
    if (state.shape != (len(controls), 8) or controls.shape != (len(state), 7)
            or not np.isfinite(state).all() or not np.isfinite(controls).all()
            or np.max(np.abs(controls)) > 1 or not np.all(np.abs(controls[:, 6]) == 1)):
        raise ValueError("Unexpected LIBERO state or action")
    basis = cal["basis"]
    pos = (state[:, :3] - cal["origin"]) @ basis
    rot = Rotation.from_rotvec(state[:, 3:6]).as_matrix() @ cal["flange_tcp"]
    opening = np.clip((state[:, 6] - state[:, 7]) / .08, 0., 1.)
    delta = controls[:, :6] * cal["limits"]
    cmd_pos = pos + delta[:, :3] @ basis
    cmd_rot = Rotation.from_rotvec(delta[:, 3:6]).as_matrix() @ rot
    def pack(xyz, rotation, grip):
        matrices = (basis.T @ rotation).reshape(len(state), 9)
        return np.column_stack((xyz, matrices, grip)).astype(np.float32)
    return {"state": pack(pos, rot, opening), "action": pack(cmd_pos, cmd_rot, controls[:, 6] < 0)}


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


def _images(column):
    from PIL import Image
    # PI stores raw OpenGL renders rotated 180°. Our inference bridge flips
    # raw rows only. Reverse the stored columns of BOTH cameras to match it.
    for item in column:
        with Image.open(BytesIO(item.as_py()["bytes"])) as im:
            if im.size != (256, 256) or im.mode != "RGB":
                raise ValueError("Expected a 256 x 256 RGB camera")
            yield np.asarray(im)[:, ::-1]


def _episode(path, row, cal, codec, arrays):
    import pyarrow.parquet as pq
    tab = pq.ParquetFile(path).read()
    n = row["length"]
    if (len(tab) != n or not np.all(tab["episode_index"].to_numpy() == row["episode"])
            or not np.all(tab["task_index"].to_numpy() == 34)
            or not np.array_equal(tab["frame_index"].to_numpy(), np.arange(n))):
        raise ValueError(f"Wrong task, episode, or frame order in {path.name}")
    frame = pose_columns(np.array(tab["state"].to_pylist()), np.array(tab["actions"].to_pylist()), cal)
    for t, (head, wrist) in enumerate(zip(_images(tab["image"]), _images(tab["wrist_image"]), strict=True)):
        out = codec.encode(frame, base_index=t, action_horizon=50, mask_padding_loss=True,
                           wrist_extrinsics={"right": cal["wrist_extrinsic"]})
        action, mask = out["action"], out["action_loss_mask"].astype(bool)
        expected = np.zeros((50, 38), bool)
        expected[:n-t, :10] = True
        expected[:n-t, 20:29] = True
        if not np.array_equal(mask, expected) or not np.isfinite(action).all():
            raise ValueError("Invalid active arm, padding, or action")
        i = row["offset"] + t
        arrays["head"][i], arrays["wrist"][i] = head, wrist
        arrays["proprio"][i], arrays["actions"][i], arrays["mask"][i] = out["proprio"], action, mask


def prepare(output, checkpoint):
    rows = _split()
    print("Fetching 41 training and 4 validation episodes", flush=True)
    files = _paths(rows)
    cal, codec = calibration(), _codec(checkpoint)
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "manifest.json"
    if manifest.exists():
        raise FileExistsError(f"Prepared data already exists at {output}. Use a new output path.")
    size = sum(r["length"] for r in rows)
    arrays = {key: np.lib.format.open_memmap(output / f"{key}.npy", mode="w+", dtype=dtype,
                                           shape=(size, *shape)) for key, (shape, dtype) in ARRAYS.items()}
    offset = 0
    for j, (row, path) in enumerate(zip(rows, files, strict=True), 1):
        row["offset"] = offset
        _episode(path, row, cal, codec, arrays)
        offset += row["length"]
        if j % 5 == 0:
            print(f"Encoded {j}/{len(rows)} episodes, {offset} frame pairs", flush=True)
    for a in arrays.values():
        a.flush()
    info = dict(source=SOURCE, revision=REVISION, split_revision=inkling.REVISION,
                split_sha256=SPLIT_SHA, stats_sha256=STATS_SHA, episodes=rows,
                calibration={k: v.tolist() for k, v in cal.items()})
    manifest.write_text(json.dumps(info, indent=2) + "\n")


class Dataset:
    """Read-only prepared samples. Stride selects starts, never subsamples targets."""
    def __init__(self, root, split="train", stride=1):
        if split not in COUNT or type(stride) is not int or stride < 1:
            raise ValueError("Choose train or validation and a positive integer stride")
        root = Path(root)
        info = json.loads((root / "manifest.json").read_text())
        rows = info["episodes"]
        _check(rows)
        if info["revision"] != REVISION or info["split_sha256"] != SPLIT_SHA or info["stats_sha256"] != STATS_SHA:
            raise ValueError("Prepared data does not match the pinned pilot")
        self.index = [(r["episode"], r["offset"], t) for r in rows if r["split"] == split
                      for t in range(0, r["length"], stride)]
        self.split = split
        self.stride = stride
        self.lengths = {r["episode"]: r["length"] for r in rows if r["split"] == split}
        self.start_shift = 0
        self.arrays = {k: np.load(root / f"{k}.npy", mmap_mode="r", allow_pickle=False) for k in ARRAYS}
        self.cal = {k: np.array(info["calibration"][k], dtype=np.float32) for k in CAL_KEYS}

    def rotate_starts(self, pass_index):
        """Cycle each stride-sized block without crossing a demonstration boundary."""
        if self.split != "train" or type(pass_index) is not int or pass_index < 0:
            raise ValueError("Rotate training windows only, with a zero-based pass index")
        self.start_shift = pass_index % self.stride

    def __len__(self):
        return len(self.index)

    def window(self, i):
        episode, start, t = self.index[i]
        width = min(self.stride, self.lengths[episode] - t)
        return episode, start, t + self.start_shift % width

    def __getitem__(self, i):
        episode, start, t = self.window(i)
        return dict(episode=episode, frame=t, first=self.arrays["head"][start].copy(),
                    **{k: v[start+t].copy() for k, v in self.arrays.items()}, **self.cal)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["prepare"])
    p.add_argument("--output", type=Path, default=BASE / "finetune")
    p.add_argument("--checkpoint", type=Path, default=BASE / "metadata")
    args = p.parse_args()
    prepare(args.output, args.checkpoint)
