"""Run VERSAL_FLOW_TEST=1 .vendor/port-venv/bin/python -m unittest benchmark.test_flow."""
import os
import unittest

import numpy as np


@unittest.skipUnless(os.environ.get("VERSAL_FLOW_TEST") == "1",
                     "needs pinned Versal source and worker environment")
class FlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        from benchmark.portable import tiny_engine
        cls.device = os.environ.get("VERSAL_FLOW_DEVICE", "cpu")
        threads = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(2)
        cls.engine = tiny_engine(cls.device)
        model = cls.engine.model.requires_grad_(False)
        # The tiny random network sets residual gates and final readout to
        # exactly zero. Open them on this test fixture to exercise every hook.
        for layer in model.language_model.model.layers:
            for gate in (layer.action_attn_adaln, layer.action_mlp_adaln):
                gate.bias[2*gate.width:].fill_(.4)
        model.llm2act.weight.normal_(0, .1)
        rng = np.random.default_rng(12)
        def rgb():
            return rng.integers(0, 256, size=(128, 128, 3), dtype=np.uint8)
        k = np.array([[125, 0, 64], [0, 125, 64], [0, 0, 1]], dtype=np.float32)
        cls.first = rgb()
        cls.view = dict(head=rgb(), wrist=rgb(), intrinsic=k, wrist_intrinsic=k,
                        wrist_extrinsic=np.eye(4, dtype=np.float32),
                        proprio=np.array([0.,0.,.6,1.,0.,0.,0.,1.,0.,1.] + [0.]*10, np.float32))
        cls.target = rng.uniform(-1, 1, size=(50, 38)).astype(np.float32)
        cls.mask = np.zeros_like(cls.target, dtype=bool)
        cls.mask[:18, :10] = True
        cls.mask[:18, 20:29] = True

    def test_matches_one_native_euler_step(self):
        import torch
        from PIL import Image
        from benchmark import flow
        # At t=1 a single Euler step subtracts the predicted velocity from noise.
        ctx = flow.prefix(self.engine, self.first, self.view, "pick up the bowl")
        noise = torch.randn((50, 38), generator=torch.Generator().manual_seed(42))
        noise = noise.to(self.device)
        t = torch.ones(1, device=self.device)
        expected = noise - flow.velocity(self.engine, ctx, noise, t)
        images = {name: Image.fromarray(rgb) for name, rgb in zip(
            ("vit_0", "vit_1", "vit_2"), (self.first, self.view["head"], self.view["wrist"]))}
        native = self.engine.predict_action(
            images=images, prompt="pick up the bowl", seed=42, cfg_text_scale=1., num_timesteps=1,
            proprio=self.view["proprio"], intrinsic=self.view["intrinsic"],
            wrist_intrinsic={"right": self.view["wrist_intrinsic"]},
            wrist_extrinsic={"right": self.view["wrist_extrinsic"]})
        self.assertFalse(torch.equal(expected, noise))
        np.testing.assert_allclose(native["actions_normalized"], expected.detach().cpu().numpy(),
                                   atol=1e-5, rtol=1e-5)

    def test_adapter_gradients_with_and_without_text(self):
        import torch
        from benchmark import flow
        model = self.engine.model
        params = []
        def hook(module):
            a = torch.nn.Linear(module.in_features, 4, bias=False, device=self.device)
            b = torch.nn.Linear(4, module.out_features, bias=False, device=self.device)
            torch.nn.init.zeros_(b.weight)
            params.extend([a.weight, b.weight])
            handle = module.register_forward_hook(
                lambda _, inputs, out: out + b(a(inputs[0].float())).to(out.dtype))
            self.addCleanup(handle.remove)
        for layer in model.language_model.model.layers:
            hook(layer.mlp["act"].down_proj)
        hook(model.llm2act)
        opt = torch.optim.AdamW(params, lr=.005)
        for text in ("Pick up the bowl", None):
            ctx = flow.prefix(self.engine, self.first, self.view, text)
            for step in range(2):
                opt.zero_grad(set_to_none=True)
                value = flow.loss_from_prefix(self.engine, ctx, self.target, self.mask)
                self.assertEqual(value.shape, ())
                self.assertTrue(torch.isfinite(value))
                value.backward()
                for i, p in enumerate(params):
                    self.assertIsNotNone(p.grad)
                    self.assertTrue(torch.isfinite(p.grad).all())
                    # On the first step A has zero gradient because B starts at zero.
                    if i % 2 or step:
                        self.assertGreater(p.grad.abs().sum().item(), 0)
                self.assertTrue(all(p.grad is None for p in model.parameters()))
                opt.step()

    def test_masked_targets_are_ignored(self):
        import torch
        from benchmark import flow
        ctx = flow.prefix(self.engine, self.first, self.view, None)
        changed = self.target.copy()
        changed[~self.mask] += 1.
        torch.manual_seed(246)
        one = flow.loss_from_prefix(self.engine, ctx, self.target, self.mask)
        torch.manual_seed(246)
        two = flow.loss_from_prefix(self.engine, ctx, changed, self.mask)
        torch.testing.assert_close(one, two)
        for mask in (np.zeros_like(self.mask), self.mask[0], self.mask.astype(float) * .5):
            with self.assertRaises(ValueError):
                flow.loss_from_prefix(self.engine, ctx, changed, mask)


if __name__ == "__main__":
    unittest.main()
