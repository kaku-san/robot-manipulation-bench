"""Validate a completed Versal bowl LoRA job from saved text logs, offline."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from . import collect, weights_log
from .collect import duration, require

ROOT = Path(__file__).resolve().parents[1]
# Freeze the launch settings independently of future training code changes.
FIT = dict(revision=collect.REV, schema="versal9b-act-down4-output-r16-a32-v1",
           trainable=344672, seed=712, lr=4e-4, rank=16, batch=8, stride=8,
           train_windows=531, val_windows=49, text_dropout=0.1)


def verify_fit(fit):
    require(isinstance(fit, dict) and fit.keys() == FIT.keys() | {
        "epochs", "initial_val", "stop", "selected", "sha256", "restored_val", "peak_gib", "elapsed"})
    require(all(fit[k] == v for k, v in FIT.items()))
    require(all(duration(fit[k]) for k in ("initial_val", "restored_val", "peak_gib", "elapsed")))
    epochs = fit["epochs"]
    require(isinstance(epochs, list) and 1 <= len(epochs) <= 8)
    require(fit["stop"] in ("planned_passes", "evaluation_reserve", "validation_patience"))
    best, last, stale = float("inf"), 0, 0
    for i, epoch in enumerate(epochs, 1):
        require(isinstance(epoch, dict) and epoch.keys() == {
            "epoch", "updates", "seen", "train", "val", "elapsed"})
        require(all(type(epoch[k]) is int for k in ("epoch", "updates", "seen")))
        require(epoch["epoch"] == i and stale < 2)
        require(all(duration(epoch[k]) for k in ("train", "val", "elapsed")))
        require(last <= epoch["elapsed"] <= fit["elapsed"])
        last = epoch["elapsed"]
        # 531 windows = 66 full batches + 3 examples. A deadline can cut
        # the final pass short only between complete optimizer steps.
        updates = epoch["updates"] - (i - 1) * 67
        require(1 <= updates <= 67)
        require(updates == 67 or (i == len(epochs) and fit["stop"] == "evaluation_reserve"))
        require(epoch["seen"] == (i - 1) * 531 + min(531, updates * 8))
        if epoch["val"] < best:
            best, selected, stale = epoch["val"], i, 0
        else:
            stale += 1
    require(type(fit["selected"]) is int and fit["selected"] == selected)
    if fit["stop"] == "planned_passes":
        require(len(epochs) == 8 and stale < 2)
    elif fit["stop"] == "validation_patience":
        require(stale == 2)


def parse(lines):
    """Check the adapter identity, then reuse the original three-start validator."""
    records = {}
    def normalized():
        for line in lines:
            match = re.search(r"\b(ACTIVE_ADAPTER|FIT_JSON|BENCHMARK_JSON)\s+(.+)", line)
            if not match:
                yield line
                continue
            key, payload = match.groups()
            require(len(payload) <= 16384)
            if key == "ACTIVE_ADAPTER":
                value = payload.strip()
                require(re.fullmatch("[0-9a-f]{64}", value))
            else:
                value = json.loads(payload)
                require(isinstance(value, dict))
                if key == "BENCHMARK_JSON":
                    if value.get("source") == "inkling_trace_replay":
                        continue
                    require(value.get("source") == "versal9b_lora")
                    base = dict(value, source="versal9b")
                    require("adapter_sha256" in base)
                    del base["adapter_sha256"]
                    yield "BENCHMARK_JSON " + json.dumps(base)
            require(records.setdefault(key, value) == value)

    _, actions = collect.collect(normalized())
    require(records.keys() == {"ACTIVE_ADAPTER", "FIT_JSON", "BENCHMARK_JSON"})
    fit, report = records["FIT_JSON"], records["BENCHMARK_JSON"]
    verify_fit(fit)
    require(fit["sha256"] == records["ACTIVE_ADAPTER"] == report["adapter_sha256"])
    return fit, report, actions


def save(log, *, scores_only=False):
    with Path(log).open(encoding="utf-8", errors="replace") as stream:
        fit, report, actions = parse(stream)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            stage = Path(tmp)
            outputs = {}
            if not scores_only:
                stream.seek(0)
                adapter = stage / "adapter.safetensors"
                require(weights_log.recover(stream, adapter) == fit["sha256"])
                outputs[adapter] = ROOT / "runs/versal/trained" / adapter.name
            for name, value in (("fit", fit), ("actions", actions), ("pilot", report)):
                path = stage / f"tuned-{name}.json"
                fmt = {"separators": (",", ":")} if name == "actions" else {"indent": 2}
                path.write_text(json.dumps(value, allow_nan=False, **fmt) + "\n")
                outputs[path] = ROOT / "results" / path.name
            # Verify every existing artifact before installing any new file.
            for src, dst in outputs.items():
                if dst.is_symlink() or (dst.exists() and dst.read_bytes() != src.read_bytes()):
                    raise FileExistsError("Conflicting prior artifact")
            for src, dst in outputs.items():
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists():
                    os.link(src, dst)
    return fit["sha256"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", type=Path)
    p.add_argument("--scores-only", action="store_true",
                   help="Keep verified scores, controls and fit report without recovering weights")
    args = p.parse_args()
    try:
        digest = save(args.log, scores_only=args.scores_only)
    except FileExistsError:
        p.error("Conflicting local artifact. Nothing overwritten.")
    except (ValueError, RecursionError, OSError):
        p.error("Cannot verify the tuned pilot. If only weight blocks are missing, use --scores-only.")
    if args.scores_only:
        print("WARNING: scores only. Adapter weights were not recovered or verified.", file=sys.stderr)
    print("Verified three tuned trials, fit record and active adapter SHA-256", digest)


if __name__ == "__main__":
    main()
