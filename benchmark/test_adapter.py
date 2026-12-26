import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import torch
from torch import nn
from . import adapter


class AdapterTest(unittest.TestCase):
    def test_freeze_identity_update_and_roundtrip(self):
        model = nn.Module()
        model.llm2act = nn.Linear(32, 38)
        model.language_model = nn.Module()
        model.language_model.model = nn.Module()
        layers = nn.ModuleList(nn.Module() for _ in range(6))
        for layer in layers:
            layer.mlp = nn.ModuleDict({"act": nn.Module()})
            layer.mlp["act"].down_proj = nn.Linear(32,32)
        model.language_model.model.layers = layers
        engine = SimpleNamespace(model=model, model_name="versal9b")
        def f():
            x = torch.ones((50, 32))
            for layer in layers:
                x = layer.mlp["act"].down_proj(x)
            return model.llm2act(x)
        before = f().detach()
        params = adapter.attach(engine)
        self.assertFalse(any(p.requires_grad for p in model.parameters()))
        self.assertTrue(torch.equal(before, f()))
        opt = torch.optim.AdamW(params.parameters(), lr=.001)
        f().square().mean().backward()
        self.assertTrue(all(m.b.grad.abs().max() > 0 for m in params.values()))
        opt.step()
        self.assertFalse(torch.equal(before, f()))
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "adapter.safetensors"
            digest = adapter.save(params, p)
            self.assertEqual(digest, adapter.restore(params, p))
            after = f().detach()
            with torch.no_grad():
                for mod in params.values():
                    mod.b.zero_()
            self.assertTrue(torch.equal(before, f()))
            adapter.restore(params, p)
            self.assertTrue(torch.equal(after, f()))
