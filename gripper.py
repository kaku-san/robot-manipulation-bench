"""A tiny offline LIBERO comparison. Predict just the recorded gripper command."""
import argparse
import csv
import json
import time
from pathlib import Path

import h5py
import numpy as np
import torch
from huggingface_hub import hf_hub_download, snapshot_download
from peft import LoraConfig, get_peft_model
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

from head import command, fit_head

DATA = "yifengzhu-hf/LIBERO-datasets"
DATA_SHA = "f13aa24a3da8c43c7225569f28c562979fa0e35a"
TASK = "pick_up_the_black_bowl_between_the_plate_and_the_ramekin_and_place_it_on_the_plate"
MODEL = "HuggingFaceTB/SmolVLM-256M-Instruct"
MODEL_SHA = "d039ab0d4b9311b617e8ffec1d06c8464364aeb3"
CAMERAS = ["agentview_rgb", "eye_in_hand_rgb"]
N_TRAIN, N_PILOT, N_TEST, SAMPLES = 16, 8, 16, 10
BATCH = 8
SEED = 73
PROMPT = (TASK.replace("_", " ").capitalize() + ". You see the scene and the wrist view. "
          "Which gripper command should the robot issue now? Answer 0 for open or 1 for close.")
ROOT = Path(__file__).resolve().parent / "runs" / "bowl"


def load_frames():
    path = hf_hub_download(DATA, f"libero_spatial/{TASK}_demo.hdf5",
                           repo_type="dataset", revision=DATA_SHA)
    # Split whole demonstrations before selecting observations. Never mix adjacent
    # frames from the same trajectory between the training and test sets.
    images, rows, commands = [], [], []
    with h5py.File(path, "r") as file:
        demos = file["data"]
        ids = np.random.default_rng(SEED).permutation(len(demos))[:N_TRAIN + N_PILOT + N_TEST]
        # Leave the eight pilot episodes out of this fresh evaluation.
        ids = np.concatenate([ids[:N_TRAIN], ids[N_TRAIN + N_PILOT:]])
        for i, demo_id in enumerate(ids):
            demo = demos[f"demo_{demo_id}"]
            actions = demo["actions"][:]
            for slot, t in enumerate(np.linspace(0, len(actions) - 1, SAMPLES, dtype=int)):
                pair = [Image.fromarray(demo[f"obs/{camera}"][t][::-1]) for camera in CAMERAS]
                images.append(pair)
                commands.append(actions[t])
                rows.append(dict(split="train" if i < N_TRAIN else "test", demo=int(demo_id),
                                 frame=int(t), slot=slot, close=int(actions[t, 6] > 0)))
    return images, rows, np.stack(commands)


def model_and_prompt(device):
    path = snapshot_download(MODEL, revision=MODEL_SHA,
                             allow_patterns=["*.json", "*.txt", "*.model", "*.safetensors", "*.jinja"])
    processor = AutoProcessor.from_pretrained(path)
    # The source frames are 128px. One 256px tile per camera keeps the Mac run small.
    processor.image_processor.do_image_splitting = False
    processor.image_processor.size = {"longest_edge": 256}
    processor.image_processor.max_image_size = {"longest_edge": 256}
    processor.image_seq_len = 16  # (256 / 16-pixel patch / 4x pooling)^2
    messages = [{"role": "user", "content": [
        {"type": "image"}, {"type": "image"}, {"type": "text", "text": PROMPT}]}]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
    choices = [processor.tokenizer.encode(c, add_special_tokens=False) for c in ("0", "1")]
    assert all(len(x) == 1 for x in choices)
    model = AutoModelForImageTextToText.from_pretrained(
        path, dtype=torch.float32, attn_implementation="sdpa").to(device).eval()
    model.requires_grad_(False)
    return model, processor, prompt, torch.tensor([x[0] for x in choices], device=device)


