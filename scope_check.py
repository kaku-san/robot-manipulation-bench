"""Send one synthetic observation through VersalScope's local WebSocket server."""

import asyncio
import sys
from contextlib import AsyncExitStack
from pathlib import Path

import numpy as np

# Upstream imports both XPolicyLab.utils and client_server.ws.
scope = Path(__file__).resolve().parent / ".vendor" / "VersalScope"
if not (scope / "versalscope" / "policy.py").is_file():
    raise SystemExit("Missing .vendor/VersalScope. Follow the setup steps in README.md.")
sys.path[:0] = [str(scope), str(scope / "XPolicyLab")]

from client_server.ws import PolicyEvalClient, PolicyEvalClientConfig
from client_server.ws.model_server import PolicyServer, PolicyServerConfig
from versalscope import HoldCurrentPolicy


def observation():
    # Distinct positions and openings catch swapped arms and default responses.
    state = {}
    for arm, y, opening in (("left", 0.2, 0.75), ("right", -0.2, 0.25)):
        state[f"{arm}_ee_pose"] = np.array([0.4, y, 0.3, 1, 0, 0, 0], np.float32)
        state[f"{arm}_ee_joint_state"] = np.array([opening], np.float32)
        state[f"{arm}_arm_joint_state"] = np.zeros(6, np.float32)
    vision = {
        name: {
            "color": np.zeros((16, 16, 3), np.uint8),
            "intrinsic_matrix": np.array([[12, 0, 8], [0, 12, 8], [0, 0, 1]], np.float32),
            "extrinsic_matrix": np.eye(4, dtype=np.float32),
        }
        for name in ("cam_head", "cam_left_wrist", "cam_right_wrist")
    }
    return {"instruction": "Hold still.", "vision": vision, "state": state}


async def check():
    obs = observation()
    server = PolicyServer(HoldCurrentPolicy(), PolicyServerConfig(host="127.0.0.1", port=0))
    async with AsyncExitStack() as cleanup:
        await server.start()
        cleanup.push_async_callback(server.stop)
        config = PolicyEvalClientConfig(
            url=server.url, evaluation_id="local-check", max_connect_attempts=1,
            connect_timeout_s=5, handshake_timeout_s=5, request_timeout_s=5,
        )
        client = PolicyEvalClient(config)
        cleanup.push_async_callback(client.close)
        await client.connect()
        response = await client.infer(obs, trial_id="hold")

    actions = response.payload["actions"]
    expected = {k: v for k, v in obs["state"].items() if "_ee_" in k}
    if len(actions) != 16:
        raise AssertionError(f"Expected 16 control steps, got {len(actions)}")
    for i, step in enumerate(actions):
        if step.keys() != expected.keys():
            raise AssertionError(f"Unexpected fields in step {i}: {list(step)}")
        for name, target in expected.items():
            np.testing.assert_array_equal(step[name], target, err_msg=f"Step {i}, {name}")

    print("PASS  VersalScope returned 16 steps with both grippers and arm poses unchanged.")
    print("The hold policy copies the supplied state. No model weights or physics simulator ran.")


if __name__ == "__main__":
    asyncio.run(check())
