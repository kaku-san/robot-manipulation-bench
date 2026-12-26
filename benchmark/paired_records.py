"""Bounded transfer and offline validation for one paired live LIBERO job."""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
import time
import zlib

from . import weights_log

ROOT = Path(__file__).resolve().parents[1] / "runs/versal/paired"
TAGS = {"solo": "V9_PAIRED_SOLO_V1", "astra": "V9_PAIRED_ASTRA_V1"}
CHECKS = (48, 88, 128, 168, 208)
LIMIT = 256 * 1024
HEX = re.compile(r"[0-9a-f]{64}")


def require(ok):
    if not ok:
        raise ValueError("Incomplete or inconsistent paired benchmark")


def emit(arm, report, commands):
    """Write one checksummed, arm-specific JSON envelope. No model imports."""
    require(arm in TAGS and set(commands) == {0, 1, 2})
    tag = TAGS[arm]
    raw = json.dumps(dict(arm=arm, report=report, commands=commands),
                     separators=(",", ":"), allow_nan=False).encode()
    require(len(raw) <= LIMIT)
    digest = hashlib.sha256(raw).hexdigest()
    packed = zlib.compress(raw)
    size = weights_log.CHUNK
    count = (len(packed) + size - 1) // size
    print(tag, "START", len(raw), len(packed), count, digest, flush=True)
    for i in range(count):
        block = base64.b64encode(packed[i*size:(i+1)*size]).decode("ascii")
        print(tag, "DATA", i, block, flush=True)
        time.sleep(1/30)
    print(tag, "END", digest, flush=True)


def _number(value):
    return type(value) in (float, int) and 0 <= value < math.inf


def _validate(arm, data, digest):
    """Check both complete and early-success trajectories against the review schedule."""
    require(isinstance(data, dict) and set(data) == {"arm", "report", "commands"} and data["arm"] == arm)
    report, commands = data["report"], data["commands"]
    supervised = arm == "astra"
    require(isinstance(report, dict) and set(report) == {
        "policy", "reviewer", "phase_cues", "chunk", "source_sha256", "reviews", "rows", "seconds", "calls"})
    require(report["policy"] == "live" and report["source_sha256"] == digest
            and report["phase_cues"] is supervised and report["chunk"] == 4
            and report["reviewer"] == ("gpt-6.3-astra" if supervised else "FOLLOW"))
    require(isinstance(commands, dict) and commands.keys() == {"0", "1", "2"})
    rows = report["rows"]
    require(isinstance(rows, list) and len(rows) == 3)
    checkpoints = CHECKS if supervised else ()
    expected_calls = 0
    for i, row in enumerate(rows):
        require(isinstance(row, dict) and set(row) == {
            "trial", "success", "steps", "decisions", "peak_rise_cm", "closest_gap_cm", "final_gap_cm"})
        n = row["steps"]
        require(type(row["trial"]) is int and row["trial"] == i and type(row["success"]) is bool)
        require(type(n) is int and 1 <= n <= 220 and (row["success"] or n == 220))
        expected_calls += (n + 3) // 4
        require(all(_number(row[k]) for k in ("peak_rise_cm", "closest_gap_cm", "final_gap_cm")))
        require(row["closest_gap_cm"] <= row["final_gap_cm"])
        trace = commands[str(i)]
        require(isinstance(trace, list) and len(trace) == n)
        for action in trace:
            require(isinstance(action, list) and len(action) == 7 and action[6] in (-1, 1)
                    and all(type(v) in (float, int) and -1 <= v <= 1 for v in action))
        decisions = row["decisions"]
        schedule = [s for s in checkpoints if s < n]
        require(isinstance(decisions, list) and len(decisions) == len(schedule))
        for d, step in zip(decisions, schedule):
            require(isinstance(d, dict) and set(d) == {"after_step", "grip", "phase"})
            require(type(d["after_step"]) is int and d["after_step"] == step)
            require(d["grip"] in ("FOLLOW", "LATCH", "CLOSE", "OPEN"))
            require(d["phase"] in ("TASK", "REACH", "GRASP", "CARRY", "PLACE", "RECOVER"))
    require(_number(report["seconds"]) and isinstance(report["calls"], list)
            and len(report["calls"]) == expected_calls and all(map(_number, report["calls"])))
    reviews = report["reviews"]
    schedule = [s for s in checkpoints if any(r["steps"] > s for r in rows)]
    require(isinstance(reviews, list) and len(reviews) == len(schedule))
    for review, step in zip(reviews, schedule):
        require(isinstance(review, dict) and set(review) == {"step", "ids", "image_sha256", "seconds"})
        require(type(review["step"]) is int and review["step"] == step and _number(review["seconds"]))
        require(isinstance(review["image_sha256"], str) and HEX.fullmatch(review["image_sha256"]))
        ids = review["ids"]
        require(ids == [i for i,r in enumerate(rows) if r["steps"] > step] and all(type(i) is int for i in ids))
    return report, commands


