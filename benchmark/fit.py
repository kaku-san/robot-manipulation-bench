"""Bowl-only LoRA training on Versal's action expert. Does not read evaluation actions."""
import argparse
import json
import math
from pathlib import Path
import random
import time
import numpy as np
import torch
from . import adapter, flow, inkling, worker

SEED = 712
LR = 4e-4
PASSES = 8
BATCH = 8
STRIDE = 8
PATIENCE = 2


def run(engine, training, validation, folder, deadline, *, passes=PASSES, batch=BATCH, smoke=False,
        gripper_weight=1., rotate_starts=False):
    gripper_weight = flow.check_gripper_weight(gripper_weight)
    torch.manual_seed(SEED)
    rng = random.Random(SEED)
    device = engine.device
    gpu = device.type == "cuda"
    trainable = adapter.attach(engine)
    n = sum(p.numel() for p in trainable.parameters())
    if not smoke and (n != 344672 or len(training) != 531 or len(validation) != 49):
        raise ValueError(f"Unexpected setup: {n} parameters, {len(training)} train, {len(validation)} val")
    params = list(trainable.parameters())
    opt = torch.optim.AdamW(params, lr=LR, betas=(.9, .95), weight_decay=.01)
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "adapter.safetensors"
    if path.exists():
        raise FileExistsError(path)
    record = dict(revision=worker.REV, schema=adapter.SCHEMA, trainable=n, seed=SEED, lr=LR,
                  rank=adapter.RANK, batch=batch, stride=STRIDE, train_windows=len(training),
                  val_windows=len(validation), text_dropout=.1, epochs=[])
    # Keep the default job's exact record schema. Custom fits are separate experiments.
    if gripper_weight != 1.:
        record["gripper_weight"] = gripper_weight
    if rotate_starts:
        record["rotate_starts"] = True
    print("FIT_CONFIG", json.dumps(record), flush=True)
    # Only the visual/text prefix is frozen. Reuse a bounded number of those
    # states across passes. The action decoder receives fresh noise each time.
    cache = {}
    def context(s, drop):
        key = (int(s["episode"]), int(s["frame"]), drop)
        if key in cache:
            return cache[key]
        ctx = flow.prefix(engine, s["first"], s, None if drop else inkling.INSTRUCTION)
        if gpu and not rotate_starts and not drop and torch.cuda.memory_allocated(device) < 60 * 2**30:
            cache[key] = ctx
        return ctx

    @torch.no_grad()
    def validate():
        # Always unweighted, with the same noise samples and frames at every checkpoint.
        scores = []
        with torch.random.fork_rng(devices=[device.index or 0] if gpu else []):
            for j in range(len(validation)):
                s = validation[j]
                c = context(s, False)
                torch.manual_seed(61000 + j)
                scores.append(float(flow.loss_from_prefix(engine, c, s["actions"], s["mask"])))
        result = float(np.mean(scores))
        if not math.isfinite(result):
            raise ValueError("Invalid validation loss")
        return result

    start = time.monotonic()
    record["initial_val"] = validate()
    print("FIT_BASELINE", record["initial_val"], flush=True)
    best, stale, updates, seen = float("inf"), 0, 0, 0
    total = math.ceil(len(training) / batch) * passes
    record["stop"] = "planned_passes"
    for epoch in range(1, passes+1):
        if rotate_starts:
            training.rotate_starts(epoch - 1)
        order = list(range(len(training)))
        rng.shuffle(order)
        values = []
        for offset in range(0, len(order), batch):
            if time.time() >= deadline:
                record["stop"] = "evaluation_reserve"
                break
            ids = order[offset:offset+batch]
            opt.zero_grad(set_to_none=True)
            for j in ids:
                s = training[j]
                c = context(s, rng.random() < .1)
                loss = flow.loss_from_prefix(engine, c, s["actions"], s["mask"],
                                             gripper_weight=gripper_weight)
                (loss / len(ids)).backward()
                values.append(float(loss.detach()))
            if not updates:
                gradients = {name:float(m.b.grad.norm()) if m.b.grad is not None else 0.
                             for name,m in trainable.items()}
                print("FIT_GRADIENTS", json.dumps(gradients), flush=True)
                if not all(math.isfinite(v) and v > 0 for v in gradients.values()):
                    raise RuntimeError("An action adapter received no usable gradient")
            torch.nn.utils.clip_grad_norm_(params, max_norm=1., error_if_nonfinite=True)
            opt.param_groups[0]["lr"] = LR * min(1., (updates+1)/10) * (1 - .9*updates/total)
            opt.step()
            updates += 1
            seen += len(ids)
            if updates == 1 or updates % 20 == 0:
                print("FIT_PROGRESS", updates, "updates", seen, "windows",
                      round(time.monotonic()-start,1), "seconds",
                      round(torch.cuda.max_memory_allocated()/2**30,2) if gpu else 0,
                      "peak GiB", flush=True)
        if not values:
            break
        score = validate()
        progress = dict(epoch=epoch, updates=updates, seen=seen, train=float(np.mean(values)), val=score,
                        elapsed=round(time.monotonic()-start, 1))
        print("FIT_EPOCH", json.dumps(progress), flush=True)
        record["epochs"].append(progress)
        if score < best:
            best, stale = score, 0
            record.update(selected=epoch, sha256=adapter.save(trainable, path))
        else:
            stale += 1
        if record["stop"] == "evaluation_reserve":
            break
        if stale >= PATIENCE:
            record["stop"] = "validation_patience"
            break
    if not updates or adapter.restore(trainable, path) != record["sha256"]:
        raise ValueError("No verified trained checkpoint")
    cache.clear()
    if gpu:
        torch.cuda.empty_cache()
    record["restored_val"] = validate()
    record["peak_gib"] = round(torch.cuda.max_memory_allocated()/2**30, 3) if gpu else None
    record["elapsed"] = round(time.monotonic()-start,1)
    print("FIT_JSON", json.dumps(record, separators=(",",":")), flush=True)
    (folder / "fit.json").write_text(json.dumps(record, indent=2)+"\n")
    return record


def main():
    from .finetune_data import Dataset
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("runs/versal/finetune"))
    p.add_argument("--output", type=Path, default=Path("runs/versal/trained"))
    p.add_argument("--deadline", type=int, required=True)
    p.add_argument("--gripper-weight", type=flow.check_gripper_weight, default=1.,
                   help="Relative training weight for right gripper errors (default 1). "
                        "Validation always weights all active dimensions equally.")
    p.add_argument("--rotate-starts", action="store_true",
                   help="Cycle through eight start offsets across eight training passes")
    args = p.parse_args()
    train = Dataset(str(args.data), split="train", stride=STRIDE)
    val = Dataset(str(args.data), split="validation", stride=STRIDE)
    engine = worker.load(worker.CHECKPOINT, "cuda:0")
    run(engine, train, val, args.output, args.deadline, gripper_weight=args.gripper_weight,
        rotate_starts=args.rotate_starts)


if __name__ == "__main__":
    main()
