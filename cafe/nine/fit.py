"""Fit compact, inspectable skills on public hand motion and optional archived teachers.

No camera weights, language model, optimizer states or paid services are needed.
"""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from .fetch import CACHE, HERE, PICK_FILE, verify, sources

OUT = HERE / "results"
P8 = HERE.parent / "eight/results"
TEACHERS = {"student_pi": "P", "student_9b": "N", "student_16b": "X"}
GRID = np.arange(0.05, 1.0, 0.10)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def features(pos, start, stop):
    """All positions in mm. Extract only the first closed segment per public record."""
    xy = pos[start : stop + 1, :2]
    if start < 2 or len(xy) < 8:
        return None
    axis = xy[-1] - xy[0]
    total = float(np.linalg.norm(axis))
    if total < 60:
        return None
    progress = (xy[:-1] - xy[0]) @ axis / total**2
    speed = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    peak = float(np.percentile(speed, 90))
    if peak < 0.1 or not np.isfinite(pos).all():
        return None
    curve = []
    for f in GRID:
        # Smooth the speed across nearby fractions of a journey, one vote per episode.
        mask = np.abs(progress - f) <= 0.055
        if not mask.any():
            mask = np.abs(progress - f) == np.min(np.abs(progress - f))
        curve.append(float(np.clip(np.median(speed[mask]) / peak, 0.0, 1.0)))
    return dict(
        close_mm=float(np.linalg.norm(pos[start, :2] - pos[start - 2, :2])),
        release_mm=float(np.linalg.norm(xy[-1] - xy[-3])),
        curve=curve,
    )


def public_records():
    pick = pq.read_table(
        CACHE / PICK_FILE,
        columns=["observation.state", "action", "frame_index", "episode_index"],
    )
    ids = pick["episode_index"].to_numpy()
    frames = pick["frame_index"].to_numpy()
    pos = np.array(pick["observation.state"].to_pylist())[:, :3] * 1000
    grasp = np.array(pick["action"].to_pylist())[:, -1] > 0
    for r in read(HERE / "index.csv"):
        if r["source"] == "pick" and r["group"] == "bottle":
            mask = ids == int(r["episode_index"])
            assert np.array_equal(frames[mask], np.arange(int(r["frames"])))
            yield (
                "pick",
                r["episode_index"],
                "bottle",
                r["split"],
                pos[mask],
                grasp[mask],
            )
    for suite, _, _, path in sources():
        if suite == "pick" or not path.endswith(".parquet"):
            continue
        t = pq.read_table(
            CACHE / path,
            columns=["observation.state", "action", "frame_index", "episode_index"],
        )
        idx = Path(path).stem.split("_")[-1]
        assert np.all(t["episode_index"].to_numpy() == int(idx))
        assert np.array_equal(t["frame_index"].to_numpy(), np.arange(len(t)))
        x = np.asarray(t["observation.state"].to_pylist())[:, :3] * 1000
        a = np.asarray(t["action"].to_pylist())[:, -1]
        assert np.all(np.isin(a, [-1, 1]))
        yield (
            suite,
            idx,
            "bottle" if suite == "libero_goal" else "coffee",
            "train",
            x,
            a > 0,
        )


def extract():
    inventory, examples, pick = [], [], []
    for source, key, kind, split, pos, closed in public_records():
        rec = dict(
            source=source,
            episode=key,
            object=kind,
            split=split,
            frames=len(pos),
            status="",
        )
        inventory.append(rec)
        if not closed.any():
            rec["status"] = "no_close"
            continue
        a = int(np.flatnonzero(closed)[0])
        if not (~closed[a:]).any():
            rec["status"] = "no_open"
            continue
        b = a + int(np.flatnonzero(~closed[a:])[0])
        if source == "pick":
            pick.append((key, split, pos[a : b + 1]))
        if split == "validation":
            rec["status"] = "held_out"
            continue
        f = features(pos, a, b)
        rec["status"] = "used" if f else "incomplete_or_short"
        if f:
            examples.append(dict(source=source, kind=kind, **f))
    return inventory, examples, pick


