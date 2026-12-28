"""Opt-in, experimental PyTorch import of the upstream Versal-4B/9B standard path.

Run `.vendor/port-venv/bin/python -B benchmark/portable.py` for an import check.
No vendor files are changed. No CUDA kernel is emulated.
"""
from __future__ import annotations

import importlib.util
from importlib.machinery import ModuleSpec
from pathlib import Path
import sys
from types import ModuleType


def _unsupported_attention(*args, **kwargs):
    raise RuntimeError("CUDA FlashAttention was called. Only the Versal-4B/9B standard "
                       "path is supported by this experimental import.")


def import_engine():
    """Load upstream classes, deferring an unused import in the legacy SigLIP path."""
    source = Path(__file__).resolve().parents[1] / ".vendor" / "Versal"
    if not (source / "inference" / "loader.py").is_file():
        raise FileNotFoundError("Run python -m benchmark.setup to stage the pinned Versal source.")
    if str(source) not in sys.path:
        sys.path.insert(0, str(source))
    # Import Transformers before adding the temporary name so that it can
    # correctly detect that the optional package is absent.
    import transformers
    missing = importlib.util.find_spec("flash_attn") is None
    if missing:
        module = ModuleType("flash_attn")
        module.__spec__ = ModuleSpec(module.__name__, loader=None)
        module.flash_attn_varlen_func = _unsupported_attention
        sys.modules[module.__name__] = module
    try:
        from inference import VersalEngine
        from modeling.uam_qwen35.inference import Qwen35InterleaveInferencer
    finally:
        if missing:
            sys.modules.pop("flash_attn", None)
    import torch

    class StandardEngine(VersalEngine):
        """Use autocast on the actual device for the BF16 action projection."""
        def predict_action(self, **kwargs):
            if self.device.type == "cuda":
                return super().predict_action(**kwargs)
            with torch.autocast(self.device.type, dtype=torch.bfloat16):
                return super().predict_action(**kwargs)

    return StandardEngine


def tiny_engine(device="cpu", preset="versal9b"):
    """Exercise the shared Qwen3.5 action path with tiny, untrained random weights."""
    import numpy as np
    import torch
    from PIL import Image
    Engine = import_engine()
    from inference.loader import MODEL_PRESETS, ImageTransform, configure_speed
    from modeling.uam_qwen35 import (Bagel, BagelConfig, Qwen2Config, Qwen2ForCausalLM,
                                    SiglipVisionConfig, SiglipVisionModel)
    from modeling.uam_qwen35.inference import Qwen35InterleaveInferencer

    class DummyTokenizer:
        def encode(self, text, **kwargs):
            return [10, 11, 12]

    torch.manual_seed(42)
    vision = dict(depth=1, hidden_size=64, num_heads=2, intermediate_size=128,
                  out_hidden_size=64, num_position_embeddings=64)
    text = Qwen2Config(vocab_size=64, hidden_size=64, intermediate_size=128,
                       action_hidden_size=32, action_intermediate_size=64,
                       num_hidden_layers=4, num_attention_heads=2, num_key_value_heads=1,
                       head_dim=32, linear_key_head_dim=16, linear_value_head_dim=16,
                       linear_num_key_heads=2, linear_num_value_heads=2,
                       vision_config=vision, eos_token_id=2, image_token_id=5)
    vit = SiglipVisionConfig(**vision)
    cfg = BagelConfig(llm_config=text, vit_config=vit, visual_und=True,
                      action_pred=True, max_action_lens=50)
    # Bypass only checkpoint loading. The actual parent predict_action method runs.
    engine = Engine.__new__(Engine)
    engine.device = torch.device(device)
    engine.model_name = preset
    engine.config = MODEL_PRESETS[preset].copy()
    engine.family = engine.config["model_family"]
    engine._flash_actions = None
    model = Bagel(Qwen2ForCausalLM(text), SiglipVisionModel(vit), cfg)
    engine.model = model.to(device=device, dtype=torch.bfloat16).eval()
    engine.speed_info = configure_speed(engine.model, family=engine.family, mode="baseline")
    engine.inferencer = Qwen35InterleaveInferencer(
        model=model, vae_model=None, tokenizer=DummyTokenizer(), vae_transform=None,
        vit_transform=ImageTransform(**engine.config["vit_image_transform_args"]),
        new_token_ids={"bos_token_id": 1, "eos_token_id": 2, "start_of_image": 3, "end_of_image": 4},
        use_proprio=True, use_intrinsic=True, use_wrist_extrinsic=True, use_wrist_intrinsic=True)
    return engine


def smoke(device="cpu", preset="versal9b"):
    import numpy as np
    from PIL import Image
    engine = tiny_engine(device, preset)
    image = Image.new("RGB", (128, 128), "brown")
    result = engine.predict_action(images={"vit_1": image, "vit_2": image},
                                   prompt="test", intrinsic=[0.8, 0.8, 0, 0],
                                   proprio=[0, 0, 0, 1, 0, 0, 0, 1, 0, 0] * 2,
                                   num_timesteps=2, cfg_text_scale=4.0, seed=42)
    values = result["actions_normalized"]
    if values.shape != (50, 38) or not np.isfinite(values).all():
        raise RuntimeError("Invalid output shape or non-finite action data.")
    print(f"PASS {device} | {preset} interface | tiny random network | {values.shape} finite")
    print("No pretrained weights, benchmark, or meaningful robot actions.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", choices=["cpu", "mps"])
    parser.add_argument("--preset", choices=["versal4b", "versal9b"], default="versal9b")
    args = parser.parse_args()
    if args.smoke:
        smoke(args.smoke, args.preset)
    else:
        print("Imported", import_engine().__name__, "and the Qwen3.5 action backend.")
        print("Import only. No weights, action prediction or simulation.")
