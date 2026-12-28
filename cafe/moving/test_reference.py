"""Check the actual argument boundary without a CUDA model or network."""
import unittest
import numpy as np
from benchmark.worker import infer


class Capture:
    def __init__(self, model):
        self.model_name = model
        self.calls = []

    def predict_action(self, **kw):
        self.calls.append(kw["images"])
        return {"actions_normalized": np.zeros((50, 38), dtype=np.float32)}

    def decode_action_chunk(self, *args, **kw):
        return {"right": {k: None for k in ("xyz_camera", "rotmat_camera", "gripper")}}


class ReferenceTest(unittest.TestCase):
    def check_model(self, name, ref):
        engine = Capture(name)
        def image(n):
            return np.full((12, 12, 3), n, dtype=np.uint8)
        for anchor, live, text in [(11, 11, "Pick"), (11, 22, "Pick"), (33, 33, "Carry"), (33, 44, "Carry")]:
            view = dict(head=image(live), wrist=image(live+1), intrinsic=np.eye(3),
                        proprio=np.zeros(20), wrist_intrinsic=np.eye(3), wrist_extrinsic=np.eye(4))
            infer(engine, image(anchor), view, text, 42, right_only=True)
            inputs = engine.calls[-1]
            self.assertEqual(set(inputs), {ref, "vit_1", "vit_2"})
            for field, n in [(ref, anchor), ("vit_1", live), ("vit_2", live+1)]:
                np.testing.assert_array_equal(np.asarray(inputs[field]), image(n))

    def test_16b(self):
        self.check_model("versal16b", "current_image_vae")

    def test_9b(self):
        self.check_model("versal9b", "vit_0")

    def test_4b(self):
        self.check_model("versal4b", "vit_0")


if __name__ == "__main__":
    unittest.main()
