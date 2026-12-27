"""Local regression tests for timing and unchanged baseline behavior."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from . import approach, bowl, worker


class TimingTests(unittest.TestCase):
    def test_intervention_edits_only_fingers(self):
        a = np.arange(35, dtype=float).reshape(5, 7) / 35.
        a[:, -1] = [-1., -1., -1., 1., -1.]
        original = a.copy()
        early = approach.hold_from(a, 2)
        np.testing.assert_array_equal(early[:, :6], a[:, :6])
        np.testing.assert_array_equal(early[:, 6], [-1, 1, 1, 1, 1])
        np.testing.assert_array_equal(original, a)
        self.assertEqual(approach.first_close(early), 2)
        self.assertEqual(approach.first_close(a), 4)
        for step in (0, 6, None, 2.5):
            with self.assertRaises(ValueError):
                approach.hold_from(a, step)

    def test_reference_and_measured_arms(self):
        report = json.loads((approach.OUT / "approach/audit.json").read_text())
        for name in ("solo", "old", "astra"):
            saved = json.loads((approach.OUT / (approach.SOURCES[name] + ".json")).read_text())
            for r in report["trials"]:
                arm = r[name]
                self.assertEqual(arm["first_close"], approach.first_close(saved[str(r["trial"])]))
                self.assertEqual(len(arm["height_cm_through_close"]), arm["first_close"]+1)
                self.assertAlmostEqual(arm["height_cm_through_close"][-2],
                                       arm["before_close"]["hand_above_bowl_cm"], delta=.006)
        for r in report["trials"]:
            self.assertEqual(r["inkling"]["first_close"], r["early_hold"]["first_close"])
            self.assertEqual(r["solo"]["first_close"], r["native_hold"]["first_close"])
            self.assertEqual(r["solo"]["before_close"], r["astra"]["before_close"])
            self.assertFalse(r["early_hold"]["success"])

    def test_proposed_closes_are_distinct_from_applied_closes(self):
        view = {"head": np.zeros((2, 2, 3)), "proprio": np.zeros(20)}
        plans = dict(xyz_camera=np.ones((50, 3)), rotmat_camera=np.tile(np.eye(3), (50,1,1)),
                     gripper=np.r_[np.ones(5), np.zeros(45)])
        def apply(env, right, i):
            return np.r_[np.zeros(6), 1. if right["gripper"][i] < .5 else -1.]
        with TemporaryDirectory() as tmp, patch.object(bowl, "reset", return_value={}), \
                patch.object(bowl, "cameras", return_value=view), \
                patch.object(bowl, "osc_action", side_effect=apply), \
                patch.object(bowl.inkling, "bowl", return_value={0:dict(success=True, steps=9)}):
            for chunk, audit, seeds in [(4, True, [42,43,44]), (8, True, [42,44]), (8, False, [42,43])]:
                folder = Path(tmp) / f"{chunk}-{audit}"
                folder.mkdir()
                env = MagicMock()
                env.step.side_effect = [({},0,i==9,None) for i in range(1,10)]
                query = MagicMock(return_value=plans)
                row = bowl.trial(env, None, 0, query, chunk, folder, timing_audit=audit)
                self.assertEqual([c.args[3] for c in query.call_args_list], seeds)
                if not audit:
                    self.assertNotIn("first_proposed_close", row)
                    self.assertFalse((folder / "plans-0.npz").exists())
                    continue
                self.assertEqual(row["first_close_step"], None if chunk == 4 else 6)
                self.assertEqual(row["first_proposed_close"], [6 + i*chunk for i in range(len(seeds))])
                with np.load(folder / "plans-0.npz", allow_pickle=False) as data:
                    self.assertEqual(data["xyz_camera"].shape, (len(seeds),50,3))
                    np.testing.assert_array_equal(data["seed"], seeds)

    def test_mask_is_opt_in_and_verified(self):
        engine = MagicMock()
        arr = np.ones((50,38))
        engine.predict_action.return_value = {"actions_normalized":arr}
        img = np.zeros((4,4,3), dtype=np.uint8)
        view = dict(head=img, wrist=img, intrinsic=None, proprio=None,
                    wrist_intrinsic=None, wrist_extrinsic=None)
        worker.infer(engine, img, view, "pick", 42)
        self.assertIsNone(engine.predict_action.call_args.kwargs["action_dim_mask"])
        with self.assertRaises(ValueError):
            worker.infer(engine, img, view, "pick", 42, right_only=True)
        mask = engine.predict_action.call_args.kwargs["action_dim_mask"]
        np.testing.assert_array_equal(np.flatnonzero(mask), np.r_[0:10,20:29])
        arr[:, ~mask] = 0
        worker.infer(engine, img, view, "pick", 42, right_only=True)