def fixed_tray(pick):
    """Independent timing diagnostic only. Its fixed world coordinates are never deployed."""
    train = [p for _, s, p in pick if s == "train"]
    center = np.median([p[-1] for p in train], axis=0)

    def arrive(p):
        return next(i for i, v in enumerate(p) if np.linalg.norm(v - center) <= 30)

    lag = int(round(float(np.median([len(p) - 1 - arrive(p) for p in train]))))
    timer = int(round(float(np.median([len(p) - 1 for p in train]))))
    return [
        dict(
            episode=k,
            timer_ms=50 * abs(timer - len(p) + 1),
            entry_ms=50 * abs(arrive(p) + lag - len(p) + 1),
        )
        for k, s, p in pick
        if s == "validation"
    ]


def teacher_records():
    """No Phase 8 new scenes, local-only trials or Phase 9 outcomes enter training."""
    hashes = json.loads((P8 / "hashes.json").read_text())
    rows = read(P8 / "matrix.csv")
    for name, lane in TEACHERS.items():
        with zipfile.ZipFile(P8 / (lane + ".zip")) as z:
            for r in rows:
                if not (
                    r["source"] == "P8"
                    and r["subset"] == "repeat"
                    and r["train"] == "1"
                    and r["strict"] == "1"
                    and r["run"][0] == lane
                ):
                    continue
                path = "runs/%02d.npz" % int(r["run"][1:])
                blob = z.read(path)
                if hashlib.sha256(blob).hexdigest() != hashes[lane + "/" + path]:
                    raise ValueError("Unexpected archival trace")
                with np.load(io.BytesIO(blob), allow_pickle=False) as data:
                    p = data["aux"][:, -3:]
                    m = data["mode"]
                    stop = int(np.flatnonzero(m == "release")[-1])
                    start = int(
                        np.flatnonzero((m == "close") & (np.arange(len(m)) < stop))[-1]
                    )
                    stop = int(
                        np.flatnonzero((m == "release") & (np.arange(len(m)) > start))[
                            0
                        ]
                    )
                    f = features(p, start, stop)
                    if not f:
                        raise ValueError(r["run"])
                    yield dict(
                        arm=name,
                        source=r["run_id"],
                        scene=r["scene"],
                        astra=r["astra"],
                        kind="coffee" if r["kind"] == "cup" else "bottle",
                        **f,
                    )


def estimate(examples):
    return {
        k: np.median([e[k] for e in examples], axis=0)
        for k in ["curve", "close_mm", "release_mm"]
    }


def fit(examples, teachers):
    weights = {}
    for name in ["skills", *TEACHERS]:
        weights[name] = {}
        for kind in ["bottle", "coffee"]:
            subset = [e for e in examples if e["kind"] == kind]
            # Equal source weight for static and moving demonstrations of the bottle.
            medians = [
                estimate([e for e in subset if e["source"] == s])
                for s in sorted({e["source"] for e in subset})
            ]
            v = estimate(medians)
            matched = [e for e in teachers if e["kind"] == kind and e["arm"] == name]
            if matched:
                # Shrink a small sample of teacher demonstrations towards public skills.
                alpha = len(matched) / (len(matched) + 4.0)
                teacher = estimate(matched)
                v = {k: v[k] * (1 - alpha) + teacher[k] * alpha for k in v}
            weights[name][kind] = dict(
                public=len(subset),
                teacher=len(matched),
                curve=np.round(v["curve"], 6).tolist(),
                close_mm=round(float(v["close_mm"]), 6),
                release_mm=round(float(v["release_mm"]), 6),
            )
    return weights


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--archives",
        action="store_true",
        help="Re-extract teaching features from the three public Phase 8 ZIP archives",
    )
    args = p.parse_args()
    verify()
    inventory, examples, pick = extract()
    packed = HERE / "teacher_features.json"
    if args.archives:
        teachers = list(teacher_records())
        if json.loads(packed.read_text()) != teachers:
            raise ValueError("Features differ from Phase 8 recording extracts")
    else:
        teachers = json.loads(packed.read_text())
    assert len(inventory) == 353 and len(pick) == 128
    OUT.mkdir(exist_ok=True)
    write(OUT / "episodes.csv", inventory)
    write(OUT / "timing.csv", fixed_tray(pick))
    write(
        OUT / "teachers.csv",
        [
            {
                k: v
                for k, v in row.items()
                if k not in ("curve", "close_mm", "release_mm")
            }
            for row in teachers
        ],
    )
    weights = fit(examples, teachers)
    (OUT / "weights.json").write_text(
        json.dumps(weights, indent=2, allow_nan=False) + "\n"
    )
    print("Public samples used", len(examples), "archived examples", len(teachers))
    for name, spec in weights.items():
        print(name, spec)


if __name__ == "__main__":
    main()
