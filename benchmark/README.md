# Versal-9B against Inkling on one bowl task

This page covers the original model. The [fine-tuning report](TUNING.md) and [three-way replay](../results/tuned-comparison.mp4) show what changed after training on 41 bowl demonstrations.

**Question** — Can the released [Versal-9B](https://huggingface.co/LatentVerseTech/versal9b/tree/ddce17e3543c4ed3877619afc312e7bdc8b34474) complete the same LIBERO task as Kratik Lodha's [Inkling-MuJoCo](https://huggingface.co/kratikl/Inkling-MuJoCo)?

A virtual Panda arm must move the black bowl between a plate and a ramekin onto the plate. We give both systems identical starting scenes and the same time limit. The simulator checks if the bowl reached the plate. Correctly guessing when to close the fingers earns no partial credit.

## What happened

[Watch the 39-second comparison](../results/versal-vs-inkling.mp4). Pause at 00:08.5. On the right, Versal has raised the target bowl 8.43 cm. On the left, Inkling has already reached the goal. The most important difference in this trial was horizontal movement. Versal never brought the center of the bowl closer than 10.57 cm to the center of the plate.

| Official start | Inkling result | Versal-9B result | Versal peak bowl rise | Versal final horizontal distance to plate center |
|---|---|---|---:|---:|
| 0 | Placed at step 76 | Timed out at 220 | 8.43 cm | 10.73 cm |
| 1 | Placed at step 74 | Timed out at 220 | 0.32 cm | 13.59 cm |
| 2 | Placed at step 78 | Timed out at 220 | 1.15 cm | 15.97 cm |

On the last two starts the target bowl barely rose. The three failures look different. A higher score will require both a reliable grasp and enough motion toward the plate. We cannot tell from these trials alone whether the main problem is the policy, the camera and hand conventions, the timing of the commands, or differences in training data.

The [Hugging Face job](https://huggingface.co/jobs/kakusanjain/6b2ff48eb24e6835cb6ce9b0) completed on one RTX PRO 6000 using [this code revision](https://github.com/kaku-san/robot-manipulation-bench/tree/46563a4/benchmark). Hugging Face reported 7 min 43 s running, including setup and model download, and billed **$0.41**. The three simulated runs took 85.70, 64.42 and 64.41 seconds of wall time. A call to the model worker took a median of 2.00 seconds across 84 requests, including data transfer. The simulation waits for each reply. The video shows simulation time. We do not have comparable Inkling inference timings from this GPU.

[Cloud results](../results/versal-pilot.json) · [660 Versal control commands](../results/versal-actions.json) · [Local measurement of all six runs](../results/versal-replay.json)

## Which results are comparable?

| Evidence | Correct placements | What it establishes |
|---|---:|---|
| [Kratik's published task 0 results](../results/inkling.json) | 49 / 50 | Inkling on this exact task. Trial 27 timed out. |
| [Local action replay](../results/inkling-replay.json) | 49 / 50 | All 50 outcomes and stopping steps match. We replayed the saved commands, without calling Inkling. |
| Inkling on the pilot starts 0, 1, 2 | 3 / 3 | The published traces succeed at steps 76, 74, 78 respectively. |
| [Versal-9B on starts 0, 1, 2](../results/versal-pilot.json) | 0 / 3 | All three completed the 220-step budget. Every local replay matched the cloud outcome and stopping step. |
| [Fine-tuned Versal-9B on starts 0, 1, 2](../results/tuned-pilot.json) | 0 / 3 | The bowl got closer in all three starts. Each attempt reached the 220-step limit. |

The often quoted 92.85% covers 2,000 trials over 40 tasks. This comparison uses one task. Our earlier SmolVLM experiment used demonstration resets and a different MuJoCo release. Those results cannot be added to this table.

## What is held constant

The [reference environment](https://github.com/kratik1/inkling-libero/blob/eaaa2afeb13734ca7b84bcaf2f095f4b69ab7b05/inkling_libero/libero_env.py) uses hf-libero 0.1.5, robosuite 1.4.0, MuJoCo 3.3.2 and LIBERO Spatial task 0. Each trial starts from an official initial state, seed 0, ten settling steps and a limit of 220 policy steps. The model receives an updated scene view and wrist view. We score completion with the environment's done flag. [Reference CSV and commands](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/tree/26348aa682bbb4405d0c9ea7b0a214d162774ceb/evaluation/official) are pinned and verified by checksum.

## What differs

- Kratik trained on LIBERO demonstrations and used images and language to write action sequences. We test a released Versal checkpoint without additional LIBERO training. Its pretraining exposure to this task has not been established here.
- Versal additionally sees measured gripper pose, finger opening, camera calibration and a fixed first frame. Its camera convention differs from Inkling's. The adapter uses an upright optical frame. It maps the simulated single arm to the right arm and assumes 1 represents an open gripper.
- The [action decoder](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md) converts predictions to camera-relative targets. Our [adapter](geometry.py) uses live feedback to convert each target to six normalized motion values and an open/close command. The model predicts 50 targets. We try eight at a time, then observe again. The one-target-per-step choice, timing and hand orientation could affect transfer.
- The primary comparison measures two systems with their adapters. Three starts on one task cannot establish that one architecture is generally better.

## What to try next

We checked the conversion from camera targets to arm commands separately. The [control test](test_geometry.py) turns Kratik's successful commands into camera targets using the simulator's controller, then feeds those targets through our adapter. All three still finished at the same steps. This verifies the arithmetic for known targets. It leaves open whether Versal predicts targets with the intended wrist alignment and timing.

The [fine-tuning run](TUNING.md) kept the interval at eight movements per camera update. A separate test could keep the three starts and trained weights fixed and compare eight movements per update with four. At 20 simulator steps per second, that changes the observation interval from 0.4 to 0.2 simulated seconds. Track placements, peak bowl height, closest horizontal distance and compute per attempt. Faster feedback could help recover from a poor grasp. It could also interrupt a useful movement. Keep starts 3–49 for evaluating the chosen settings later.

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

The explicit paid option is `--submit`. It checks the quoted rate first. The job uses a 59-minute timeout, a fixed list of 12 source and setup files, three trials, one GPU, no private tokens inside the container, and no scheduled retries. Setup and the 38.10 GB download take part of that time. It prints numbered action blocks and a BENCHMARK_JSON record to job logs. Save those logs before deleting the job. See the [job script](cloud.sh) and [file list](pilot.py).

## Check the results without renting a GPU

The [collector](collect.py) checks task IDs, simulator and model versions, reference outcomes, control bounds, sample counts and scores. It ignores the preliminary replay. Pass a saved job log to recreate the two result files. Skip this first command when using results already in the repository.

```sh
.venv/bin/python -m benchmark.collect runs/versal/cloud-pilot.log
.vendor/benchmark-venv/bin/python -m benchmark.replay --movie
```

The [replay](replay.py) needs the simulator and the public Inkling traces from setup. It repeats the recorded commands without calling a model, then checks that every outcome and stopping step matches. The movie uses FFmpeg and runs at 20 simulated steps per second. A finished trial holds its final frame. The replay measures the height of the target bowl relative to its starting height and the horizontal distance between bowl and plate centers. These measurements help explain a score. Only LIBERO's success condition determines a placement.

## Self-hosted alternatives

After setup on a suitable machine, the following commands download and verify the full checkpoint, then run the pilot. The original weights use float32 storage. Versal loads the tensors as BF16. Budget at least 50 GB of free disk plus room for the environments.

```sh
SIM=.vendor/benchmark-venv/bin/python
GPU=.vendor/port-venv/bin/python
"$SIM" -m benchmark.worker download
"$SIM" -m benchmark.bowl versal9b --worker-python "$GPU" --device cuda:0 --trials 0 1 2 --label pilot
```

For an experimental Mac attempt replace `--device cuda:0` with `--device mps`. Start with a single trial. A 32 GB Mac uses shared memory and lacks NVIDIA CUDA. A successful tiny-network test does not prove the full checkpoint will fit or run efficiently. [LatentVerse's reference system](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/ENVIRONMENT.md) targets Linux and NVIDIA. The pilot uses the upstream baseline inference path, with CUDA graph capture and optional FlashAttention disabled. Timing includes the worker interface and cannot be compared directly with optimized inference latency. Upstream model code and weights are subject to LatentVerse's CC BY-NC 4.0 terms.
