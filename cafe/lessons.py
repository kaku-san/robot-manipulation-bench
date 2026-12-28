"""Reproducible Café starts and a privileged teacher for imitation learning.

Only the teacher uses the simulated object position. The learner receives
camera images, proprioception and commands. Never pass spec() to the learner.
"""
from itertools import product

import numpy as np
from scipy.spatial.transform import Rotation

from cafe import Cafe, HEIGHT, SPAN, Score
from benchmark.geometry import _tcp


# The training positions range over a 6 cm square in millimeters. A shuffle
# balances smaller subsets, and integer jitter keeps the locations distinct.
# Test positions are on the intervening grid. Neither split uses the original
# baseline's center position.
_rng = np.random.default_rng(4107)
_grid = np.array(list(product((-27, -9, 9, 27), repeat=2)))
_TRAIN = np.concatenate([
    _rng.permutation(_grid) + _rng.integers(-2, 3, (16, 2)),
    _rng.permutation(_grid) + _rng.integers(-2, 3, (16, 2)),
])
_TEST = np.array([(-18, 18), (18, 0), (0, -18), (-18, -18), (18, 18), (0, 18)])
N_TRAIN, N_TEST = len(_TRAIN), len(_TEST)


def spec(item, split, index):
    """Return constructor kwargs. Bottle masses are in kilograms."""
    if item not in ("bottle", "coffee"):
        raise ValueError(item)
    if split == "train":
        xy, masses = _TRAIN, (.21, .30, .39)
    elif split == "test":
        xy, masses = _TEST, (.24, .32, .36)
    else:
        raise ValueError(split)
    if not isinstance(index, (int, np.integer)) or not 0 <= index < len(xy):
        raise IndexError(index)
    return dict(offset=tuple(float(v)/1000 for v in xy[index]),
                bottle_mass=masses[index % len(masses)] if item == "bottle" else .3)


def open_scene(item, split, index, *, render=False):
    """The caller owns the returned simulator and must close it."""
    scene = Cafe(item, render=render, **spec(item, split, index))
    try:
        scene.initial_obs = scene.init()
        score = Score(scene)
        if score.lost or score.tipped or abs(scene.xyz()[2] - HEIGHT) > .004:
            raise RuntimeError("Unstable initial scene")
        return scene
    except BaseException:
        scene.close()
        raise


def teacher(scene, item, *, capture=None):
    """Run a privileged transfer, require a clean score, return 240 OSC actions.

    The control phases follow reference.py with the successful bottle height.
    To collect observations in one pass, supply capture(step, obs, action).
    It receives the pre-action observation and normalized command for each
    zero-based step. Keep collected observations only if teacher succeeds.
    """
    if scene.kind != item:
        raise ValueError("Item mismatch")
    start = scene.xyz() + [0, 0, {"bottle": .131, "coffee": .052}[item]]
    down = np.array([[0., 1., 0.], [1., 0., 0.], [0., 0., -1.]])
    phases = [
        (0, .084, -1, 36), (0, 0, -1, 31), (0, 0, 1, 13), (0, .085, 1, 31),
        (2*SPAN, .085, 1, 67), (2*SPAN, .002, 1, 32),
        (2*SPAN, .002, -1, 15), (2*SPAN, .105, -1, 15),
    ]
    score = Score(scene)
    commands = []
    obs = scene.initial_obs
    for across, up, grip, ticks in phases:
        for _ in range(ticks):
            hand, rot = _tcp(scene)
            delta = start + [0, across, up] - hand
            turn = Rotation.from_matrix(down @ rot.T).as_rotvec()
            action = np.r_[delta * min(1, .025/max(1e-9, np.linalg.norm(delta))) / .05,
                           np.clip(turn/.5, -.3, .3), grip]
            if capture is not None:
                capture(len(commands), obs, action.copy())
            commands.append(action)
            obs = scene.step(action)[0]
            score.check(len(commands), action)
    scene.teacher_score = score.result()
    if not scene.teacher_score["clean"]:
        raise RuntimeError(f"Unsuccessful teacher transfer {scene.teacher_score}")
    return np.asarray(commands, dtype=np.float64)
