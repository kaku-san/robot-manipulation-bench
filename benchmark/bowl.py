"""Run the official LIBERO Spatial task 0 starts. Simulation only."""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import time

import numpy as np

from . import inkling
from .geometry import observe, osc_action

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs/versal"
PINS = {"hf-libero": "0.1.5", "mujoco": "3.3.2", "robosuite": "1.4.0"}
NOOP = [0., 0., 0., 0., 0., 0., -1.]


def make_env():
    for package, required in PINS.items():
        if version(package) != required:
            raise RuntimeError(f"This comparison expects {package}=={required}.")
    assets = ROOT / ".vendor/libero-lab/assets"
    if not (assets / "scenes/libero_tabletop_base_style.xml").is_file():
        raise RuntimeError("Run libero_sim/assets.py before the benchmark.")
    os.environ.update(LIBERO_CONFIG_PATH=str(OUT / "config"), NUMBA_DISABLE_JIT="1",
                      MPLCONFIGDIR=str(OUT / "mpl"))
    import libero.libero as lib
    lib._assets_path_cache = str(assets)
    from libero.libero import benchmark
    from libero.libero.envs import OffScreenRenderEnv
    suite = benchmark.get_benchmark_dict()[inkling.SUITE]()
    task = suite.get_task(inkling.TASK_ID)
    if task.language.strip().lower() != inkling.INSTRUCTION:
        raise RuntimeError(f"Task ID differs from the reference: {task.language}")
    starts = suite.get_task_init_states(inkling.TASK_ID)
    if len(starts) != 50:
        raise RuntimeError("Expected the fifty official starting states.")
    path = Path(lib.get_libero_path("bddl_files")) / task.problem_folder / task.bddl_file
    env = OffScreenRenderEnv(bddl_file_name=str(path), camera_heights=256, camera_widths=256)
    for name, sensor in env.env._observables.items():
        if name.endswith("_image"):
            sensor.set_enabled(False)
            sensor.set_active(False)
    return env, starts


def reset(env, start):
    env.seed(0)
    # Bypass the wrapper's unbounded retry loop so setup errors remain visible.
    env.env.reset()
    obs = env.set_init_state(start)
    for _ in range(10):
        obs, _, done, _ = env.step(NOOP)
        if done:
            raise RuntimeError("Goal already reached during settling.")
    return obs


def cameras(env, obs):
    obs = dict(obs)
    for name in ("agentview", "robot0_eye_in_hand"):
        obs[name + "_image"] = env.sim.render(camera_name=name, height=256, width=256)
    return observe(env, obs)


