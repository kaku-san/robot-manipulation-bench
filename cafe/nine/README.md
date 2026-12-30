# Phase 9 · Can public demonstrations improve a moving hand?

**Keep the frozen controller for this task.** The Phase 8 local controller completed **57 of 100** new moving-object transfers with a verified release. Learning from 301 public demonstrations gave **47 of 100**. The strongest learned variant, **Public + π0.5 examples**, completed **50 of 100**.

[Compare all nine phases](../charts/README.md) · [Watch three matched attempts](results/replay.mp4) · [Methods](METHODS.md) · [Reproduce](REPRODUCE.md) · [All trials](results/trials.csv) · [Paired results](results/paired.csv)

[![Two real MuJoCo camera views of the same simulated bottle landing](results/preview.jpg)](results/replay.mp4)

## What we tested

A simulated two-finger arm lifts one item from a moving table, holds it steady for two seconds, then carries it to a stationary table. One hundred unfamiliar scenes use 50 bottles and 50 cups. Each controller attempts each scene once. We also repeated the 18 old scenes, for 590 scored trials including 90 historical checks. Setup checks and video reruns are excluded.

Every Phase 9 row is a small local program with camera feedback. Model names identify whose past demonstrations were used. The three large VLAs and GPT Astra did not run during these trials. No VLA weights were updated.

| Local controller | Bottles / 50 | Cups / 50 | Lifted / 100 | Clean / 100 | Verified / 100 |
|---|---:|---:|---:|---:|---:|
| Frozen Phase 8 controller | 19 | 38 | 100 | 70 | **57** |
| Public skills | 14 | 33 | 100 | 66 | **47** |
| Public + π0.5 examples | 14 | 36 | 100 | 67 | **50** |
| Public + Versal-9B examples | 10 | 36 | 100 | 68 | **46** |
| Public + Versal-16B examples | 14 | 35 | 100 | 66 | **49** |

A **clean landing** means the item settled upright on the destination table without a drop, tip or lost contents. A **verified release** also requires the hand to open deliberately, clear the item and stay clear through the recording. The cup contains 28 movable beads to approximate spills.

## What changed after pickup?

On these 100 new starts, the baseline and public skills lifted every object. The baseline reached the landing zone on 69 attempts and issued a deliberate release on 61. The public skills reached it on 62 and issued a release on 52. A stable landing can also occur when the hand loses contact during lowering.

The public skills gained **3** verified transfers, lost **13**, and left **84** outcomes unchanged. The paired difference was −10 percentage points (two-sided exact test, p = 0.021). The speed profile and both timing gates changed together. This test cannot separate their individual effects.

| Local controller | Gained | Lost | Same | Verified within 20 s | Median time* | Spill trials / 50 cups |
|---|---:|---:|---:|---:|---:|---:|
| Frozen Phase 8 controller | — | — | — | 57% (47.2–66.3%) | 12.25 s | 1 |
| Public skills | 3 | 13 | 84 | 47% (37.5–56.7%) | 12.15 s | 0 |
| Public + π0.5 examples | 4 | 11 | 85 | 50% (40.4–59.6%) | 12.82 s | 1 |
| Public + Versal-9B examples | 5 | 16 | 79 | 46% (36.6–55.7%) | 12.88 s | 0 |
| Public + Versal-16B examples | 4 | 12 | 84 | 49% (39.4–58.7%) | 13.00 s | 0 |

*Median simulated time among verified successes only. Intervals are 95% Wilson intervals. Gains and losses compare the same scene with the local baseline. Student comparisons are exploratory. The groups overlap and must not be pooled as independent samples.*

Both the π0.5 and 16B archives supplied only cup examples for this fit. Their bottle logic falls back to the public rule. The audit checks all their bottle action hashes against that rule. The 9B archive supplied two bottle examples and ten cups. Different outcomes here cannot establish which parent VLA is better.

## Three cases worth watching

| Replay | What happened | Lesson |
|---|---|---|
| 00:00 · B19 | Both bottles landed. The original hand lost contact during lowering. The public rule completed a deliberate release. | Placement and control are separate outcomes. |
| 00:20 · C10 | Both cups landed upright. The public rule let the fingers touch the cup again. | Check the retreat, even after a successful release. |
| 00:33 · C54 | Both lost the cup. The original run lost 15 beads, the public rule lost none. | A zero-spill result can hide a failed delivery. |

The replay is a verified re-render selected after scoring. Each arm reproduced the logged action hash and result. The final frame remains still after a trial ends.

## How this compares with Phase 8

| Local controller | First 12 | Later 6 | All 18 |
|---|---:|---:|---:|
| Frozen Phase 8 controller | 8/12 | 4/6 | 12/18 |
| Public skills | 6/12 | 3/6 | 9/18 |
| Public + π0.5 examples | 5/12 | 2/6 | 7/18 |
| Public + Versal-9B examples | 7/12 | 3/6 | 10/18 |
| Public + Versal-16B examples | 5/12 | 2/6 | 7/18 |

The original Phase 8 local baseline scored **9/18** on the GPU workers. This Mac reproduced **12/18** with the same controller logic. The original run had a real-time cutoff and different graphics hardware. We cannot isolate which difference changed any individual outcome. Both fresh arms use the same local graphics and a simulated-time cutoff. The 18 reference cases are excluded from the 100-scene comparison.

[Check the 18 repeats](results/phase8.csv) · [Original model comparison](../eight/README.md)

## Which part was learned?

- **9A.** We checked 353 public demonstrations, kept 301 for training, reserved 32 for validation and excluded 20 incomplete or short segments.
- **9B.** We estimated when the hand is moving slowly enough to close, how fast to move at ten points on the trip and when to start lowering. A separate fixed-tray timing check averaged 25 ms of error versus 550 ms for a timer. That task was much narrower.
- **9C.** We added these skills to the existing controller and kept its grip force, tracking and release checks.
- **9D.** We compared the new rule and the original local controller on paired starting scenes.
- **9E.** We fitted three small variants with 23 archived system demonstrations. The direct run of the published dynamic π0.5 checkpoint remains unmeasured on this hardware. [Hardware and scope](METHODS.md#9e--what-the-hardware-permitted) are documented separately.

**Cost and scope.** All simulations and fits ran locally on a 16 GB Apple Silicon Mac. No hosted GPU, Astra inference or paid API calls were used. Cloud compute cost was $0. This benchmark covers two simulated object families and a fixed destination. Real coffee, real hardware and unseen robot bodies remain untested.

[Browse the data dictionary](results/README.md) · [Inspect the fitted parameters](results/weights.json) · [Audit record](results/audit.json)
