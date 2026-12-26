"""One bounded 9B fit, two matched live evaluations and five optional visual reviews."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from . import bowl, supervise, worker, weights_log
from .live_bridge import Bridge
from .paired_records import emit

TRIALS = (0, 1, 2)
CHUNK = 4
MODEL = "gpt-6.3-astra"
GPU = Path(".vendor/port-venv/bin/python")
WEIGHTS = bowl.OUT / "trained/adapter.safetensors"


def evaluate(arm, link, query, digest, folder):
    if arm not in ("solo", "astra"):
        raise ValueError("Expected solo or astra")
    supervised = arm == "astra"
    folder.mkdir(exist_ok=False, parents=True)
    calls, reviews = [], []
    def ask(*args):
        t = time.monotonic()
        targets = query(*args)
        calls.append(round(time.monotonic() - t, 5))
        return targets

    with ExitStack() as stack:
        states = []
        for i in TRIALS:
            env, starts = bowl.make_env()
            stack.callback(env.close)
            states.append(supervise.Scene(i, env, starts[i], None))
        t0 = time.monotonic()
        for step in (*supervise.CHECKS, supervise.LIMIT):
            for r in states:
                if r.done:
                    continue
                link.set_status(f"{arm} trial {r.idx}, advancing to step {step}")
                r.advance(step, ask, CHUNK)
            active = [r for r in states if not r.done]
            print("PAIRED_PROGRESS", arm, step, len(calls), "calls", len(active), "active", flush=True)
            if step == supervise.LIMIT or not active:
                break
            if supervised:
                ids = [r.idx for r in active]
                path = supervise.sheet(active, step, folder)
                link.set_status(f"Awaiting visual review after step {step}")
                start = time.monotonic()
                choices = supervise.validate(link.review(path, step, ids), ids)
                reviews.append(dict(step=step, ids=ids,
                                    image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                    seconds=round(time.monotonic()-start, 3)))
                for r in active:
                    r.decide(step, choices[str(r.idx)], phase_cues=True)
                print("PAIRED_REVIEW", step, json.dumps(choices), flush=True)
        if any(not r.done and len(r.actions) != supervise.LIMIT for r in states):
            raise RuntimeError("Incomplete experiment")
        report = dict(policy="live", reviewer=MODEL if supervised else "FOLLOW", phase_cues=supervised,
                      chunk=CHUNK, source_sha256=digest, calls=calls, reviews=reviews,
                      rows=[r.result() for r in states], seconds=round(time.monotonic()-t0, 3))
        commands = {r.idx: r.actions for r in states}
        return report, commands


def main():
    start = int(sys.argv[1])
    # Keep the interpreter that runs the training separate from LIBERO.
    with Bridge() as link:
        link.set_status("Training new adapter on 41 demonstrations")
        print("PAIRED_READY", flush=True)
        subprocess.run([str(GPU), "-u", "-m", "benchmark.fit", "--rotate-starts",
                        "--gripper-weight", "3", "--deadline", str(start + 42*60)], check=True)
        fit = json.loads(WEIGHTS.with_name("fit.json").read_text())
        digest = hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()
        if (digest != fit["sha256"] or fit["revision"] != worker.REV or
                not fit["rotate_starts"] or fit["gripper_weight"] != 3.):
            raise RuntimeError("Inconsistent training record")
        link.set_status("Saving trained adapter and loading inference worker")
        weights_log.emit(WEIGHTS)
        with worker.session(GPU, worker.CHECKPOINT, "cuda:0", adapter_path=WEIGHTS) as query:
            for arm in ("solo", "astra"):
                link.set_status("Starting " + arm)
                report, moves = evaluate(arm, link, query, digest, bowl.OUT / "live" / arm)
                emit(arm, report, moves)
                print("PAIRED_SCORES", arm, [(x["trial"], x["success"], x["steps"])
                                             for x in report["rows"]], flush=True)
        link.set_status("Completed")
        print("PAIRED_DONE", digest, flush=True)


if __name__ == "__main__":
    main()
