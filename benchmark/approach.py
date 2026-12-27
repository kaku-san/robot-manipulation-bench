"""Offline timing audit for LIBERO Spatial 0. Never calls a policy or submits a job."""
import json
from statistics import median

import numpy as np

from . import bowl, geometry, inkling

OUT = bowl.ROOT / "results"
SOURCES = {"old": "tuned-actions", "solo": "paired/solo-commands", "astra": "paired/astra-commands"}


def load_arms(trial):
    arms = {"inkling": np.asarray(inkling.replay(trial), dtype=float)}
    for name, stem in SOURCES.items():
        arms[name] = np.asarray(json.loads((OUT / (stem + ".json")).read_text())[str(trial)], dtype=float)
    return arms


def first_close(moves):
    return next((i for i, a in enumerate(moves, 1) if a[-1] > 0), None)


def hold_from(actions, step):
    """Change only the binary finger channel, keeping the six arm commands fixed."""
    if type(step) is not int or not 1 <= step <= len(actions):
        raise ValueError("Expected a one-based step inside the replay")
    out = np.array(actions, dtype=float, copy=True)
    out[:step-1, 6] = -1.
    out[step-1:, 6] = 1.
    return out


def command_profile(traces, width):
    """Normalized OSC targets. A target delta is not achieved hand displacement."""
    a = np.stack([np.asarray(t)[:32, :3] for t in traces])
    norms = np.linalg.norm(a, axis=2)
    edges = np.arange(width, 32, width)
    prior, following = norms[:, edges-1], norms[:, edges]
    closes = [first_close(t) for t in traces]
    return {"count": len(traces), "median_close": median(closes),
            "range_close": [min(closes), max(closes)],
            "mean_xyz_norm_steps_1_32": round(float(norms.mean()), 4),
            "mean_summed_z_steps_1_32": round(float(a[:, :, 2].sum(axis=1).mean()), 4),
            "boundaries": int(prior.size), "drops": int((following < prior).sum()),
            "mean_boundary_before": round(float(prior.mean()), 4),
            "mean_boundary_after": round(float(following.mean()), 4),
            "mean_xyz_norm_by_slot_steps_9_32": np.round(
                norms[:, 8:32].reshape(-1, width).mean(axis=0), 4).tolist()}


def measure(env, start, acts):
    """Step numbers count actions after settling. Frame 0 precedes action 1."""
    obs = bowl.reset(env, start)
    sim = env.sim
    names = sim.model.body_names
    target = names.index("akita_black_bowl_1_main")
    gid = sim.model.geom_bodyid
    tips = {f"gripper0_finger_joint{n}_tip" for n in (1, 2)}
    positions, centers, gaps, openings, touches = [], [], [], [], []

    def observe():
        positions.append(geometry._tcp(env)[0].copy() * 100)
        center = obs["akita_black_bowl_1_pos"].copy()
        centers.append(center * 100)
        gaps.append(np.linalg.norm(center[:2] - obs["plate_1_pos"][:2]) * 100)
        q = obs["robot0_gripper_qpos"]
        openings.append((q[0] - q[1]) * 100)
        partners = set()
        for c in sim.data.contact[:sim.data.ncon]:
            a, b = gid[c.geom1], gid[c.geom2]
            if target in (a, b):
                partners.add(names[b if a == target else a])
        touches.append(partners)

    observe()
    for step, act in enumerate(acts, 1):
        obs, _, done, _ = env.step(list(act))
        observe()
        if done:
            break
    hand, center = np.array(positions), np.array(centers)
    distance = np.linalg.norm(hand - center, axis=1)
    rise = center[:, 2] - center[0, 2]
    close = first_close(acts[:step])
    if close is None:
        raise ValueError("These recordings all have at least one close request")

    def first(predicate):
        return next((i for i in range(1, step + 1) if predicate(i)), None)

    def snapshot(i):
        return dict(step=i, hand_to_bowl_cm=round(float(distance[i]), 2),
                    hand_above_bowl_cm=round(float(hand[i, 2] - center[i, 2]), 2),
                    hand_z_change_cm=round(float(hand[i, 2] - hand[0, 2]), 2),
                    finger_opening_cm=round(float(openings[i]), 2),
                    bowl_rise_cm=round(float(rise[i]), 2))

    travel = np.linalg.norm(np.diff(hand[:close], axis=0), axis=1).sum()
    return dict(steps=step, success=bool(done), first_close=close,
                preclose_hand_path_cm=round(float(travel), 3),
                height_cm_through_close=np.round(hand[:close+1, 2] - center[:close+1, 2], 3).tolist(),
                within_10cm=first(lambda i: distance[i] <= 10.),
                within_8cm=first(lambda i: distance[i] <= 8.),
                within_6cm=first(lambda i: distance[i] <= 6.),
                first_hand_contact=first(lambda i: any(x.startswith("gripper0_") for x in touches[i])),
                first_two_tip_contact=first(lambda i: tips <= touches[i]),
                first_rise_3cm=first(lambda i: rise[i] >= 3.),
                peak_bowl_rise_cm=round(float(max(rise)), 2),
                nearest_plate_cm=round(float(min(gaps)), 2),
                final_plate_cm=round(float(gaps[-1]), 2),
                before_close=snapshot(close - 1),
                samples=[snapshot(i) for i in (0, 16, 32, 40, 48, 60, 80, 100, 120) if i <= step])


