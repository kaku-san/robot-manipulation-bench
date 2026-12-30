# Phase 9 on LitchiCore

**590 scored attempts** across 100 test scenes and 18 repeat scenes. Each scene has all five controllers. The simulations use rigid bodies and 28 beads in each cup.

![Matched controller comparison](comparison.png)

**Bottles improved, cups got worse.** The frozen controller verified 53 of 100 transfers on LitchiCore, down from 57 originally. The total hides a large shift. Bottle successes rose from 19 to 40 out of 50. Cup successes fell from 38 to 13 out of 50. The frozen controller had the highest observed total, but the differences between controllers were small relative to the variability between runs.

## Test scenes

A verified release requires a clean landing followed by the hand clearing the item without touching it again during the recording. The last two columns count the scenes that switched from failure to success or from success to failure on the GPU.

| Setup | Original verified | GPU verified | GPU clean | Bottles verified | Cups verified | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen controller | 57/100 | 53/100 | 62/100 | 40/50 | 13/50 | 27 | 31 |
| Public skills | 47/100 | 48/100 | 62/100 | 35/50 | 13/50 | 26 | 25 |
| Public + π0.5 examples | 50/100 | 48/100 | 64/100 | 35/50 | 13/50 | 28 | 30 |
| Public + Versal-9B examples | 46/100 | 49/100 | 63/100 | 33/50 | 16/50 | 30 | 27 |
| Public + Versal-16B examples | 49/100 | 49/100 | 62/100 | 36/50 | 13/50 | 28 | 28 |

## Repeatability

The public, π0.5 and Versal-16B variants use the same fallback settings for bottles. On 37 of 50 test bottles their GPU action streams differed. On 11 bottles at least one of those three runs had a different verified outcome. This measures variation between runs under shared bottle settings. It limits how confidently we can attribute a score difference to the training examples.

The Mac and GPU runs share the task, scene specifications, controllers and scoring. Their simulator versions, contact solvers, devices and camera rendering differ. These are scores for small local policies. The named VLAs supplied earlier examples only. Neither Astra nor a large model ran live.

[Scoring and methods](../README.md) · [All scores](paired.csv) · [Trial records](trials.csv)

## Why the cup scores changed

Every controller grasped all 50 bottles and only 19 cups. The same 31 cup scenes stalled on all five controllers. In all 155 missed pickups, the controller registered a request to close but never logged alignment or sent the final close command. These trials tell us little about spilling during transport.

| Cup height | Grasped per controller | Missed per controller |
|---|---:|---:|
| 85–89 mm | 16/16 | 0/16 |
| 90 mm | 3/5 | 2/5 |
| 91–97 mm | 0/29 | 29/29 |

The hand waits until both the lateral error and vertical error are at most 4 mm. In two additional Mac checks on C09 and C10, the gripper remained too high. The original CPU version grasped both cups. The newer CPU version missed both with either contact solver. The behavior can occur without the GPU.

Changing only cup height on those two starts, both succeeded at 89 mm and both failed at 91 mm. The 90 mm cases split. This is a post-hoc check on two scenes. The GPU logs lack the individual alignment errors needed to establish the reason for every miss. The [version checks](cup-checks.csv) and [height checks](height-check.csv) are excluded from the benchmark.

## Reliability and compute

All 590 scored records matched their worker logs. The 90 repeat attempts are listed separately under anchor in [the comparison table](paired.csv). The 12-iteration contact solver limit generated warnings in 11 cup attempts. All 11 failed verification and remain in the totals. A warning does not establish why an attempt failed. [Trial warnings](warnings.csv)

Estimated Hugging Face GPU cost was **$3.54**, including the failed setup and pilot. This uses reported running seconds and hourly prices. [Job costs](cost.csv)

For the next experiment, record hand height relative to the intended grasp point and the first contact with the rim. Evaluate a revised grasp height on separate scenes before changing the 4 mm tolerance. Keep this result frozen.
