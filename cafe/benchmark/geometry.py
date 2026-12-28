"""Map the simulated Panda and its two RGB cameras to Versal's right-arm convention.

Simulation only. Requires the standard robosuite OSC_POSE controller and Robosuite
OpenGL images. The grip site is the TCP. The primary agent camera is fixed.
VersalScope uses gripper opening (1 open). robosuite uses signed commands (+1 close).
"""
import numpy as np
from scipy.spatial.transform import Rotation


def _camera(sim, name):
    i = sim.model.camera_name2id(name)
    # MuJoCo cameras look down -Z, with +Y up. Versal uses optical +Z, +Y down.
    world_from_camera = sim.data.cam_xmat[i].reshape(3, 3) @ np.diag([1., -1., -1.])
    return sim.data.cam_xpos[i], world_from_camera, sim.model.cam_fovy[i]


def _tcp(env):
    robot = env.robots[0]
    site = env.sim.model.site_name2id(robot.controller.eef_name)
    # robot0_eef_quat is the flange orientation. It differs from the grip site
    # orientation by a quarter-turn on Robosuite's Panda.
    return env.sim.data.site_xpos[site], env.sim.data.site_xmat[site].reshape(3, 3)


def _camera_view(env, obs, name, pos, rot):
    rgb = np.asarray(obs[name + "_image"])
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError(f"Expected uint8 RGB from {name}.")
    origin, basis, fovy = _camera(env.sim, name)
    h, w = rgb.shape[:2]
    f = h / (2 * np.tan(np.deg2rad(fovy) / 2))
    k = np.array([[f, 0, w/2], [0, f, h/2], [0, 0, 1]], dtype=np.float32)
    camera_from_tcp = np.eye(4, dtype=np.float32)
    camera_from_tcp[:3, :3] = basis.T @ rot
    camera_from_tcp[:3, 3] = basis.T @ (pos - origin)
    return rgb[::-1].copy(), k, camera_from_tcp


def observe(env, obs, *, one_is_open=True):
    """Read the live gripper and camera calibration at the same step as obs.

    Pass head and wrist as vit_1 and vit_2 after PIL conversion. Keep a copy of
    the initial head as vit_0. No absent left wrist placeholder is needed.
    """
    pos, rot = _tcp(env)
    head, intrinsic, tcp = _camera_view(env, obs, "agentview", pos, rot)
    wrist, wk, wt = _camera_view(env, obs, "robot0_eye_in_hand", pos, rot)
    # Finger joints move in opposite directions, each through 40 mm.
    q = np.asarray(obs["robot0_gripper_qpos"])
    if q.shape != (2,) or not np.isfinite(q).all():
        raise ValueError("Expected two Panda finger joint positions.")
    opening = np.clip((q[0] - q[1]) / 0.08, 0., 1.)
    proprio = np.zeros(20, dtype=np.float32)
    proprio[:3] = tcp[:3, 3]
    proprio[3:9] = tcp[:2, :3].ravel()  # Versal takes rows, not columns.
    proprio[9] = opening if one_is_open else 1. - opening
    if not np.isfinite(proprio).all() or proprio[2] <= 0:
        raise ValueError("Invalid TCP in agentview coordinates.")
    return dict(head=head, wrist=wrist, intrinsic=intrinsic, proprio=proprio,
                wrist_intrinsic=wk, wrist_extrinsic=wt)


def osc_action(env, right, i, *, one_is_open=True):
    """Translate decoded['right'] target i to one robosuite OSC_POSE action.

    Re-read the live TCP for *each* step of the chunk. Movement deltas are
    relative to the actual pose even if earlier targets were missed.
    """
    origin, basis, _ = _camera(env.sim, "agentview")
    pos, rot = _tcp(env)
    xyz = np.asarray(right["xyz_camera"][i], dtype=float)
    orientation = np.asarray(right["rotmat_camera"][i], dtype=float)
    grip = float(np.asarray(right["gripper"][i]).item())
    if (xyz.shape != (3,) or orientation.shape != (3, 3) or not np.isfinite(xyz).all()
            or xyz[2] <= 0 or not 0 <= grip <= 1 or not np.isfinite(orientation).all()
            or not np.allclose(orientation.T @ orientation, np.eye(3), atol=1e-3)
            or np.linalg.det(orientation) < 0):
        raise ValueError("Expected a finite camera-frame TCP pose and a gripper target in [0,1].")

    # OSC goal rotation = R(delta_world) @ R(current). Invert in the same order.
    dp = origin + basis @ xyz - pos
    dr = Rotation.from_matrix(basis @ orientation @ rot.T).as_rotvec()
    ctrl = env.robots[0].controller
    limits = np.asarray(ctrl.output_max)
    if (not ctrl.use_delta or not ctrl.use_ori or limits.shape != (6,)
            or not np.all(limits > 0) or not np.allclose(ctrl.output_min, -limits)
            or not np.allclose(ctrl.input_max, 1) or not np.allclose(ctrl.input_min, -1)):
        raise ValueError("Expected robosuite's normalized delta OSC_POSE controller.")
    # Robosuite's Panda uses the sign of the last value to open or close.
    opening = grip if one_is_open else 1. - grip
    return np.r_[np.clip(np.r_[dp, dr] / limits, -1., 1.), -1. if opening >= 0.5 else 1.]
