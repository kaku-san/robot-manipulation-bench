# Phase 10 · How high should the hand grip the cup?

[![Two views of the same cup, before and after the grip change](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/ten/cover.jpg)](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/comparison.mp4)

[Watch the 48-second film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/comparison.mp4) · [Every recording](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/VIDEOS.md) · [Full findings](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/README.md) · [Data](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/ten/results) · [Credits](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/CREDITS.md)

**Across the same 100 LitchiCore scenes, the local controller went from 53 to 72 verified transfers.** Its cup score went from 13 to 33 out of 50. Its bottle score went from 40 to 39 out of 50 with the bottle rule unchanged. On **20 fresh cup positions** the local controller improved from **5 to 18 verified transfers**.

[![Results from Phase 1 through 10](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/ten/results/phase-by-model.png)](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/ten/results/phase-by-model.png)

| Local policy | P9 verified | P10 verified | Bottles / 50 | Cups / 50 | P10 clean | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local | 53 | **72** | 39 | 33 | 93 | 24 | 5 |
| Public skills | 48 | **75** | 39 | 36 | 95 | 31 | 4 |
| Public + π0.5 examples | 48 | **70** | 37 | 33 | 94 | 28 | 6 |
| Public + Versal-9B examples | 49 | **70** | 31 | 39 | 95 | 27 | 6 |
| Public + Versal-16B examples | 49 | **74** | 36 | 38 | 96 | 30 | 5 |

Both phases used LitchiCore for this comparison. Each row covers 100 starts. A clean landing counts once the item settles upright with no tip, drop or bead loss. A verified transfer also requires a deliberate release, withdrawal and no further finger contact. Gained and lost count the starts that changed verdict. The five controllers share the same hand and sensing code. Model names identify archived training examples. **No live Astra or large VLA ran in Phase 9 or 10.**

## What did Public Skills learn?

We programmed the robot to track the object, choose a grip point, lift, carry, set down and withdraw. **Public Skills** adds 24 numbers fitted from 301 public demonstrations. They help the hand decide when to wait before closing, how fast to carry and when to start lowering. The robot still works out where to reach from the camera.

The programmed controller verified **72/100** transfers. With those learned settings it verified **75/100** on the same starts. A separate test changed only the programmed cup grip and went from **5/20 to 18/20**. [See what we trained, what we hardcoded and why 95 clean landings counted as 75 verified transfers](PUBLIC_SKILLS.md).

## What changed in the robot

On a cup estimated at 95 mm tall, the original hand aimed 57 mm above the table. The new hand aims 72 mm up, 23 mm below the rim. This leaves more room for the palm. The fingers still have to be aligned within 4 mm before closing. The camera estimates the height on each approach. No coordinates from the scoring program are given to the hand.

The project changed this rule after studying the earlier failures. The 100 scenes are reused. We also repeated 18 older scenes per controller for continuity. The [paired table](results/paired.csv) labels those as anchor and keeps all 90 attempts out of the headline scores. The [earlier LitchiCore run](../litchi/results/README.md) and the [original Mac study](../nine/README.md) have different baselines.

## The strongest evidence comes from fresh cups

| Local grip | Lifted | Clean | Verified | Fine-alignment steps too high | Trials touching the top 4 mm of the wall |
|---|---:|---:|---:|---:|---:|
| Previous | 8/20 | 7/20 | 5/20 | 3,561 | 1 |
| Revised | 20/20 | 19/20 | 18/20 | 31 | 3 |

On 13 starts the revision turned a failure into a verified transfer. None went the other way. These were the same 20 new simulated cup positions for each rule. High steps count repeated 50 ms control decisions, so a stuck hand can contribute hundreds of steps. Rim contacts still occurred and were more frequent by this definition.

- **H01** shows why the fingers stayed open. The old target was about 55.7 mm. The hand hovered at about 61.1 mm, outside tolerance. The revised target was about 69.9 mm. [Previous](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/videos/prior-019-local.mp4) · [Revised](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/videos/revised-019-local.mp4)
- **H12** passed the lift and hold checks, then lost its grip. [Watch the carry failure](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/videos/revised-043-local.mp4)
- **H16** landed cleanly after contact was lost while lowering. The hand never confirmed a deliberate release. [Watch the landing](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/videos/revised-051-local.mp4)

