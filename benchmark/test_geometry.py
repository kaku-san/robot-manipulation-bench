"""Controller checks. Set LIBERO_LIVE=1 under the simulator Python to run the last test."""
import os
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from benchmark.geometry import observe, osc_action


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.r = Rotation.from_euler("xyz", [0.2, 0.6, 0.3]).as_matrix()
        self.v = Rotation.from_euler("xyz", [-0.1, 0.3, -0.8]).as_matrix()
        self.origin = np.array([0.04, -0.2, 0.1])
        self.pos = self.origin + self.v @ [.1, -.2, .7]
        camera = self.v @ np.diag([1, -1, -1])
        model = SimpleNamespace(camera_name2id=["agentview", "robot0_eye_in_hand"].index,
                                site_name2id=["grip"].index, cam_fovy=[90, 60])
        self.data = SimpleNamespace(cam_xpos=[self.origin, self.pos],
                                    cam_xmat=[camera, self.r @ np.diag([1, -1, -1])],
                                    site_xpos=[self.pos.copy()], site_xmat=[self.r])
        limits = np.array([.05]*3 + [.5]*3)
        ctrl = SimpleNamespace(eef_name="grip", use_delta=True, use_ori=True, input_min=-1,
                               input_max=1, output_max=limits, output_min=-limits)
        self.env = SimpleNamespace(sim=SimpleNamespace(data=self.data, model=model),
                                   robots=[SimpleNamespace(controller=ctrl)])
        rgb = np.arange(36, dtype=np.uint8).reshape(3, 4, 3)
        self.obs = dict(agentview_image=rgb, robot0_eye_in_hand_image=rgb+1,
                        robot0_gripper_qpos=[.03, -.03])
        self.right = dict(xyz_camera=[[.1, -.2, .7]],
                          rotmat_camera=[self.v.T @ self.r], gripper=[1.0])

    def test_rgb_calibration_and_pose(self):
        v = observe(self.env, self.obs)
        np.testing.assert_array_equal(v["head"], self.obs["agentview_image"][::-1])
        np.testing.assert_array_equal(v["wrist"], self.obs["robot0_eye_in_hand_image"][::-1])
        np.testing.assert_allclose(v["intrinsic"], [[1.5, 0, 2], [0, 1.5, 1.5], [0, 0, 1]])
        np.testing.assert_allclose(v["wrist_extrinsic"], np.eye(4), atol=1e-6)
        expected = np.r_[.1, -.2, .7, (self.v.T @ self.r)[:2].ravel(), .75, np.zeros(10)]
        np.testing.assert_allclose(v["proprio"], expected)
        self.assertAlmostEqual(observe(self.env, self.obs, one_is_open=False)["proprio"][9], .25)

    def test_controller_axes_and_feedback(self):
        a = osc_action(self.env, self.right, 0)
        np.testing.assert_allclose(a, [0]*6 + [-1], atol=1e-6)
        self.data.site_xpos[0] += [.025, -.025, .1]
        self.right["rotmat_camera"][0] = self.v.T @ Rotation.from_rotvec([.2, -.3, .1]).as_matrix() @ self.r
        self.right["gripper"][0] = 0
        a = osc_action(self.env, self.right, 0)
        np.testing.assert_allclose(a, [-.5, .5, -1, .4, -.6, .2, 1], atol=1e-6)
        self.assertEqual(osc_action(self.env, self.right, 0, one_is_open=False)[-1], -1)

    def test_bad_rotation_and_nonfinite_commands(self):
        for key, value in [("xyz_camera", [0, 0, -1]), ("rotmat_camera", np.diag([-1, 1, 1])),
                           ("gripper", np.nan)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                osc_action(self.env, {**self.right, key: [value]}, 0)


@unittest.skipUnless(os.environ.get("LIBERO_LIVE") == "1", "optional live simulator")
class PandaTests(unittest.TestCase):
    def test_inkling_targets_round_trip(self):
        """A known-good controller target should survive the camera adapter."""
        from benchmark import bowl, inkling
        env, starts = bowl.make_env()
        self.addCleanup(env.close)
        from robosuite.utils.camera_utils import get_camera_extrinsic_matrix
        for i in (0, 1, 2):
            bowl.reset(env, starts[i])
            for step, action in enumerate(inkling.replay(i), 1):
                ctrl = env.robots[0].controller
                ctrl.set_goal(np.array(action[:6]))
                cam = np.linalg.inv(get_camera_extrinsic_matrix(env.sim, "agentview"))
                target = dict(xyz_camera=[cam[:3, :3] @ ctrl.goal_pos + cam[:3, 3]],
                              rotmat_camera=[cam[:3, :3] @ ctrl.goal_ori],
                              gripper=[float(action[-1] < 0)])
                restored = osc_action(env, target, 0)
                np.testing.assert_allclose(restored[:6], action[:6], rtol=0, atol=1e-6)
                self.assertEqual(np.sign(action[6]), restored[6])
                _, _, done, _ = env.step(restored.tolist())
                if done:
                    break
            self.assertTrue(done)
            self.assertEqual(step, inkling.bowl()[i]["steps"])

    def test_camera_and_control(self):
        base = Path(__file__).resolve().parents[1] / ".vendor/libero-lab"
        os.environ.update(LIBERO_CONFIG_PATH=str(base / "config"), NUMBA_DISABLE_JIT="1",
                          MPLCONFIGDIR=str(base / "mpl"), HF_HUB_OFFLINE="1")
        import libero.libero as libero
        libero._assets_path_cache = str(base / "assets")
        from libero.libero.envs import OffScreenRenderEnv
        from robosuite.utils.camera_utils import get_camera_extrinsic_matrix, get_camera_intrinsic_matrix

        folder = Path(libero.__file__).parent / "bddl_files/libero_spatial"
        bddl = next(folder.glob("*between_the_plate_and_the_ramekin*.bddl"))
        env = OffScreenRenderEnv(bddl_file_name=str(bddl), camera_heights=256, camera_widths=256)
        self.addCleanup(env.close)
        env.seed(3)
        obs = env.env.reset()
        sim, robot = env.sim, env.robots[0]
        site = robot.eef_site_id
        self.assertEqual(site, sim.model.site_name2id(robot.controller.eef_name))
        tcp = np.eye(4)
        tcp[:3, 3] = sim.data.site_xpos[site]
        tcp[:3, :3] = sim.data.site_xmat[site].reshape(3, 3)
        v = observe(env, obs)
        k = get_camera_intrinsic_matrix(sim, "agentview", 256, 256)
        np.testing.assert_allclose(v["intrinsic"], k, atol=1e-5)
        head = np.linalg.inv(get_camera_extrinsic_matrix(sim, "agentview"))
        wrist = np.linalg.inv(get_camera_extrinsic_matrix(sim, "robot0_eye_in_hand"))
        np.testing.assert_allclose(v["wrist_extrinsic"], wrist @ tcp, atol=1e-6)
        np.testing.assert_allclose(v["proprio"][:3], (head @ tcp)[:3, 3], atol=1e-6)
        np.testing.assert_allclose(v["proprio"][3:9], (head @ tcp)[:2, :3].ravel(), atol=1e-6)
        target = tcp.copy()
        target[:3, 3] += [.006, -.012, -.025]
        target[:3, :3] = Rotation.from_rotvec([-.08, .05, .04]).as_matrix() @ tcp[:3, :3]
        cam = head @ target
        right = dict(xyz_camera=[cam[:3, 3]], rotmat_camera=[cam[:3, :3]], gripper=[1.])
        a = osc_action(env, right, 0)
        robot.controller.set_goal(a[:6])
        np.testing.assert_allclose(robot.controller.goal_ori, target[:3, :3], atol=1e-6)
        np.testing.assert_allclose(robot.controller.goal_pos, target[:3, 3], atol=1e-6)
        for grip in [1., 0.]:
            right["gripper"] = [grip]
            for _ in range(12):
                obs, *_ = env.step(osc_action(env, right, 0))
            self.assertLess(abs(observe(env, obs)["proprio"][9] - grip), .15)
            self.assertLess(np.linalg.norm(sim.data.site_xpos[site] - target[:3, 3]), .01)


if __name__ == "__main__":
    unittest.main()
