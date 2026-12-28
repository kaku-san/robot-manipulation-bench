"""Small rank-16 residuals on the frozen Versal-9B action expert.

Only the two small matrices per projection are saved. A forward hook preserves
the upstream module tree and its attention/cache implementation.
"""
import hashlib
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from safetensors import safe_open
from safetensors.torch import save_file
from .worker import REV

RANK = 16
DEPTH = 4
SCALE = 2.
SCHEMA = "versal9b-act-down4-output-r16-a32-v1"


class Residual(nn.Module):
    def __init__(self, layer):
        super().__init__()
        self.a = nn.Parameter(torch.empty((RANK, layer.in_features), device=layer.weight.device,
                                          dtype=torch.float32))
        self.b = nn.Parameter(torch.zeros((layer.out_features, RANK), device=layer.weight.device,
                                          dtype=torch.float32))
        nn.init.kaiming_uniform_(self.a, a=5**.5)

    def forward(self, module, inputs, outputs):
        with torch.autocast(device_type=outputs.device.type, enabled=False):
            update = F.linear(F.linear(inputs[0].float(), self.a), self.b)
            return outputs + (SCALE * update).to(outputs.dtype)


def attach(engine):
    model = engine.model
    if hasattr(engine, "action_adapter"):
        raise ValueError("Adapter already attached")
    if engine.model_name != "versal9b":
        raise ValueError("Expected Versal-9B")
    model.requires_grad_(False).eval()
    layers = model.language_model.model.layers
    targets = {f"layer{i}": layers[i].mlp["act"].down_proj
               for i in range(len(layers) - DEPTH, len(layers))}
    targets["output"] = model.llm2act
    adapter = nn.ModuleDict()
    for name, linear in targets.items():
        adapter[name] = Residual(linear)
        linear.register_forward_hook(adapter[name])
    engine.action_adapter = adapter
    return adapter


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(adapter, path):
    path = Path(path)
    tensors = {k: v.detach().cpu().to(torch.bfloat16).contiguous()
               for k, v in adapter.state_dict().items()}
    if not all(torch.isfinite(v.float()).all() for v in tensors.values()):
        raise RuntimeError("Non-finite adapter")
    tmp = path.with_suffix(".tmp")
    save_file(tensors, str(tmp), metadata={"base": REV, "schema": SCHEMA})
    tmp.replace(path)
    return digest(path)


def restore(adapter, path):
    with safe_open(str(path), framework="pt", device="cpu") as file:
        if file.metadata() != {"base": REV, "schema": SCHEMA}:
            raise ValueError("Adapter format or base revision mismatch")
        data = {k: file.get_tensor(k) for k in file.keys()}
    if not all(v.dtype == torch.bfloat16 and torch.isfinite(v.float()).all() for v in data.values()):
        raise ValueError("Invalid adapter")
    adapter.load_state_dict(data, strict=True)
    return digest(path)
