"""CPU checks for the optional right-gripper training weight. No downloads."""
import io
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

from . import fit, flow


class GripLossTests(unittest.TestCase):
    def test_normalization_mask_and_gradients(self):
        engine = SimpleNamespace(device=torch.device("cpu"), model=SimpleNamespace(
            action_flow_sampler=SimpleNamespace(
                sample_fm_time=lambda bsz: torch.ones(bsz),
                process_timestep=lambda t, shift: t), timestep_shift=1.))
        target = np.zeros(flow.SHAPE, dtype=np.float32)
        mask = np.zeros_like(target, dtype=bool)
        # Use the actual right-arm layout for one step, leaving 49 padded steps.
        mask[0, :10] = mask[0, 20:29] = True
        output = torch.ones(flow.SHAPE)
        output[0, 9] = 2.
        output[0, 19] = output[1, 9] = 100.
        output.requires_grad_()
        with patch.object(flow, "velocity", return_value=output), \
                patch.object(torch, "randn_like", side_effect=torch.zeros_like):
            default = flow.loss_from_prefix(engine, None, target, mask)
            weighted = flow.loss_from_prefix(engine, None, target, mask, gripper_weight=3.)
        torch.testing.assert_close(default, torch.tensor((18 + 4) / 19))
        torch.testing.assert_close(weighted, torch.tensor((18 + 3 * 4) / 21))
        weighted.backward()
        self.assertAlmostEqual(float(output.grad[0, 9]), 12 / 21)
        self.assertAlmostEqual(float(output.grad[0, 0]), 2 / 21)
        self.assertTrue(torch.all(output.grad[~mask] == 0))

    def test_training_only(self):
        sample = dict(episode=0, frame=0, first=None, actions=None, mask=None)
        engine = SimpleNamespace(device=torch.device("cpu"))
        for weight in (1., 3.):
            layer = torch.nn.Module()
            layer.b = torch.nn.Parameter(torch.ones(1))
            params = torch.nn.ModuleDict({"example": layer})
            def loss(*args, gripper_weight=1.):
                return layer.b.square().sum() * gripper_weight
            with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                    patch.object(fit.adapter, "attach", return_value=params), \
                    patch.object(fit.adapter, "save", return_value="id"), \
                    patch.object(fit.adapter, "restore", return_value="id"), \
                    patch.object(flow, "prefix"), patch.object(flow, "loss_from_prefix", side_effect=loss) as fn:
                record = fit.run(engine, [sample], [sample], Path(tmp), float("inf"),
                                 smoke=True, passes=1, batch=1, gripper_weight=weight)
            # Baseline validation, one training update, epoch validation, restored validation.
            self.assertEqual([c.kwargs.get("gripper_weight", 1.) for c in fn.call_args_list],
                             [1., weight, 1., 1.])
            self.assertEqual(record.get("gripper_weight"), weight if weight != 1. else None)

    def test_reject_invalid_weights(self):
        for weight in (0., -1., float("inf"), float("nan")):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                flow.check_gripper_weight(weight)