@torch.no_grad()
def encode(model, processor, prompt, images, device):
    # Cache the frozen visual features once. Each image pair belongs to one example.
    features = []
    for i in range(0, len(images), BATCH):
        pairs = images[i:i+BATCH]
        x = processor(text=[prompt] * len(pairs), images=pairs, return_tensors="pt").to(device)
        vision = model.model.get_image_features(
            x.pixel_values, x.pixel_attention_mask, return_dict=True).pooler_output
        assert vision.shape[1] == 16 and (x.input_ids[0] == model.config.image_token_id).sum() == 32
        features.append(vision.reshape(len(pairs), 32, -1).cpu())
        if i % 40 == 0:
            print(f"Encoded {i + len(pairs)}/{len(images)} camera pairs", flush=True)
    return x.input_ids[:1], torch.cat(features).to(device)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    auto = "mps" if torch.backends.mps.is_available() else (
        "cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--device", default=auto, choices=["mps", "cpu", "cuda"])
    parser.add_argument("--epochs", type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.epochs <= 50:
        parser.error("Choose 1 to 50 epochs.")
    start = time.perf_counter()
    ROOT.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(SEED)
    images, rows, actions = load_frames()
    n = N_TRAIN * SAMPLES
    y = torch.tensor([r["close"] for r in rows], device=args.device)
    truth = y[n:].cpu().numpy()
    print(f"{args.device} | {n} training and {len(truth)} test frames | two cameras")
    model, processor, prompt, choices = model_and_prompt(args.device)
    ids, features = encode(model, processor, prompt, images, args.device)
    # Restrict the next-token decision to the vocabulary entries for 0 and 1.
    output_weights = model.lm_head.weight.index_select(0, choices).detach()

    def scores(feat):
        hidden = model.model(input_ids=ids.expand(len(feat), -1),
                             image_hidden_states=feat, use_cache=False).last_hidden_state
        return hidden[:, -1] @ output_weights.T

    @torch.no_grad()
    def predict(feat):
        model.eval()
        return torch.cat([scores(b).argmax(-1) for b in feat.split(BATCH)]).cpu().numpy()

    training_y = y[:n].cpu().numpy()
    time_rule = (training_y.reshape(N_TRAIN, SAMPLES).mean(0) >= 0.5).astype(int)
    predictions = {
        "majority": np.full_like(truth, int(training_y.mean() >= 0.5)),
        "time_oracle": np.tile(time_rule, N_TEST),
        "base": predict(features[n:]),
    }
    # A separate readout sees the same image features, with the instruction fixed
    # by the single task. It predicts XYZ, three rotation controls and grip.
    x = features.cpu().numpy()
    weights, bias = fit_head(x[:n], actions[:n], ROOT / "head.npz")
    predicted = command(x[n:], weights, bias)
    predictions["numeric_head"] = (predicted[:, 6] > 0).astype(int)
    shuffled = np.random.default_rng(SEED).permutation(len(truth))
    predictions["head_shuffled"] = predictions["numeric_head"][shuffled]
    frozen_wrist = x[n:].copy()
    frozen_wrist[:, 16:] = x[0, 16:]
    predictions["head_fixed_wrist"] = (command(frozen_wrist, weights, bias)[:, 6] > 0).astype(int)
    def motion_error(pred):
        error = np.abs(actions[n:, :6] - pred[:, :6])
        return {"translation_mae":float(error[:, :3].mean()), "rotation_mae":float(error[:, 3:].mean())}
    errors = {"numeric_head":motion_error(predicted),
              "constant_mean":motion_error(actions[:n].mean(axis=0, keepdims=True))}
    print("Error in normalized LIBERO commands", errors, flush=True)
    # Patch only the last six language attention blocks. The image tower, language
    # backbone and output vocabulary stay frozen. This is a binary decision task.
    cfg = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.0, bias="none",
                     target_modules=r"model\.text_model\.layers\.2[4-9]\.self_attn\.[qv]_proj")
    adapter = get_peft_model(model, cfg)
    adapter.print_trainable_parameters()
    trainable = [p for p in adapter.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=0.0006)
    for epoch in range(args.epochs):
        model.train()
        losses = []
        for ix in torch.randperm(n).split(BATCH):
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(scores(features[ix]), y[ix])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            optimizer.step()
            losses.append(loss.detach())
        if epoch == 2:
            predictions["lora_3"] = predict(features[n:])
        print(f"Epoch {epoch+1} training loss {float(torch.stack(losses).mean()):.4f}", flush=True)
    predictions["adapted"] = predict(features[n:])
    # Wrong pictures matched to the same labels. A visual model should suffer.
    predictions["shuffled_pairs"] = predict(features[n:][shuffled])
    # Swap the current wrist view for one fixed training frame to assess reliance.
    fixed = features[n:].clone()
    fixed[:, 16:] = features[0, 16:]
    predictions["fixed_wrist"] = predict(fixed)
    adapter.save_pretrained(ROOT / "adapter", save_embedding_layers=False)
    result = dict(model=MODEL, revision=MODEL_SHA, dataset=DATA, data_revision=DATA_SHA,
                  task=TASK, device=args.device, epochs=args.epochs, seed=SEED,
                  train_frames=n, test_frames=len(truth), trainable=sum(p.numel() for p in trainable),
                  motion_errors=errors, scores={})
    for row, target in zip(rows, actions):
        row.update({f"action_{i}": round(float(val), 6) for i, val in enumerate(target)})
    for row, guess in zip(rows[n:], predicted):
        row.update({f"pred_{i}": round(float(val), 6) for i, val in enumerate(guess)})
    for key, guesses in predictions.items():
        counts = dict(correct=int((guesses == truth).sum()),
                      correct_open=int(((guesses == 0) & (truth == 0)).sum()),
                      correct_close=int(((guesses == 1) & (truth == 1)).sum()))
        result["scores"][key] = counts
        print(f"{key:16} {counts['correct']:3}/{len(truth)} gripper commands matched")
        for row, pred in zip(rows[n:], guesses):
            row[key] = int(pred)
    result["seconds_total"] = round(time.perf_counter()-start, 1)
    print(f"Elapsed {result['seconds_total']}s. Offline predictions only. No rollout.")
    (ROOT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    with (ROOT / "decisions.csv").open("w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=rows[-1].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
