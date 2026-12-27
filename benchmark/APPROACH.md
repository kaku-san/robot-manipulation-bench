# Why did Versal wait until step 103 to close?

**The hand took longer to reach the bowl.** At step 40, the center of Inkling’s gripper was about 2 cm above the bowl center. Our latest Versal-9B hand was still about 32 cm above it. When each system finally asked its fingers to close, the two hands were at similar heights.

[Watch the three recordings](../results/paired/comparison.mp4) · [Replay measurements](../results/approach/audit.json) · [Training and reference checks](../results/approach/reference.json)

![Three height traces for each official start. The latest Versal rises before descending and reaches the bowl last.](../results/approach/height.png)

## Where the extra steps went

One step is one command to the virtual robot. There are 20 steps in a simulated second. The simulator pauses when the model is thinking. Faster GPU hardware can reduce the wait on your clock without changing the robot's step count.

| Measurement on starts 0, 1 and 2 | Kratik’s Inkling C1 | Earlier Versal | Latest Versal |
|---|---:|---:|---:|
| First close request by trial | 40, 38, 36 | 66, 66, 54 | 103, 112, 104 |
| First step within 8 cm of bowl center | 38, 38, 35 | 46, 46, 47 | 94, 104, 101 |
| Mean height above bowl center at step 40 | 2.03 cm | 8.68 cm | 31.93 cm |
| Mean height one step before each first close | 4.23 cm | 4.83 cm | 5.06 cm |
| Mean 3D distance traveled before closing | 43.64 cm | 44.15 cm | 57.69 cm |
| Distance traveled per step before closing | 1.18 cm | 0.72 cm | 0.55 cm |
| Bowl placements | 3/3 | 0/3 | 0/3 |

We used the midpoint of the gripper recorded at the simulator’s grip site. Path length adds the 3D movement on each step up to the frame before the first close. Speed pools the total path and total steps. A first close is a **request**. In trial 0, Inkling asked at step 40 and both fingertip pads touched the bowl at step 51.

The 8 cm marker is a convenient way to describe the approach. It is independent of the success rule. The hand reached this marker about 63 steps later on average, accounting for most of the 68-step delay in asking to close. Using a 10 cm marker gives the same conclusion. First contact between any gripper part and the bowl also came late, at steps 95, 107 and 104 for Versal versus 41, 40 and 38 for Inkling.

## What happened when we copied Inkling’s timing?

I reran the [same six arm commands per step](../results/paired/solo-commands.json) in MuJoCo and changed only the finger command. In each test the fingers stayed closed from the chosen step onward. This isolates a simple timing change on saved movements. A live model might respond differently to the altered camera views.

| Start closing at | Peak bowl rise on trials 0, 1 and 2 | Placed |
|---|---|---:|
| Inkling’s steps 40, 38, 36 | 0.54, 0.35, 0.01 cm | 0/3 |
| Versal’s steps 103, 112, 104 | 4.86, 1.29, 0.02 cm | 0/3 |

With the earlier timing, the fingers closed in empty space. In all three replays the bowl rose less than 0.6 cm, and the two fingertip pads never touched the bowl at the same time. In the original [live Astra test](LIVE.md), both Versal versions used the same arm and finger commands through the first close. Astra first reviewed the scene after step 48, by which point Inkling had already requested a grasp in every trial.

## What Kratik did differently

