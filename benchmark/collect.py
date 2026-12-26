"""Extract a complete 9B bowl pilot from a local Hugging Face Jobs text log."""
import argparse
import json
import math
from pathlib import Path
import re

from . import inkling
from .bowl import PINS
from .worker import REV

RESULTS = Path(__file__).resolve().parents[1] / "results"
HEADER = dict(source="versal9b", suite=inkling.SUITE, task=inkling.TASK_ID,
              instruction=inkling.INSTRUCTION, steps_max=220, simulator=PINS,
              reference_revision=inkling.REVISION, requested=[0, 1, 2],
              device="cuda:0", checkpoint_revision=REV, chunk=8, cfg=4,
              denoising_steps=10, seed=42, speed="baseline")
REFERENCE_STEPS = (76, 74, 78)


def require(condition):
    if not condition:
        raise ValueError("Missing, conflicting or invalid Versal-9B pilot data")


def duration(value):
    return type(value) in (int, float) and 0 <= value < math.inf


def collect(lines):
    """Ignore setup logs and the Inkling replay. Validate before writing anything."""
    report = None
    blocks = {}
    for line in lines:
        match = re.search(r"\b(PILOT_ACTIONS|BENCHMARK_JSON)\s+(.+)", line)
        if not match:
            continue
        kind, payload = match.groups()
        require(len(payload) <= 16_384)
        if kind == "BENCHMARK_JSON":
            record = json.loads(payload)
            require(isinstance(record, dict))
            if record.get("source") == "inkling_trace_replay":
                continue
            require(report is None or report == record)
            report = record
        else:
            trial, offset, body = payload.split(maxsplit=2)
            key = int(trial), int(offset)
            require(key[0] in range(3) and key[1] in range(0, 220, 8))
            block = json.loads(body)
            require(key not in blocks or blocks[key] == block)
            blocks[key] = block

    require(report is not None)
    require({k: v for k, v in report.items() if k not in ("rows", "paired_results")} == HEADER)
    rows = report.get("rows")
    require(isinstance(rows, list) and len(rows) == 3)
    actions = {}
    for trial, row in enumerate(rows):
        require(isinstance(row, dict) and set(row) == {
            "trial", "success", "steps", "seconds", "reference_success", "reference_steps", "policy_seconds"})
        n = row["steps"]
        require(type(row["trial"]) is int and row["trial"] == trial)
        require(type(n) is int and 1 <= n <= 220 and type(row["success"]) is bool)
        require(row["success"] or n == 220)
        require(row["reference_success"] is True and row["reference_steps"] == REFERENCE_STEPS[trial])
        timings = row["policy_seconds"]
        require(duration(row["seconds"]) and isinstance(timings, list)
                and len(timings) == (n+7)//8 and all(map(duration, timings)))
        trace = actions[str(trial)] = []
        for offset in range(0, n, 8):
            block = blocks.pop((trial, offset), None)
            require(isinstance(block, list) and len(block) == min(8, n-offset))
            for action in block:
                require(isinstance(action, list) and len(action) == 7 and action[-1] in (-1, 1))
                require(all(type(x) in (int, float) and -1 <= x <= 1 for x in action))
            trace.extend(block)
    require(not blocks)
    wins = inkling.summary(rows)
    # All three published reference trials succeeded. This check is entirely offline.
    require(report.get("paired_results") == dict(
        trial_ids=[0, 1, 2], inkling=dict(successes=3, trials=3, percent=100.0),
        versal=wins, both=wins["successes"], versal_only=0, inkling_only=3-wins["successes"], neither=0))
    return report, actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8", errors="replace") as stream:
            report, actions = collect(stream)
    except (ValueError, RecursionError, OSError):
        parser.error("Cannot verify a complete three-start pilot. No results written.")
    (RESULTS / "versal-actions.json").write_text(json.dumps(actions, separators=(",", ":")) + "\n")
    (RESULTS / "versal-pilot.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Verified 3 trials and", sum(map(len, actions.values())), "simulator commands.")


if __name__ == "__main__":
    main()
