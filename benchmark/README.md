# Versal-9B against Inkling on one bowl task

**Question** — Can the released [Versal-9B](https://huggingface.co/LatentVerseTech/versal9b/tree/ddce17e3543c4ed3877619afc312e7bdc8b34474) complete the same LIBERO task as Kratik Lodha's [Inkling-MuJoCo](https://huggingface.co/kratikl/Inkling-MuJoCo)?

A virtual Panda arm must move the black bowl between a plate and a ramekin onto the plate. We give both systems identical starting scenes and the same time limit. The simulator checks if the bowl reached the plate. Correctly guessing when to close the fingers earns no partial credit.

## Scores we can support

| Evidence | Correct placements | What it establishes |
|---|---:|---|
| [Kratik's published task 0 results](../results/inkling.json) | 49 / 50 | Inkling on this exact task. Trial 27 timed out. |
| [Local action replay](../results/inkling-replay.json) | 49 / 50 | All 50 outcomes and stopping steps match. We replayed the saved commands, without calling Inkling. |
| Inkling on the pilot starts 0, 1, 2 | 3 / 3 | The published traces succeed at steps 76, 74, 78 respectively. |
| Versal-9B on the pilot starts | Pending | Only actual checkpoint predictions count. A missing or interrupted run is unscored. |

The often quoted 92.85% covers 2,000 trials over 40 tasks. This comparison uses one task. Our earlier SmolVLM experiment used demonstration resets and a different MuJoCo release. Those results cannot be added to this table.

## What is held constant

The [reference environment](https://github.com/kratik1/inkling-libero/blob/eaaa2afeb13734ca7b84bcaf2f095f4b69ab7b05/inkling_libero/libero_env.py) uses hf-libero 0.1.5, robosuite 1.4.0, MuJoCo 3.3.2 and LIBERO Spatial task 0. Each trial starts from an official initial state, seed 0, ten settling steps and a limit of 220 policy steps. The model receives an updated scene view and wrist view. We score completion with the environment's done flag. [Reference CSV and commands](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/tree/26348aa682bbb4405d0c9ea7b0a214d162774ceb/evaluation/official) are pinned and verified by checksum.

## What differs

- Kratik trained on LIBERO demonstrations and used images and language to write action sequences. We test a released Versal checkpoint without additional LIBERO training. Its pretraining exposure to this task has not been established here.
- Versal additionally sees measured gripper pose, finger opening, camera calibration and a fixed first frame. Its camera convention differs from Inkling's. The adapter uses an upright optical frame. It maps the simulated single arm to the right arm and assumes 1 represents an open gripper.
- The [action decoder](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md) converts predictions to camera-relative targets. Our [adapter](geometry.py) uses live feedback to convert each target to six normalized motion values and an open/close command. The model predicts 50 targets. We try eight at a time, then observe again. The one-target-per-step choice, timing and hand orientation could affect transfer.
- The primary comparison measures two systems with their adapters. It cannot establish that one architecture is generally better. The next controlled test would change only the number of targets executed before looking again. Reserve the other starts until the configuration is fixed.

## Repeat the free checks

From a clone with uv, Git and Python 3.12, run the following in the repository root. Use a fresh label for each set. The setup downloads code, packages, public traces, scene assets and calibration files. It skips the full weights.

```sh
python3 -m benchmark.setup
.venv/bin/python -m unittest -v
.vendor/benchmark-venv/bin/python -m benchmark.bowl replay --all --label replay1
```

The unit test line assumes the original lab environment exists. Otherwise use the benchmark interpreter for the tests in this directory. On Linux use `python3 -m benchmark.setup --cuda` with a suitable CUDA driver, OSMesa and the packages listed in [cloud.sh](cloud.sh). The setup verifies a replay, sends a real starting observation through a **tiny random network** with the 9B action format, and checks the real calibration decoder. The small network cannot perform a meaningful task.

## Paid GPU pilot

[Hugging Face Jobs](https://huggingface.co/docs/hub/en/jobs-pricing) needs a funded account and separate CLI authorization. The lab's `.venv/bin/hf jobs hardware` showed $2.75/hour for one RTX PRO 6000 at preparation time. The preview prints the command without submitting it.

```sh
.venv/bin/python -m benchmark.pilot
```

The explicit paid option is `--submit`. It checks the quoted rate first. The job uses a 59-minute timeout, a fixed list of 12 source and setup files, three trials, one GPU, no private tokens inside the container, and no scheduled retries. Setup and the 38.10 GB download take part of that time. It prints a BENCHMARK_JSON record to job logs. Save those logs before deleting the job. See the [job script](cloud.sh) and [file list](pilot.py). Local dry-run checks cannot certify the remote GPU run will succeed.

## Self-hosted alternatives

After setup on a suitable machine, the following commands download and verify the full checkpoint, then run the pilot. The original weights use float32 storage. Versal loads the tensors as BF16. Budget at least 50 GB of free disk plus room for the environments.

```sh
SIM=.vendor/benchmark-venv/bin/python
GPU=.vendor/port-venv/bin/python
"$SIM" -m benchmark.worker download
"$SIM" -m benchmark.bowl versal9b --worker-python "$GPU" --device cuda:0 --trials 0 1 2 --label pilot
```

For an experimental Mac attempt replace `--device cuda:0` with `--device mps`. Start with a single trial. A 32 GB Mac uses shared memory and lacks NVIDIA CUDA. A successful tiny-network test does not prove the full checkpoint will fit or run efficiently. [LatentVerse's reference system](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/ENVIRONMENT.md) targets Linux and NVIDIA. We use the standard action path, with optional optimized attention disabled when FlashAttention is unavailable. Raw timing should not be compared to their optimized latency. Upstream model code and weights are subject to LatentVerse's CC BY-NC 4.0 terms.