| Design decision | [Inkling-MuJoCo](https://huggingface.co/kratikl/Inkling-MuJoCo/blob/main/METHODOLOGY.md) | Our [latest Versal fit](LIVE.md) |
|---|---|---|
| Training examples | Eight passes over 259,226 frames across 1,604 demonstrations on 40 tasks, including these 41 bowl demonstrations | Only those 41 bowl demonstrations. We rotated the starting views over eight passes, giving 4,248 training examples across 4,109 distinct starting frames. |
| What the model predicts | Eight steps of the simulator’s seven commands, written as numbers | 50 target hand poses and finger openings. Our controller calculates how to move from the current pose to each target. |
| How it chooses a movement | C1 asks for eight plans every two steps. It combines votes for the same moment, using the median for each arm command and a majority vote for the fingers. | One plan every four steps. We follow its first four targets, discard the remaining 46 and ask again. An opening below 0.5 requests close. |
| How to choose a checkpoint | Task completion on separate development scenes | Prediction error on held-out demonstrations |

**Does combining plans explain the whole difference?** Kratik also published a [second configuration](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/tree/26348aa682bbb4405d0c9ea7b0a214d162774ceb/evaluation/official/run2_libero4_v1_ckpt8104) using the same weights. It used 16 samples per call and executed four steps without combining successive calls. I checked the actual executed portions of those records. It first closed at 40, 37 and 35. Across all 50 starts of this bowl task, both configurations scored 49/50. Combining plans across time was unnecessary for early closing in his setup. The experiment leaves the effects of training, action encoding and sampling intertwined.

**Did we teach Versal to wait?** The 41 demonstrations first requested close at a median of step 38, with a range of 30–51. By step 32 every demonstration had lowered the hand, by 16.82 cm on average. Our latest policy raised it by 4.43 cm on average. I decoded every valid target in the 4,109 training windows and compared it to the source command. The 155,225 entries overlap. Every grip matched. The largest normalized arm error was below 0.000003. That rules out a simple sign reversal or offset in conversion, while leaving open how well the model learned the examples.

## What to fix first

Most of the evidence points to the approach. In the first 32 steps, Versal’s translation request got smaller at **20 of 21** new plans. On average the command strength dropped 57% at each boundary. For example, across steps 9–32 the four positions in a plan averaged 0.36, 0.51, 0.65 and 0.85. Inkling stayed near 1.05 throughout those same four-step groups. These are lengths of normalized movement requests. Actual travel is shown in the first table.

One possibility is that we repeatedly restart the slow beginning of a reach and throw away the more decisive part. The earlier adapter took eight steps per plan and reached the bowl sooner. Its training also differed. We saved only executed commands from those jobs, so we cannot recover what steps 5–50 of the latest plans would have done.

1. **Keep the latest adapter fixed.** Compare four and eight steps per plan on the same starts, with Astra off. Save the complete predictions. Check whether each new plan pushes an already predicted descent or grasp further into the future. Score placement as well as approach time, contact, lift and final gap.
2. **Test the unused arm separately.** We train only the Panda’s right-arm channels. The original sampler also generated values for the absent arm. The new optional `--right-only` switch uses [Versal’s native mask](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/modeling/bagelvla/bagel.py#L82-L97) to keep those unused channels consistent with training. I checked this on a tiny CPU test model with a real simulation frame. Its effect on 9B performance is unknown.
3. **Let the recordings decide the next change.** If useful later targets are regularly discarded, compare overlapping plans for the same future step. If all 50 targets already aim too high, inspect predictions on recorded training views and prioritize learning the first few movements from every frame. Check whole placements on separate development starts before promoting a checkpoint. Keep fresh scenes for the final test.

## Reproduce the audit

The [timing audit](approach.py) replays 12 saved traces and six modified finger sequences using the [prepared LIBERO environment](README.md#repeat-the-free-checks). The [reference check](approach_reference.py) uses the existing [training cache](TUNING.md), pinned upstream decoder, PyArrow and Kratik’s public control log. The local checks incurred no new GPU charges.

```sh
.vendor/benchmark-venv/bin/python -m benchmark.approach
PYTHONPATH=.vendor/ft-data-env .vendor/port-venv/bin/python -m benchmark.approach_reference
.venv/bin/python -m benchmark.approach_plot
```

The next **live 9B test remains unrun**. On a provisioned simulator host with the same adapter, use the [bowl runner](bowl.py) with `--timing-audit`, once with `--chunk 4` and once with `--chunk 8`, using distinct output labels. Shared simulated times use matching random seeds. Each `plans-TRIAL.npz` keeps the observation step, seed, sensed pose and all 50 decoded targets per query. Keep those files with the report before shutting down a temporary machine. In the report, `first_proposed_close` gives the earliest step requested by each plan, including unused targets. `first_close_step` gives the first command actually applied.