def trial(env, start, idx, query, chunk, folder, snapshot=False, *, timing_audit=False):
    if timing_audit and (query is None or chunk not in (4, 8)):
        raise ValueError("Timing audit requires a live 4- or 8-step policy")
    obs = reset(env, start)
    actual, history, plans = [], [], []
    reference = inkling.bowl()[idx]
    saved = inkling.replay(idx) if query is None else None
    first = None
    done = False
    t0 = time.perf_counter()
    for step in range(len(saved) if saved is not None else inkling.LIMITS[inkling.SUITE]):
        if snapshot and step == 0:
            np.savez_compressed(folder / f"input-{idx}.npz", **cameras(env, obs))
        if query is None:
            act = saved[step]
        else:
            if step % chunk == 0:
                view = cameras(env, obs)
                if first is None:
                    first = view["head"].copy()
                before = time.perf_counter()
                # In the paired timing audit only, align shared query seeds by
                # simulated time. The 4-step side retains the prior solo seeds.
                seed = 42 + step // (4 if timing_audit else chunk)
                right = query(first, view, inkling.INSTRUCTION, seed)
                history.append(round(time.perf_counter() - before, 4))
                if timing_audit:
                    plans.append(dict(after_step=step, seed=seed, proprio=view["proprio"].copy(),
                                      **{k: np.array(right[k], copy=True) for k in
                                         ("xyz_camera", "rotmat_camera", "gripper")}))
            act = osc_action(env, right, step % chunk).tolist()
        if len(act) != 7 or not np.isfinite(act).all():
            raise ValueError("Invalid control output, trial unscored.")
        actual.append(act)
        obs, _, done, _ = env.step(list(act))
        if done:
            break
    np.savetxt(folder / f"actions-{idx}.csv", actual, delimiter=",")
    if timing_audit:
        # Preserve all 50 targets, including proposals the controller discarded.
        np.savez_compressed(folder / f"plans-{idx}.npz",
                            **{k: np.stack([p[k] for p in plans]) for k in plans[0]})
    row = dict(trial=idx, steps=len(actual), success=bool(done),
               seconds=round(time.perf_counter() - t0, 2), reference_success=reference["success"],
               reference_steps=reference["steps"])
    if query is None:
        row["same_outcome_and_step"] = bool(done) == reference["success"] and len(actual) == reference["steps"]
    else:
        row["policy_seconds"] = history
        if timing_audit:
            row["first_close_step"] = next((i for i, a in enumerate(actual, 1) if a[6] > 0), None)
            row["first_proposed_close"] = [
                next((int(p["after_step"] + j) for j, g in enumerate(p["gripper"], 1)
                      if float(np.asarray(g).item()) < .5), None) for p in plans]
        if os.getenv("PILOT_TRACE") == "1":
            # Keep the simulated controls replayable after the job exits.
            # Small numbered blocks fit into individual log records.
            for offset in range(0, len(actual), 8):
                print("PILOT_ACTIONS", idx, offset, json.dumps(actual[offset:offset + 8],
                      separators=(",", ":")), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["replay", "versal9b"])
    parser.add_argument("--trials", nargs="+", type=int, default=[0, 1, 2])
    parser.add_argument("--all", action="store_true", help="All 50 official starts")
    parser.add_argument("--snapshot", action="store_true", help="Save calibrated first model input")
    parser.add_argument("--chunk", type=int, default=8, choices=range(1, 51), metavar="1-50")
    parser.add_argument("--device", choices=["cuda:0", "mps"], default="cuda:0")
    parser.add_argument("--worker-python", type=Path, help="Separate interpreter on the GPU host")
    parser.add_argument("--adapter", type=Path, help="9B action adapter for a separate evaluation")
    parser.add_argument("--timing-audit", action="store_true", help="Save all proposed targets and align seeds across 4/8 steps")
    parser.add_argument("--right-only", action="store_true", help="Constrain unused left-arm channels in the sampler")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "checkpoints/versal9b")
    parser.add_argument("--label", default="default")
    args = parser.parse_args()
    if (args.timing_audit or args.right_only) and args.mode != "versal9b":
        parser.error("Timing and right-arm settings are for live Versal only.")
    if args.timing_audit and args.chunk not in (4, 8):
        parser.error("Use --chunk 4 or --chunk 8 for the matched timing test.")
    ids = list(range(50)) if args.all else args.trials
    if len(ids) != len(set(ids)) or not set(ids) <= set(range(50)):
        parser.error("Use distinct official start IDs from 0 to 49.")
    if not args.label.replace("-", "").replace("_", "").isalnum():
        parser.error("Use letters, digits, hyphens or underscores in labels.")
    name = "inkling_trace_replay" if args.mode == "replay" else "versal9b"
    if args.adapter is not None:
        if args.mode != "versal9b" or not args.adapter.is_file():
            parser.error("Expected a trained Versal-9B adapter file")
        name = "versal9b_lora"
    folder = OUT / name / args.label
    folder.mkdir(exist_ok=True, parents=True)
    if (folder / "report.json").exists():
        parser.error("Report exists. Pass --label with a new name for this experiment.")
    from contextlib import nullcontext
    worker = nullcontext(None)
    if args.mode == "versal9b":
        from .worker import session
        if not args.worker_python:
            parser.error("Set --worker-python to your GPU environment's Python.")
        worker = session(args.worker_python, args.checkpoint, args.device, adapter_path=args.adapter,
                         right_only=args.right_only)
    inkling.bowl()
    report = dict(source=name, suite=inkling.SUITE, task=inkling.TASK_ID, instruction=inkling.INSTRUCTION,
                  steps_max=220, simulator=PINS, reference_revision=inkling.REVISION,
                  requested=ids, rows=[])
    if args.mode == "versal9b":
        from .worker import REV
        report.update(device=args.device, checkpoint_revision=REV, chunk=args.chunk, cfg=4, denoising_steps=10, seed=42, speed="baseline")
        if args.timing_audit or args.right_only:
            report.update(right_only=args.right_only, saved_plans=args.timing_audit,
                          seed_interval=4 if args.timing_audit else args.chunk)
        if args.adapter is not None:
            import hashlib
            report["adapter_sha256"] = hashlib.sha256(args.adapter.read_bytes()).hexdigest()
    with worker as query:
        env, starts = make_env()
        try:
            for idx in ids:
                row = trial(env, starts[idx], idx, query, args.chunk, folder, args.snapshot,
                            timing_audit=args.timing_audit)
                report["rows"].append(row)
                if query is not None:
                    report["paired_results"] = inkling.compare({r["trial"]: r["success"] for r in report["rows"]})
                else:
                    report["matched"] = sum(r["same_outcome_and_step"] for r in report["rows"])
                pending = folder / "report.tmp"
                pending.write_text(json.dumps(report, indent=2) + "\n")
                pending.replace(folder / "report.json")
                print(f"Trial {idx}: success={row['success']} after {row['steps']} steps. "
                      f"Inkling published={row['reference_success']} at {row['reference_steps']}.", flush=True)
        finally:
            env.close()
    print(folder / "report.json")
    print("BENCHMARK_JSON", json.dumps(report, separators=(",", ":")))


if __name__ == "__main__":
    main()
