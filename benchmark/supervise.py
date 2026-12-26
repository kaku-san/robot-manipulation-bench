"""Bounded visual supervision in LIBERO only. Does not submit cloud jobs.

A local console can relay the review to an independent vision model. Pass
--api explicitly to send simulated camera images to the OpenAI Responses API.
"""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np
from PIL import Image, ImageDraw

from . import bowl, inkling
from .geometry import osc_action

CHECKS = (48, 88, 128, 168, 208)
LIMIT = 220
GRIPS = ("FOLLOW", "LATCH", "CLOSE", "OPEN")
CUES = {
    "TASK": inkling.INSTRUCTION,
    "REACH": "Approach the rim of the black bowl between the plate and the ramekin.",
    "GRASP": "Grasp the rim of the black bowl between the plate and the ramekin.",
    "CARRY": "Carry the grasped black bowl above the center of the plate.",
    "PLACE": "Lower the held black bowl onto the plate.",
    "RECOVER": "Open the fingers, withdraw and approach the target black bowl again.",
}
INSTRUCTIONS = """You supervise a simulated Panda arm. Goal: %s.
For each active row, look at the two earlier camera views on the left and the
two current views on the right. Each pair is scene then wrist. From only this
evidence, independently select a phase and a gripper directive per row.
Phases: TASK (original instruction), REACH, GRASP, CARRY, PLACE, RECOVER.
FOLLOW leaves commands unchanged. LATCH follows the policy until it commands
close, then maintains close through this review interval. If the previous
executed command was close, LATCH maintains it immediately. CLOSE forces close
now. OPEN forces open now. All choices expire at the next review, within 40
simulator steps. Avoid dropping the bowl. Never infer success from a command.
""" % inkling.INSTRUCTION


def validate(choices, ids):
    if not isinstance(choices, dict) or set(choices) != {str(i) for i in ids}:
        raise ValueError("Expected exactly one choice per active row")
    for v in choices.values():
        if (not isinstance(v, dict) or set(v) != {"phase", "grip"}
                or v["phase"] not in CUES or v["grip"] not in GRIPS):
            raise ValueError("Unknown phase or directive")
    return choices


def control(action, directive, previous):
    """Copy the proposed movement. Only the simulated finger channel may change."""
    a = np.asarray(action, dtype=float).copy()
    if (a.shape != (7,) or not np.isfinite(a).all() or np.any(abs(a) > 1)
            or abs(a[6]) != 1 or directive not in GRIPS):
        raise ValueError("Invalid simulator command")
    if directive == "OPEN":
        a[6] = -1.
    elif directive == "CLOSE" or (directive == "LATCH" and previous == 1):
        a[6] = 1.
    return a.tolist()


def sheet(states, step, folder):
    """Only renders policy cameras and a finger sensor. No grading data."""
    image = Image.new("RGB", (1024, 288 * len(states)), "#f5f3ee")
    draw = ImageDraw.Draw(image)
    for j, r in enumerate(states):
        v, past = r.view(), r.past
        y = 288*j
        last = 'CLOSE' if r.last > 0 else 'OPEN'
        s = (f"Row {r.idx}    |   step {step-8}   scene + wrist                               "
             f"step {step}   scene + wrist     |    opening {v['proprio'][9]:.0%}   last {last}")
        draw.text((8, y+8), s, fill="#142d32")
        for k, a in enumerate([past["head"], past["wrist"], v["head"], v["wrist"]]):
            image.paste(Image.fromarray(a), (k*256, y+32))
    path = folder / f"review-{step}.png"
    image.save(path)
    return path


