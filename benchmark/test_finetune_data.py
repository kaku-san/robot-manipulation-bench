"""Unit checks. Run FT_DATA_LIVE=1 with prepared data, PyArrow and Versal dependencies for integration."""
import json
import os
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from . import finetune_data as ft


class DataTests(unittest.TestCase):
    def test_world_command_to_camera_target(self):
        cal = dict(basis=Rotation.from_euler("z", 90, degrees=True).as_matrix(),
                   origin=np.array([.1, .2, .3]), flange_tcp=Rotation.from_euler(
                       "z", -90, degrees=True).as_matrix(), limits=np.array([.05]*3 + [.5]*3))
        states = np.array([[.3, .3, .8, .1, .2, -.1, .02, -.02]])
        actions = np.array([[.5, -.5, 0., .2, 0., 0., -1.]])
        out = ft.pose_columns(states, actions, cal)
        np.testing.assert_allclose(out["state"][0, :3], [.1, -.2, .5])
        np.testing.assert_allclose(out["action"][0, :3], [.075, -.225, .5])
        absolute = Rotation.from_rotvec(states[0, 3:6]).as_matrix() @ cal["flange_tcp"]
        expected = cal["basis"].T @ Rotation.from_rotvec([.1, 0., 0.]).as_matrix() @ absolute
        np.testing.assert_allclose(out["action"][0, 3:12], expected.ravel(), atol=1e-6)
        self.assertEqual(out["state"][0, -1], .5)
        self.assertEqual(out["action"][0, -1], 1.)
        actions[0, -1] = 1.
        self.assertEqual(ft.pose_columns(states, actions, cal)["action"][0, -1], 0.)
        actions[0, 0] = np.nan
        with self.assertRaises(ValueError):
            ft.pose_columns(states, actions, cal)

    def test_fails_closed_on_mixed_episodes(self):
        rows = [dict(episode=i, length=100, split="train" if i<41 else "validation")
                for i in range(45)]
        rows[0]["length"], rows[-1]["length"] = 109, 78
        ft._check(rows)
        rows[-1]["episode"] = 3
        with self.assertRaises(ValueError):
            ft._check(rows)
        with self.assertRaises(ValueError):
            ft.Dataset("/no/files", split="test")


@unittest.skipUnless(os.environ.get("FT_DATA_LIVE") == "1", "optional local dataset and Versal")
class PreparedDataTests(unittest.TestCase):
    def test_cycle_covers_every_training_frame(self):
        train = ft.Dataset(ft.BASE/"finetune", stride=8)
        val = ft.Dataset(ft.BASE/"finetune", split="validation", stride=8)
        with self.assertRaises(ValueError):
            val.rotate_starts(1)
        visited = set()
        for shift in range(8):
            train.rotate_starts(shift)
            starts = {train.window(i) for i in range(len(train))}
            self.assertEqual(len(starts), 531)
            visited.update(starts)
            self.assertEqual(train[0]["frame"], shift)
            self.assertTrue(np.array_equal(train[0]["first"], train.arrays["head"][train.index[0][1]]))
        self.assertEqual(visited, set(ft.Dataset(ft.BASE/"finetune").index))
        self.assertEqual(len(visited), 4109)
        for i in range(len(val)):
            self.assertEqual(val.window(i), val.index[i])

    def test_splits_and_episode_boundaries(self):
        train = ft.Dataset(ft.BASE/"finetune")
        val = ft.Dataset(ft.BASE/"finetune", split="validation")
        self.assertEqual((len(train), len(val)), (4109, 378))
        self.assertEqual(len(ft.Dataset(ft.BASE/"finetune", stride=8)), 531)
        self.assertEqual(len(ft.Dataset(ft.BASE/"finetune", split="validation", stride=8)), 49)
        self.assertFalse({x[0] for x in train.index} & {x[0] for x in val.index})
        for ds in (train, val):
            self.assertEqual(ds[-1]["mask"].sum(), 19)
            self.assertEqual(ds[0]["mask"].sum(), 950)
            self.assertTrue(np.array_equal(ds[0]["first"], ds[2]["first"]))
            self.assertTrue(np.array_equal(ds[0]["head"], ds[2]["first"]))
            self.assertFalse(ds[0]["mask"][:, 10:20].any())
            self.assertFalse(ds[0]["mask"][:, 29:].any())

    def test_real_commands_roundtrip_both_branches(self):
        import pyarrow.parquet as pq
        from .portable import import_engine
        engine_cls = import_engine()
        from inference.loader import _build_codec
        engine = engine_cls.__new__(engine_cls)
        engine.codec = _build_codec(ft.BASE/"metadata/action_stats.json")
        cal = json.loads((ft.BASE/"finetune/manifest.json").read_text())["calibration"]
        origin, basis, mount = [np.array(cal[k]) for k in ("origin", "basis", "flange_tcp")]
        for split in ("train", "validation"):
            ds = ft.Dataset(ft.BASE/"finetune", split=split)
            for index in (0, 41, len(ds)-1):
                sample = ds[index]
                i, t = sample["episode"], sample["frame"]
                path = ft.BASE / "ft-data" / "data" / "chunk-001" / f"episode_{i:06d}.parquet"
                table = pq.ParquetFile(path).read(columns=["state", "actions"]).slice(t, 50)
                states = np.array(table["state"].to_pylist())
                commands = np.array(table["actions"].to_pylist())
                n = len(commands)
                self.assertEqual(sample["mask"].sum(), 19*n)
                # Decode using the original release, then recover LIBERO
                # deltas independently from primary camera and wrist outputs.
                for branch in ("camera", "wrist"):
                    # The upstream decoder computes BOTH hands, including the
                    # masked left arm. Only the right arm is scored or trained.
                    pred = engine.decode_action_chunk(sample["actions"], sample["proprio"],
                            branch=branch, wrist_extrinsic={"right": sample["wrist_extrinsic"],
                                                           "left": np.eye(4)})["right"]
                    targets = origin + pred["xyz_camera"][:n] @ basis.T
                    dpos = (targets - states[:, :3]) / .05
                    current = Rotation.from_rotvec(states[:, 3:6]).as_matrix() @ mount
                    target = basis @ pred["rotmat_camera"][:n]
                    drot = Rotation.from_matrix(target @ current.transpose(0, 2, 1)).as_rotvec() / .5
                    grip = 1 - 2 * pred["gripper"][:n]
                    np.testing.assert_allclose(np.column_stack((dpos, drot, grip)), commands, atol=5e-6)


if __name__ == "__main__":
    unittest.main()
