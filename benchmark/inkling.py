"""Pinned Inkling-MuJoCo C1 reference results and actions for LIBERO Spatial task 0.

These are published results. Replaying saved actions checks simulator alignment,
not model inference. All trial keys refer to LIBERO's official initial states.
"""

import csv
import gzip
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

REPO = "kratikl/Inkling-MuJoCo"
REVISION = "26348aa682bbb4405d0c9ea7b0a214d162774ceb"
RUN = "run3_libero4_v1_ckpt8104_C1"
SUITE = "libero_spatial"
TASK_ID = 0
INSTRUCTION = "pick up the black bowl between the plate and the ramekin and place it on the plate"
LIMITS = {"libero_spatial": 220, "libero_object": 280, "libero_goal": 300, "libero_10": 520}
ROOT = Path(__file__).resolve().parents[1] / "runs" / "versal" / "inkling"
CSV = "evaluation/official/official_episodes.csv"
ACTIONS = f"evaluation/official/{RUN}/executed_actions.jsonl.gz"
HASHES = {
    CSV: "c8f9b5610e6662c5d7ebf39548615783085440d423c43143fd2fa9282608fdbd",
    ACTIONS: "91f20972d8cd2117808747f2e39e803756ec89af5b01b0530cc35a0191b3cdba",
}


def _file(name):
    path = ROOT / name
    if not path.exists():
        from huggingface_hub import hf_hub_download

        hf_hub_download(REPO, name, repo_type="dataset", revision=REVISION, token=False, local_dir=ROOT)
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected content in {path}. Check the pinned revision before use.")
    return path


@lru_cache(maxsize=1)
def reference():
    """Return all 2,000 published C1 results, excluding other runs and development starts."""
    rows = []
    seen = set()
    with _file(CSV).open(encoding="utf-8", newline="") as fp:
        for raw in csv.DictReader(fp):
            if raw["run"] != RUN:
                continue
            suite, task, trial = raw["suite"], int(raw["task_id"]), int(raw["trial"])
            key = suite, task, trial
            if key in seen or suite not in LIMITS or task not in range(10) or trial not in range(50):
                raise ValueError(f"Invalid trial key {key}")
            seen.add(key)
            if raw["success"] not in {"True", "False"} or not 1 <= int(raw["steps"]) <= LIMITS[suite]:
                raise ValueError(f"Invalid outcome for {key}")
            rows.append(dict(suite=suite, task_id=task, trial=trial, instruction=raw["instruction"],
                             success=raw["success"] == "True", steps=int(raw["steps"])))
    if len(rows) != 2000:
        raise ValueError("The official C1 table must have 4 suites × 10 tasks × 50 trials.")
    return rows


def bowl():
    """Index the 50 official bowl episodes by trial ID, independent of CSV order."""
    trials = {r["trial"]: r for r in reference() if r["suite"] == SUITE and r["task_id"] == TASK_ID}
    if any(r["instruction"] != INSTRUCTION for r in trials.values()):
        raise ValueError("Wrong LIBERO Spatial task mapping")
    return trials


@lru_cache(maxsize=1)
def _actions():
    expected = bowl()
    actions = {}
    with gzip.open(_file(ACTIONS), "rt", encoding="utf-8") as fp:
        for line in fp:
            row = json.loads(line)
            if row["suite"] != SUITE or row["task_id"] != TASK_ID:
                continue
            trial, trace = row["trial"], row["actions"]
            if trial in actions or len(trace) != expected[trial]["steps"] or len(trace) != row["steps"]:
                raise ValueError(f"Invalid trace length or duplicate trial {trial}")
            if any(len(a) != 7 or not all(math.isfinite(v) and abs(v) <= 1 for v in a) for a in trace):
                raise ValueError(f"Invalid control vector on trial {trial}")
            actions[trial] = trace
    if actions.keys() != expected.keys():
        raise ValueError("Incomplete official action traces")
    return actions


def replay(trial):
    """Seven already-decoded values per env.step, excluding the 10 settle steps."""
    if type(trial) is not int or trial not in range(50):
        raise ValueError("Use an official bowl trial from 0 to 49")
    return [a.copy() for a in _actions()[trial]]


def summary(rows):
    rows = list(rows)
    if not rows:
        raise ValueError("No completed trials to score")
    wins = sum(r["success"] for r in rows)
    return dict(successes=wins, trials=len(rows), percent=round(100 * wins / len(rows), 2))


def compare(trials: dict[int, bool]):
    """Score only matched official starts. Omit unrun trials, never count them as failures."""
    baseline = bowl()
    if not trials or any(type(k) is not int or k not in baseline or type(v) is not bool
                         for k, v in trials.items()):
        raise ValueError("Supply {official_bowl_trial: bool} for completed starts only")
    ids = sorted(trials)
    return dict(trial_ids=ids, inkling=summary(baseline[k] for k in ids),
                versal=summary({"success": trials[k]} for k in ids),
                both=sum(trials[k] and baseline[k]["success"] for k in ids),
                versal_only=sum(trials[k] and not baseline[k]["success"] for k in ids),
                inkling_only=sum(not trials[k] and baseline[k]["success"] for k in ids),
                neither=sum(not trials[k] and not baseline[k]["success"] for k in ids))


if __name__ == "__main__":
    rows = reference()
    task = bowl()
    print(json.dumps(dict(
        dataset=REPO, revision=REVISION, run=RUN, all=summary(rows),
        suites={s: summary(r for r in rows if r["suite"] == s) for s in LIMITS},
        spatial_task_0=summary(task.values()),
        task_0_failed_trials=sorted(t for t, r in task.items() if not r["success"]),
    ), indent=2))
