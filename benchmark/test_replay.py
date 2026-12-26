"""Check the replay gate and bowl metrics with a small scripted environment."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

from . import replay


def observation(x, height):
    return {"akita_black_bowl_1_pos": np.array([x, 0., height]),
            "plate_1_pos": np.array([0., 0., 0.])}


class ReplayTests(unittest.TestCase):
    @patch("benchmark.replay.bowl.reset", return_value=observation(0.14, 0.02))
    def test_observed_positions_and_stopping_step(self, reset):
        env = SimpleNamespace(env=SimpleNamespace(
            parsed_problem={"goal_state": [["on", "akita_black_bowl_1", "plate_1"]]}, control_freq=20))
        touch = lambda p, q: SimpleNamespace(geom1=p, geom2=q)
        env.sim = SimpleNamespace(
            model=SimpleNamespace(body_names=("table", "akita_black_bowl_1_main", "finger", "plate"),
                                  geom_bodyid=[0, 1, 2, 3]),
            data=SimpleNamespace(ncon=4, contact=[touch(1, 2), touch(3, 1), touch(2, 1),
                                                    touch(3, 0), touch(1, 0)]))
        sequence = iter([(observation(0.1, 0.06), 0., False, {}),
                         (observation(0.01, 0.03), 1., True, {})])
        env.step = lambda action: next(sequence)
        actions = [[0.] * 6 + [1.], [0.] * 6 + [-1.]]
        result = replay.replay(env, None, actions, dict(steps=2, success=True), False)
        metrics = result["metrics"]
        self.assertEqual(result["contacts"]["peak"], dict(
            step=1, command="Close", bowl_rise_cm=4., gap_cm=10., touching=["finger", "plate"]))
        self.assertEqual(result["contacts"]["nearest"], result["contacts"]["end"])
        self.assertEqual(result["contacts"]["end"]["command"], "Open")
        self.assertEqual(metrics, dict(steps=2, success=True, close_commands=1, peak_bowl_rise_cm=4.,
                          peak_rise_step=1, closest_bowl_plate_xy_cm=1.,
                          max_bowl_xy_displacement_cm=13., initial_bowl_plate_xy_cm=14.,
                          final_bowl_plate_xy_cm=1.))
        env.step = lambda action: (observation(0.14, 0.02), 0., True, {})
        with self.assertRaises(ValueError):
            replay.replay(env, None, actions, dict(steps=2, success=True), False)
