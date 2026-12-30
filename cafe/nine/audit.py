"""Regenerate or validate a paired study with the Python standard library alone."""

import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
P8 = HERE.parent / "eight/results"
ARMS = ("local", "skills", "student_pi", "student_9b", "student_16b")
FLAGS = (
    "grasp",
    "lift",
    "hold",
    "arrived",
    "release",
    "clear",
    "recontact",
    "placed",
    "tipped",
    "dropped",
    "clean12",
    "clean20",
    "strict",
)
FIELDS = (
    "index",
    "scene",
    "kind",
    "split",
    "arm",
    "initial",
    "image",
    "actions",
    "steps",
    *FLAGS,
    "spill",
    "max_tilt",
    "interventions",
    "events",
)
SUBSETS = ("new", "bottle", "coffee", "anchor", "old12", "old6")
FILES = (
    "fixtures.csv",
    "trials.csv",
    "summary.csv",
    "paired.csv",
    "phase8.csv",
    "audit.json",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(test, why):
    if not test:
        raise ValueError(why)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def encode(rows):
    import io

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def load(raw):
    inputs = json.loads((raw / "local/input.json").read_text())
    rows = []
    for arm in ARMS:
        path = raw / arm
        info = json.loads((path / "input.json").read_text())
        require(inputs["scenes"] == info["scenes"], "fixtures changed")
        for fname, sha in info["files"].items():
            base = (
                HERE
                if fname
                in ("fixtures.py", "run.py", "skills.py", "results/weights.json")
                else HERE.parent
            )
            require(digest(base / fname) == sha, "source changed during run " + fname)
        for i in range(118):
            r = json.loads((path / f"{i:03}.json").read_text())
            require(r["index"] == i and r["arm"] == arm, "wrong trial file")
            r["events"] = json.dumps(r["events"], sort_keys=True, separators=(",", ":"))
            rows.append({k: str(r[k]) for k in FIELDS})
    return [{k: str(v) for k, v in r.items()} for r in inputs["scenes"]], rows


def validate(fixtures, rows):
    require(
        len(fixtures) == 118 and len({s["id"] for s in fixtures}) == 118,
        "scene manifest",
    )
    require(len(rows) == 590, "incomplete trial matrix")
    fresh = [s for s in fixtures if s["split"] == "new"]
    require(len(fresh) == 100, "new split")
    require(len({(s["x"], s["y"]) for s in fresh}) == 100, "repeated new position")
    require(
        not {(s["x"], s["y"]) for s in fresh}
        & {(s["x"], s["y"]) for s in fixtures[:18]},
        "anchor overlap",
    )
    for kind in ("bottle", "coffee"):
        for sign in ("1", "-1"):
            require(
                sum(s["kind"] == kind and s["sign"] == sign for s in fresh) == 25,
                "unbalanced direction",
            )
    table = {}
    for r in rows:
        i = int(r["index"])
        key = (i, r["arm"])
        require(
            0 <= i < 118 and r["arm"] in ARMS and key not in table,
            "duplicate or unexpected trial",
        )
        c = fixtures[i]
        require(
            c["id"] == r["scene"]
            and c["kind"] == r["kind"]
            and c["split"] == r["split"],
            "mislabeled fixture",
        )
        require(
            0 < int(r["steps"]) <= 400 and 0 <= int(r["spill"]) <= 28, "invalid count"
        )
        require(all(r[k] in ("0", "1") for k in FLAGS), "bad flags")
        require(
            all(len(r[k]) == 64 for k in ("initial", "image", "actions")),
            "missing digest",
        )
        ev = json.loads(r["events"])
        if r["clear"] == "1":
            require(
                ev["place_requested"] < ev["release"] < ev["clearance_verified"],
                "release order",
            )
        require((r["clear"] == "1") == ("clearance_verified" in ev), "clear flag")
        clean = r["placed"] == "1" and all(
            int(r[k]) == 0 for k in ["spill", "tipped", "dropped"]
        )
        require(int(r["clean20"]) == clean, "incorrect clean landing")
        require(
            int(r["strict"]) == (clean and r["clear"] == "1" and r["recontact"] == "0"),
            "incorrect release",
        )
        require(
            not clean or (int(r["lift"]) and int(r["grasp"])), "landing without lift"
        )
        require(r["kind"] == "coffee" or not int(r["spill"]), "bottle contents")
        table[key] = r
    for i in range(118):
        for key in ["initial", "image"]:
            require(
                len({table[i, a][key] for a in ARMS}) == 1,
                "unmatched initial state " + str(i),
            )
        if fixtures[i]["kind"] == "bottle":
            require(
                len(
                    {
                        table[i, a]["actions"]
                        for a in ("skills", "student_pi", "student_16b")
                    }
                )
                == 1,
                "public fallback mismatch",
            )
    return table


def wilson(k, n):
    z = 1.96
    center = (k + z * z / 2) / (n + z * z)
    delta = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return round(100 * max(0, center - delta), 1), round(
        100 * min(1, center + delta), 1
    )


def exact(w, l):
    n = w + l
    return round(
        min(1.0, 2 * sum(math.comb(n, j) for j in range(min(w, l) + 1)) / (2**n)), 6
    )


def member(r, split):
    if split in ("bottle", "coffee"):
        return r["split"] == "new" and r["kind"] == split
    if split == "old12":
        return int(r["index"]) < 12
    if split == "old6":
        return 12 <= int(r["index"]) < 18
    return r["split"] == split


def summarize(table):
    summary, pairs = [], []
    for split in SUBSETS:
        ix = [i for i in range(118) if member(table[i, "local"], split)]
        n = len(ix)
        for arm in ARMS:
            rows = [table[i, arm] for i in ix]

            def count(key):
                return sum(int(r[key]) for r in rows)

            strict = count("strict")
            lo, hi = wilson(strict, n)
            times = [int(r["steps"]) / 20 for r in rows if int(r["strict"])]
            summary.append(
                dict(
                    split=split,
                    arm=arm,
                    n=n,
                    **{k: count(k) for k in FLAGS},
                    spill_runs=sum(int(r["spill"]) > 0 for r in rows),
                    beads_lost=count("spill"),
                    strict_pct=round(100 * strict / n, 2),
                    low95=lo,
                    high95=hi,
                    strict_median_s=round(statistics.median(times), 3) if times else "",
                    changed_paths=sum(
                        table[i, "local"]["actions"] != table[i, arm]["actions"]
                        for i in ix
                    ),
                )
            )
            if arm == "local":
                continue
            for metric in ["strict", "clean20"]:
                for ref in ["local"] if arm == "skills" else ["local", "skills"]:
                    change = [
                        int(table[i, arm][metric]) - int(table[i, ref][metric])
                        for i in ix
                    ]
                    w, l = change.count(1), change.count(-1)
                    pairs.append(
                        dict(
                            split=split,
                            arm=arm,
                            versus=ref,
                            metric=metric,
                            n=n,
                            gained=w,
                            lost=l,
                            unchanged=n - w - l,
                            difference_pp=round(100 * (w - l) / n, 2),
                            exact_p=exact(w, l),
                        )
                    )
    return summary, pairs


def integrity():
    lock = json.loads((OUT / "freeze.json").read_text())
    for name, h in lock.items():
        require(digest(HERE.parent / name) == h, "frozen input changed " + name)
    episodes = read(OUT / "episodes.csv")
    require(
        len(episodes) == 353
        and len({(r["source"], r["episode"]) for r in episodes}) == 353,
        "inventory",
    )
    require(sum(r["status"] == "used" for r in episodes) == 301, "training count")
    require(sum(r["split"] == "validation" for r in episodes) == 32, "split")
    require(
        all(r["split"] == "train" for r in episodes if r["status"] == "used"),
        "holdout in training",
    )
    teachers = read(OUT / "teachers.csv")
    matrix = {r["run_id"]: r for r in read(P8 / "matrix.csv")}
    expected = {
        k
        for k, r in matrix.items()
        if r["source"] == "P8"
        and r["train"] == r["strict"] == "1"
        and r["subset"] == "repeat"
    }
    require(
        len(teachers) == 23 and {t["source"] for t in teachers} == expected,
        "teacher mismatch",
    )
    for t in teachers:
        r = matrix[t["source"]]
        require(
            r["scene"] == t["scene"]
            and r["model"]
            == {
                "student_pi": "pi05",
                "student_9b": "versal9b",
                "student_16b": "versal16b",
            }[t["arm"]],
            "teacher label",
        )
    return {r["scene"]: r for r in matrix.values() if r["condition"] == "L"}


def generate(raw, destination=OUT):
    if raw:
        destination.mkdir(exist_ok=True, parents=True)
    data = load(raw) if raw else (read(OUT / "fixtures.csv"), read(OUT / "trials.csv"))
    fixtures, rows = data
    table = validate(fixtures, rows)
    prior = integrity()
    summary, pairs = summarize(table)
    ref = []
    for i in range(18):
        a = table[i, "local"]
        r = prior[a["scene"]]
        ref.append(
            dict(
                scene=r["scene"],
                prior_run=r["run_id"],
                prior_strict=r["strict"],
                mac_strict=a["strict"],
                prior_clean=r["clean20"],
                mac_clean=a["clean20"],
                prior_steps=r["steps"],
                mac_steps=a["steps"],
            )
        )
    audit = dict(
        trials=len(rows),
        new_trials=500,
        anchor_trials=90,
        unique_new_scenes=100,
        identical_initial_states=118,
        identical_initial_rgbd=118,
        phase8_strict_same=sum(x["prior_strict"] == x["mac_strict"] for x in ref),
        public_used=301,
        archived_used=23,
        cloud_jobs=0,
        paid_api_calls=0,
        wall_clock_deadline=False,
        simulated_horizon_seconds=20,
    )
    outputs = [encode(x) for x in (fixtures, rows, summary, pairs, ref)] + [
        json.dumps(audit, indent=2) + "\n"
    ]
    for name, text in zip(FILES, outputs):
        if raw:
            (destination / name).write_text(text)
        else:
            require((OUT / name).read_text() == text, "result mismatch " + name)
    print(
        "Verified", len(rows), "trials. 100 new and 18 reference scenes per controller."
    )
    for r in summary:
        if r["split"] == "new":
            print(
                r["arm"],
                "lift",
                r["lift"],
                "clean",
                r["clean20"],
                "verified",
                r["strict"],
                "spills",
                r["spill_runs"],
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--build", type=Path, help="Rebuild tables from this directory of raw runs"
    )
    p.add_argument(
        "--out",
        type=Path,
        default=HERE / ".reproduction/results",
        help="Write fresh results away from the published record",
    )
    args = p.parse_args()
    generate(args.build, args.out)