def verify(name, trial, data, paired, old):
    expected = old[trial]["tuned"] if name == "old" else paired[trial][name]
    for key in ("success", "steps"):
        if data[key] != expected[key]:
            raise ValueError(f"{name} trial {trial} has a different {key}")
    for key, prev in (("peak_bowl_rise_cm", "peak_bowl_rise_cm"),
                      ("nearest_plate_cm", "closest_bowl_plate_xy_cm"),
                      ("final_plate_cm", "final_bowl_plate_xy_cm")):
        if abs(data[key] - expected[prev]) > .02:
            raise ValueError(f"{name} trial {trial} differs on {key}")


def main():
    paired = json.loads((OUT / "paired/measurements.json").read_text())
    old = json.loads((OUT / "tuned-replay.json").read_text())
    inputs = [load_arms(i) for i in range(3)]
    profiles = {k: command_profile([r[k] for r in inputs], 8 if k == "old" else 4)
                for k in inputs[0]}
    profiles["inkling_all"] = command_profile([inkling.replay(i) for i in range(50)], 4)
    rows = []
    env, starts = bowl.make_env()
    try:
        if env.env.control_freq != 20 or env.env.parsed_problem["goal_state"] != [
                ["on", "akita_black_bowl_1", "plate_1"]]:
            raise ValueError("Unexpected simulator")
        for i, actions in enumerate(inputs):
            ref, solo = actions["inkling"], actions["solo"]
            close = first_close(solo)
            if not np.allclose(solo[:close], actions["astra"][:close], atol=1e-5, rtol=0):
                raise ValueError("Approach differs between live conditions")
            actions["early_hold"] = hold_from(solo, first_close(ref))
            actions["native_hold"] = hold_from(solo, close)
            row = {"trial": i}
            for name, trace in actions.items():
                data = measure(env, starts[i], trace)
                if name in profiles:
                    verify(name, i, data, paired, old)
                row[name] = data
                print(i, name, "close", data["first_close"], "near", data["within_8cm"],
                      "step40", data["samples"][3], "both tips", data["first_two_tip_contact"],
                      "rise", data["peak_bowl_rise_cm"], "placed", data["success"], flush=True)
            rows.append(row)
    finally:
        env.close()
    output = OUT / "approach"
    output.mkdir(exist_ok=True)
    (output / "audit.json").write_text(json.dumps({"profiles": profiles, "trials": rows},
                                                  indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