[Fresh results](results/holdout.csv) · [Height traces](results/height-traces.csv) · [Method and reproduction](METHODS.md)

## How to read the scores

**Public skills** recorded the highest observed verified total, **75/100**. A ranking of the parent models cannot be inferred from this. Each controller ran once per scene. The three demonstration mixtures reuse success traces from earlier complete systems, including local corrections and some supervision. Two variants share the public bottle parameters.

Across the five sets of 100 attempts there were 500 lifts. Of 473 clean landings, 112 lacked a verified release. In 82 of these the controller never issued a release event, and in 30 the fingers touched the item again after clearance. These are repeated views of the same scenes, so they are not 500 independent tests. The public-skills controller scored 75, just one above the 16B-example variant. The 9B-example variant led on cups (39/50) but scored 31/50 on bottles. The next control problem is keeping the grip through lowering and withdrawing without another touch.

The eight Phase 9 videos are **new replays** of the previous local rule. Previously we saved only scores and fingerprints. None of the eight reproduced a bit-identical action stream. Six reproduced the archived verification outcome. B11 and C11 changed. All comparisons use the original Phase 9 scores. [Replay audit](results/replays.csv)

## What the liquid check tells us

The main score uses 28 beads weighing 112 g together. In a separate LitchiCore SPH test, water followed four old and four revised cup trajectories. All eight retained a nominal 112 mL. At high fill, two particles escaped on the revised C10 path, about 0.13 mL in the simulator. C11 lost a particle before movement in a stationary check, so its high-fill results are excluded. These small differences do not establish spill resistance with real coffee. The water could not push back on the arm. [Controls, limits and clips](water/README.md)

## What we learned through Phase 10

| Phase | Change | What the test showed |
|---|---|---|
| 1 | Require a two-finger grip and retry | Reaching and touching did not guarantee a stable carry. |
| 2 | Hold still before accelerating and watch for slip | Failures could start during the hold itself. |
| 3 | Adjust force and grasp geometry, verify release | A successful lift still left a separate release problem. |
| 4 | Track the destination, allow another 400 ms and compare grip modes | On 42 matched starts the fixed grip gave three clean landings and adaptive grip gave two. |
| 5 | Refine the approach, carry and withdrawal | Clean landings rose from 5 to 29 across 120 matched attempts. |
| 6 | Estimate load and change timing | The total fell from 29 to 18 on the same 120. Extra feedback can hurt when noisy. |
| 7 | Refine timing and compare scripts with Astra | A fixed instruction gave 34/72 clean transfers versus 30/72 with live supervision. |
| 8 | Freeze control and tune model outputs | On six new starts tuned 9B with Astra verified four, local alone three. This small test cannot establish a universal winner. |
| 9 | Fit timing from 301 public examples, then include 23 archived successes | The Mac baseline verified 57/100 versus 47 for public skills. The GPU replication exposed a cup-height failure. |
| 10 | Change the cup target, trace alignment and film every attempt | The new hand lifted all 20 fresh cups. Two still failed verification after pickup. |

[All phases and configurations](results/phases.csv) · [Original model comparisons](../charts/README.md) · [Earlier experiments](https://github.com/kaku-san/robot-manipulation-bench/blob/main/HISTORY.md)

## Closing decision

Keep the rim-relative target for this simulated hand and cup family. Preserve the separate scores for lift, clean landing and verified release. Before transferring this method to another robot, measure its finger reach, palm clearance and camera calibration afresh. The 23 mm offset is specific to this setup. A new gripper, new camera or coupled liquid load needs a new validation.

## Audit and costs

The archive contains 590 scored recordings, 40 separate fresh checks, eight prior-controller replays, 22 fluid recordings and one comparison film. The [file manifest](results/files.csv) covers videos and pose or particle files. All 590 initial state and camera fingerprints match the earlier GPU run. The solver reached its iteration limit in 11 scored trials. They remain in the totals. [Warnings](results/warnings.csv) · [Scored trials](results/trials.csv)

Estimated Phase 10 compute was **$3.57** using Hugging Face running seconds at the recorded hourly rate. This includes startup, the extra experiments and failed fluid checks. The previous Phase 9 LitchiCore replication cost an estimated $3.54 separately. [Compute ledger](results/cost.csv) · [Sources and credit](CREDITS.md)