class Scene:
    def __init__(self, idx, env, start, saved):
        self.idx, self.env, self.saved = idx, env, saved
        self.obs = bowl.reset(env, start)
        self.past = self.view()
        self.first = self.past["head"].copy()
        self.directive, self.phase = "FOLLOW", "TASK"
        self.last, self.done = -1., False
        self.history, self.actions = [], []
        self.z = float(self.obs["akita_black_bowl_1_pos"][2])
        self.gaps, self.rises = [], []
        self.measure()

    def measure(self):
        # Kept separate from the supervisor's observations.
        p = self.obs["akita_black_bowl_1_pos"]
        self.rises.append(float(p[2] - self.z)*100)
        self.gaps.append(float(np.linalg.norm(p[:2]-self.obs["plate_1_pos"][:2]))*100)

    def view(self):
        return bowl.cameras(self.env, self.obs)

    def decide(self, step, choice, phase_cues):
        self.directive = choice["grip"]
        if phase_cues and choice["phase"] != self.phase:
            self.phase = choice["phase"]
            self.first = self.view()["head"].copy()
        self.history.append(dict(after_step=step, **choice))

    def advance(self, end, query, chunk):
        for t in range(len(self.actions), end):
            if t == end - 8 and end in CHECKS:
                self.past = self.view()
            if query is None:
                a = self.saved[t]
            else:
                if t % chunk == 0:
                    targets = query(self.first, self.view(), CUES[self.phase], 42+t//chunk)
                a = osc_action(self.env, targets, t % chunk)
            applied = control(a, self.directive, self.last)
            self.last = applied[6]
            self.actions.append(applied)
            self.obs, _, done, _ = self.env.step(applied)
            self.measure()
            self.done = bool(done)
            if self.done:
                break

    def result(self):
        return dict(trial=self.idx, success=self.done, steps=len(self.actions), decisions=self.history,
                    peak_rise_cm=round(max(self.rises), 2), closest_gap_cm=round(min(self.gaps), 2),
                    final_gap_cm=round(self.gaps[-1], 2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument("--policy", choices=("recorded", "live"), default="recorded")
    p.add_argument("--worker-python", type=Path)
    p.add_argument("--adapter", type=Path)
    p.add_argument("--chunk", type=int, choices=(2,4,8), default=8)
    p.add_argument("--trials", type=int, nargs="+", default=[0,1,2])
    p.add_argument("--phase-cues", action="store_true", help="Change live Versal prompts by phase")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--console", action="store_true")
    group.add_argument("--api", action="store_true", help="Paid OpenAI API, at most five requests")
    group.add_argument("--decisions", type=Path, help="Reuse an existing decision log offline")
    group.add_argument("--baseline", choices=("FOLLOW","LATCH"))
    args = p.parse_args()
    live = args.policy == "live"
    if not args.label.replace("-", "").replace("_", "").isalnum():
        p.error("Invalid label")
    if not 1 <= len(args.trials) <= 3 or len(set(args.trials)) != len(args.trials):
        p.error("Choose one to three unique trial IDs")
    if any(i not in range(50 if live else 3) for i in args.trials):
        p.error("Unavailable trial")
    if not live and (args.phase_cues or args.adapter or args.worker_python or args.chunk != 8):
        p.error("Recorded arm commands cannot replan or use different weights")
    if live and (not args.worker_python or not args.adapter or not args.adapter.is_file()):
        p.error("Live mode needs a GPU worker interpreter and trained adapter")
    if args.api and not os.environ.get("OPENAI_API_KEY"):
        p.error("Set OPENAI_API_KEY in the calling environment for --api")
    worker = contextlib.nullcontext(None)
    if live:
        from .worker import session
        worker = session(args.worker_python, bowl.ROOT / "checkpoints/versal9b", "cuda:0",
                         adapter_path=args.adapter)
    logs = json.loads(args.decisions.read_text()) if args.decisions else {}
    source = bowl.ROOT / "results/tuned-actions.json"
    saved = {} if live else json.loads(source.read_text())
    folder = bowl.OUT / "supervision" / args.label
    folder.mkdir(parents=True, exist_ok=False)
    prompt = INSTRUCTIONS + ("Phase will change the live arm instruction." if args.phase_cues else
             "Phase is descriptive only. You may only alter finger commands.")
    (folder / "instructions.txt").write_text(prompt)
    reviewer = "console" if args.console else "decisions" if args.decisions else args.baseline
    if args.api:
        from .astra_api import review, MODEL
        reviewer = MODEL
    record = dict(policy=args.policy, reviewer=reviewer, phase_cues=args.phase_cues, chunk=args.chunk,
                  source_sha256=hashlib.sha256((args.adapter if live else source).read_bytes()).hexdigest(),
                  reviews=[], rows=[])
    decisions = {}
    with worker as query, contextlib.ExitStack() as stack:
        states = []
        for i in args.trials:
            env, starts = bowl.make_env()
            stack.callback(env.close)
            states.append(Scene(i, env, starts[i], None if live else saved[str(i)]))
        for step in (*CHECKS, LIMIT):
            for r in states:
                if not r.done:
                    r.advance(step, query, args.chunk)
            active = [r for r in states if not r.done]
            if step == LIMIT or not active:
                break
            ids = [r.idx for r in active]
            path = sheet(active, step, folder)
            tic = time.monotonic()
            info = dict(step=step, ids=ids, image_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            if args.console:
                print("Review", path, "rows", ids, flush=True)
                choices = json.loads(input("Decisions as JSON > "))
            elif args.api:
                choices, info["usage"] = review(path, prompt, ids)
            elif args.decisions:
                choices = logs[str(step)]
            else:
                choices = {str(i):dict(phase="TASK", grip=args.baseline) for i in ids}
            info["seconds"] = round(time.monotonic()-tic, 2)
            record["reviews"].append(info)
            decisions[str(step)] = validate(choices, ids)
            (folder / "decisions.json").write_text(json.dumps(decisions, indent=2)+"\n")
            for r in active:
                r.decide(step, choices[str(r.idx)], args.phase_cues)
        for r in states:
            if not r.done and len(r.actions) != LIMIT:
                raise RuntimeError("Unfinished trial")
            if not live:
                np.testing.assert_array_equal(np.array(r.actions)[:,:6], np.array(r.saved)[:len(r.actions),:6])
            record["rows"].append(r.result())
        (folder / "commands.json").write_text(json.dumps({r.idx:r.actions for r in states})+"\n")
        (folder / "report.json").write_text(json.dumps(record, indent=2)+"\n")
        print(json.dumps(record["rows"]), flush=True)


if __name__ == "__main__":
    main()