def _parse(lines):
    # The offline collector knows the training recipe. Keep its imports off the GPU worker.
    from .collect_tuned import verify_fit
    groups = {tag: set() for tag in (*TAGS.values(), weights_log.TAG)}
    records = {}
    for line in lines:
        for tag, blocks in groups.items():
            if tag in line:
                require(len(line) <= 4096)
                # Use the adapter transport's bounded decoder, including duplicate and checksum checks.
                blocks.add(weights_log.TAG + line.partition(tag)[2].strip("\r\n"))
                require(len(blocks) <= weights_log.MAX_BLOCKS + 2)
                break
        else:
            match = re.search(r"\b(ACTIVE_ADAPTER|FIT_JSON)\s+(.+)", line)
            if match:
                key, text = match.groups()
                require(len(text) <= 16384)
                value = json.loads(text) if key == "FIT_JSON" else text.strip()
                require(records.setdefault(key, value) == value)
    require(records.keys() == {"ACTIVE_ADAPTER", "FIT_JSON"})
    digest, fit = records["ACTIVE_ADAPTER"], records["FIT_JSON"]
    require(HEX.fullmatch(digest) and isinstance(fit, dict) and fit.get("sha256") == digest)
    require(fit.get("rotate_starts") is True and fit.get("gripper_weight") == 3.)
    verify_fit({k:v for k,v in fit.items() if k not in ("rotate_starts", "gripper_weight")})
    adapter = weights_log._verified(groups[weights_log.TAG])
    require(hashlib.sha256(adapter).hexdigest() == digest)
    out = [fit]
    for arm, tag in TAGS.items():
        raw = weights_log._verified(groups[tag])
        require(len(raw) <= LIMIT)
        out.extend(_validate(arm, json.loads(raw), digest))
    return tuple(out), adapter


def collect(lines):
    """Return (fit, solo_report, solo_commands, astra_report, astra_commands)."""
    return _parse(lines)[0]


def save(log, job_id):
    """Install the six verified files without replacing different data."""
    require(isinstance(job_id, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", job_id))
    with Path(log).open(encoding="utf-8", errors="replace") as stream:
        items, adapter = _parse(stream)
    names = ("fit", "solo-report", "solo-commands", "astra-report", "astra-commands")
    files = {"adapter.safetensors": adapter}
    for name, value in zip(names, items, strict=True):
        fmt = {"separators": (",", ":")} if name.endswith("commands") else {"indent": 2}
        files[name + ".json"] = (json.dumps(value, allow_nan=False, **fmt) + "\n").encode()
    dest = ROOT / job_id
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.is_symlink():
        raise FileExistsError("Unexpected result directory")
    with tempfile.TemporaryDirectory(dir=dest) as folder:
        for name, raw in files.items():
            target = dest / name
            if target.is_symlink() or (target.exists() and weights_log._read(target) != raw):
                raise FileExistsError("Conflicting result")
            staged = Path(folder) / name
            staged.write_bytes(raw)
            staged.chmod(0o600)
        for name in files:
            if not (dest / name).exists():
                os.link(Path(folder) / name, dest / name)
    return dest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("job_id")
    args = p.parse_args()
    try:
        folder = save(args.log, args.job_id)
    except (OSError, ValueError, TypeError, RecursionError):
        p.error("Could not verify both runs, weights and configuration or save without conflicts.")
    print("Verified paired benchmark in", folder)


if __name__ == "__main__":
    main()
