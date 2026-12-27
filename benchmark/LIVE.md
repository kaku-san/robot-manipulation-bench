# Could live Astra supervision help Versal-9B place the bowl?

[Follow the timing investigation](APPROACH.md) to see why the hand arrived so late and what happened when we copied Inkling’s grip timing.

**Both versions placed 0 of 3 bowls.** With GPT-6.3 Astra supervising, the gripper switched between open and close 6 times across the three trials, down from 55. The bowl ended an average of 3.32 cm closer to the plate. All six attempts reached the 220-step limit.

[Watch the 39-second comparison](../results/paired/comparison.mp4) · [Measurements and contacts](../results/paired/measurements.json) · [Training record](../results/paired/fit.json) · [Hugging Face job](https://huggingface.co/jobs/kakusanjain/6b30060db24e6835cb6d2e96)

## Watch the hand and the bowl separately

Start at **00:12**. In the left panel, Kratik's published Inkling commands have already placed the bowl. In the middle, the bowl is back on the table. On the right, both fingertips are touching the bowl and the arm has lifted it **11.29 cm**. It started 11.69 cm horizontally from the plate center and finished 11.52 cm away. Almost all the visible progress was upward. The robot still needed to move sideways and lower the bowl.

| Trial in video | Final gap, solo | Final gap, supervised | Gripper switches, solo → supervised | Where the supervised bowl ended |
|---|---:|---:|---:|---|
| 0 · 00:00 | 13.25 cm | 11.52 cm | 13 → 1 | In the air, short of the plate |
| 1 · 00:13 | 14.12 cm | 8.44 cm | 27 → 1 | Still lifted 7.88 cm at timeout |
| 2 · 00:26 | 13.87 cm | 11.33 cm | 15 → 4 | Back on the table after touching the plate at step 179 |
| **Mean distance / total switches** | **13.75 cm** | **10.43 cm** | **55 → 6** | **0/3 placements in both runs** |

Gap measures the horizontal distance between the two centers. A switch is a change in the command sent to the fingers. The simulator checks placement separately. A bowl can touch the plate's edge without satisfying that check.

## Who made each decision?

1. **Versal alone** saw the goal, initial scene, current scene, wrist camera and hand state. It predicted 50 hand targets at a time. The controller used four before Versal looked again.
2. **Versal with Astra** used the same adapter, starts, random seeds, controller, four-step interval and limit. At five pauses a separate GPT-6.3 Astra session reviewed fresh scene and wrist views, finger opening and the last grip command. I relayed each batch of choices through the authenticated job connection while the simulation waited. The reviewer received no object coordinates, scores or reference actions.
3. **Astra chose an instruction and a grip rule.** For example, “hold once closed” waits for Versal to request a grasp, then prevents reopening until the next review. Changing the instruction also resets the starting picture for that subtask. Versal still chose the arm movements from the resulting views. No weights changed during the trials.
4. **Robosuite controlled the virtual arm.** MuJoCo simulated movement and contact. LIBERO checked whether the black bowl between the plate and ramekin was on the plate. These were official starting states 0–2 of LIBERO Spatial task 0.

The links show exactly what the reviewer saw. Each row is one trial. The first pair of views is eight steps earlier than the second pair.

| After step | Trials 0 and 1 | Trial 2 |
|---|---|---|
| [48](../results/paired/review-48.png) and [88](../results/paired/review-88.png) | Keep the original task. Hold once closed. | Same |
| [128](../results/paired/review-128.png) | Keep the original task and close the fingers. | Open, withdraw and retry. |
| [168](../results/paired/review-168.png) | Carry the bowl over the plate. Keep closed. | Grasp the rim. Hold once closed. |
| [208](../results/paired/review-208.png) | Continue carrying. Keep closed. | Open, withdraw and retry. |

[Instructions and allowed choices](../results/paired/review-instructions.txt) · [Solo results](../results/paired/solo-report.json) · [Astra decisions and timing](../results/paired/astra-report.json)

**What can we credit to Astra?** This comparison measures the combination of visual reviews, grip rules and changed instructions. The [earlier replay](SUPERVISION.md) showed that a simple rule could reproduce Astra's finger decisions on the old recordings. We did not run a separate rule-only control on these new live trials. Three familiar scenes are useful for finding mistakes and too few to establish a general advantage.

## What changed in training?

We kept the [released Versal-9B weights](https://huggingface.co/LatentVerseTech/versal9b/tree/ddce17e3543c4ed3877619afc312e7bdc8b34474) fixed and trained a fresh rank-16 LoRA adapter. Those 344,672 adjustable numbers modify five parts of the movement generator. Both live runs used the same saved adapter.

| Setting | [First fine-tune](TUNING.md) | This experiment |
|---|---:|---:|
| Training demonstrations / separate validation demonstrations | 41 / 4 | 41 / 4 |
| Distinct starting frames sampled over eight passes | 531 | 4,109 |
| Examples seen / training updates | 4,248 / 536 | 4,248 / 536 |
| Weight of a gripper error relative to one other movement channel | 1× | 3× |
| Prediction error on held-out recordings, lower is better | 0.05411 | 0.05403 |
| Movements executed before looking again | 8 | 4 |
| Average closest horizontal gap without supervision | 8.33 cm | 12.70 cm |

We shifted the starting frame on each pass through the demonstrations. Pass eight had the lowest validation error on 49 fixed examples. The restored adapter reduced that error by 37.7% from the base model's 0.08677. This is almost the same error as the first adapter. The new solo run actually stayed farther from the plate on average. We changed training and movement timing together, so the comparison cannot separate those effects. No new expert corrections were available to teach recovery, and the demonstrations used the full task instruction.

**The next question is why the hand closes so late.** Both live versions first requested a close on steps 103, 112 and 104. The successful Inkling recordings did so on steps 40, 38 and 36. A useful follow-up would keep this adapter fixed and restore the eight-step interval. Measure the first close, first secure lift, horizontal travel and placement before paying for more training. Separately, compare a fixed hold rule with live Astra at the same interval.

## Time, cost and verification

One [RTX PRO 6000 job](https://huggingface.co/jobs/kakusanjain/6b30060db24e6835cb6d2e96) ran for **36 min 21 s** on December 26, 2026 UTC. The displayed Hugging Face credit balance fell by **$1.71**. The displayed GPU usage total increased by $1.70. These account displays differ by one cent. The run used an [authenticated job port](https://huggingface.co/docs/hub/en/jobs-pricing#exposed-ports) and no separately billed OpenAI API calls.

| Stage | Wall time |
|---|---:|
| Training and validation | 15 min 49 s |
| Three solo trials | 6 min 32 s |
| Three supervised trials | 8 min 03 s, including 1 min 44 s waiting for reviews |
| Setup, loading and other overhead | About 5 min 57 s |

Each group made 165 Versal requests. The median response took 2.03 seconds in each. The simulator paused for model responses. The video shows 20 simulated steps per second and omits these waits.

We verified the adapter checksum against both reports and the five camera sheets against their recorded checksums. The two conditions sent identical commands through the first 48 steps in all three trials. Local replay reproduced all outcomes and stopping steps. Rise and gap measurements agreed with the cloud results within 0.02 cm. [Kratik's published C1 commands](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/tree/26348aa682bbb4405d0c9ea7b0a214d162774ceb/evaluation/official) placed 3/3 at steps 76, 74 and 78. We replayed those recordings here. Fresh Inkling inference and its training cost are outside this run.

[Job code](paired.py) · [Solo commands](../results/paired/solo-commands.json) · [Supervised commands](../results/paired/astra-commands.json) · [Replay checks](replay_pair.py)

From the [prepared simulator environment](README.md#repeat-the-free-checks), the following command reproduces the measurements locally. Add `--movie` to regenerate the video. It does not submit a job.

```sh
.vendor/benchmark-venv/bin/python -m benchmark.replay_pair results/paired
```

The adapter is stored locally under `runs/versal/paired/6b30060db24e6835cb6d2e96/adapter.safetensors`. Its checksum is in the training record. Model files are excluded from Git.
