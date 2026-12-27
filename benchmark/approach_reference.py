"""Verify gripper labels and the alternative Inkling decoder using public records."""
import csv
import gzip
import hashlib
import json

import numpy as np

from . import approach, finetune_data as ft, inkling


RUN2 = "run2_libero4_v1_ckpt8104"
FILE = f"evaluation/official/{RUN2}/executed_actions.jsonl.gz"
SHA = "4b2560113035440f1ab999a15189cbacef12f2fa7351893d57685483c13fa384"


def median_decoder():
    # C1 is one line per episode. Run 2 instead stores each *proposed* chunk.
    # Include only the prefix that the simulator actually received.
    path = ft._download(inkling.REPO, inkling.REVISION, inkling.ROOT, FILE)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected run 2 checksum")
    with inkling._file(inkling.CSV).open(newline="") as f:
        rows = {int(r["trial"]): r for r in csv.DictReader(f) if r["run"] == RUN2
                and r["suite"] == inkling.SUITE and int(r["task_id"]) == inkling.TASK_ID}
    if set(rows) != set(range(50)):
        raise ValueError("Missing run 2 trials")
    traces = {i: [] for i in range(50)}
    with gzip.open(path, "rt") as f:
        for line in f:
            r = json.loads(line)
            if r["suite"] != inkling.SUITE or r["task_id"] != inkling.TASK_ID:
                continue
            trace = traces[r["trial"]]
            n = r["executed"]
            if r["env_step"] != len(trace) or not 1 <= n <= 4 or n > len(r["actions"]):
                raise ValueError("Missing or overlapping applied controls")
            trace.extend(r["actions"][:n])
    for i, trace in traces.items():
        if len(trace) != int(rows[i]["steps"]) or rows[i]["instruction"] != inkling.INSTRUCTION:
            raise ValueError("Run 2 command mismatch")
    return dict(sha256=SHA, run=RUN2, successes=sum(r["success"] == "True" for r in rows.values()),
                first_close=[approach.first_close(traces[i]) for i in range(50)],
                last_steps=[int(rows[i]["steps"]) for i in range(3)],
                profile=approach.command_profile(list(traces.values()), 4))


def training():
    import pyarrow.parquet as pq
    from scipy.spatial.transform import Rotation
    from .portable import import_engine

    # Decode real labels using the pinned inference codec. No model or GPU is loaded.
    cls = import_engine()
    from inference.loader import _build_codec
    engine = cls.__new__(cls)
    engine.codec = _build_codec(ft.BASE / "metadata/action_stats.json")
    data = ft.Dataset(ft.BASE / "finetune")
    info = json.loads((ft.BASE / "finetune/manifest.json").read_text())
    cal = info["calibration"]
    origin, basis, mount = [np.array(cal[k]) for k in ("origin", "basis", "flange_tcp")]
    limits = np.asarray(cal["limits"])
    controls, dz = [], []
    count, grip_errors, worst = 0, 0, 0.
    for episode in info["episodes"]:
        if episode["split"] != "train":
            continue
        i, off, n = (episode[k] for k in ("episode", "offset", "length"))
        path = ft.BASE / "ft-data/data" / f"chunk-{i//1000:03d}/episode_{i:06d}.parquet"
        tab = pq.ParquetFile(path).read(columns=["state", "actions"])
        states = np.array(tab["state"].to_pylist())
        moves = np.array(tab["actions"].to_pylist())
        if len(moves) != n:
            raise ValueError("Unexpected demonstration length")
        controls.append(moves)
        dz.append(float(100 * (states[32, 2] - states[0, 2])))
        current = Rotation.from_rotvec(states[:, 3:6]).as_matrix() @ mount
        for t in range(n):
            k = min(50, n-t)
            target = engine.decode_action_chunk(
                data.arrays["actions"][off+t], data.arrays["proprio"][off+t],
                branch="camera")["right"]
            world = origin + target["xyz_camera"][:k] @ basis.T
            xyz = (world - states[t:t+k, :3]) / limits[:3]
            dr = basis @ target["rotmat_camera"][:k] @ current[t:t+k].transpose(0, 2, 1)
            angles = Rotation.from_matrix(dr).as_rotvec() / limits[3:]
            grip = 1 - 2 * target["gripper"][:k]
            err = np.abs(np.column_stack((xyz, angles)) - moves[t:t+k, :6])
            if not np.isfinite(err).all():
                raise ValueError("Non-finite target error")
            worst = max(worst, float(err.max()))
            grip_errors += int(np.count_nonzero(grip != moves[t:t+k, 6]))
            count += k
    if worst > 5e-6 or grip_errors or len(controls) != 41:
        raise ValueError("Training labels disagree with source actions")
    return dict(profile=approach.command_profile(controls, 4), starting_frames=len(data),
                mean_hand_z_change_cm_at_32=round(float(np.mean(dz)), 2),
                min_hand_z_change_cm_at_32=round(min(dz), 2),
                max_hand_z_change_cm_at_32=round(max(dz), 2),
                first_close=[approach.first_close(a) for a in controls],
                overlapping_targets_checked=count, grip_errors=grip_errors,
                max_normalized_arm_error=worst)


if __name__ == "__main__":
    folder = approach.OUT / "approach"
    folder.mkdir(exist_ok=True)
    results = {"inkling_run2": median_decoder(), "training": training()}
    (folder / "reference.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    print(results)
