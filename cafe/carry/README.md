# Phase 5 · Can the hand leave cleanly?

Clean transfers rose from **5 to 29 of 120** by 20 seconds. At 12 seconds, clean transfers rose from 0 to 2. Verified releases rose from 2 to 16. Of these, 14 had no later contact in Phase 5, up from zero.

[Replay the matched trials](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/carry.html) · [Watch the coral cup](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/coral-cup.mp4) · [120 paired scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/phase45.csv) · [240 local checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/local.csv)

Read each cell as **Phase 4 → Phase 5**. The first two setups use 18 trials each. The two tracked VLA setups use 36 each, including both grip settings. Direct Astra runs 12 times and is counted once. Verification requires the local controller.

| Setup | Per phase | Lifts | Clean 12 s | Clean 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VLA · original timing | 18 | 4 → 3 | 0 → 0 | 0 → 0 | — | — |
| VLA · corrected timing | 18 | 4 → 6 | 0 → 0 | 0 → 0 | — | — |
| VLA + local | 36 | 25 → 23 | 0 → 0 | 2 → 11 | 0 → 4 | 0 → 2 |
| VLA + local + Astra | 36 | 36 → 35 | 0 → 2 | 3 → 13 | 2 → 7 | 0 → 7 |
| Direct Astra + local | 12 | 10 → 12 | 0 → 0 | 0 → 5 | 0 → 5 | 0 → 5 |
| **All attempts** | 120 | 79 → 79 | 0 → 2 | 5 → 29 | 2 → 16 | 0 → 14 |

With local tracking, 13 of 42 cups and 1 of 42 bottles finished cleanly with verified release and no later touch. Focus next on keeping bottles secure during travel. With tracking, the robot lifted 35 of 42 bottles but reached the landing zone only 10 times. Test a slower carry against the current motion on fresh starts.

![The tall blue bottle across both phases and grip settings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/story.jpg)

Tall blue bottle · Direct Astra at 17.5 seconds. Both Phase 4 attempts were still over the starting side. Phase 5 with adaptive grip had already delivered the bottle. Last frames are held. [Watch the bottle and cup](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/two-transfers.mp4).

## Where the gains came from

Both phases produced 79 lifts. With tracking, the hand reached the landing zone 35 times in Phase 5, up from 6 in Phase 4. Of 29 clean scores, 13 followed grip loss, 2 verified releases involved a later touch, and 14 passed the strictest check. The two primary successes were both π0.5 with fixed grip, tracking and Astra, on the coral and jade cups.

| Tracked attempts | Starts | Lifted | Held for 2 s | Reached zone | Clean at 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bottle | 42 | 35 | 29 | 10 | 4 | 1 | 1 |
| Cup | 42 | 35 | 33 | 25 | 25 | 15 | 13 |

These are milestones recorded at least once per attempt. Retries stay in the same attempt. The tall blue bottle with direct Astra and adaptive grip was the only verified bottle delivery. Both verified releases with a later touch involved the wide ivory cup and Versal-9B without Astra.

## Where Astra changed the outcome

In the fixed-grip coral cup trials, π0.5 with and without Astra sent **194 identical movement commands to the robot after local control**. The supervised gripper received an OPEN request at 8.25 seconds. The local controller kept holding until it reached the safe zone. At 9.70 seconds the actions first differed. The supervised hand began lowering, opened at 11.10 seconds and confirmed clearance at 11.30 seconds. The other hand lost its grip at 12.10 seconds. Both scored clean at 20 seconds. Only the supervised hand passed at 12 seconds and verified the release.

The following comparison counts verified clean transfers across 12 paired tests per model. The grip rule and starting scene match within each pair. These are live runs, so model timing and commands can also differ.

| Model | Both | Only with Astra | Only without Astra | Neither |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 0 | 3 | 0 | 9 |
| Versal-9B | 2 | 2 | 1 | 7 |
| Versal-16B | 0 | 0 | 1 | 11 |

Astra used live camera-derived tracking and robot feedback. Decisions were asynchronous. One camera timeout limited trial 48 to a single applied command. A fresh supervisor session took over at trial 78 after the first job stopped. That agent selected from six instruction templates in real time. Of 145 submissions, 127 were applied across all 48 assigned attempts. The other 18 were late or invalid. The recovery run used about $0.84 in compute. The canceled job has no reported finish time, so its charge is unknown. The two time limits cap combined GPU usage at $3.95.

## Every model and setup

Read the scores as Phase 4 → Phase 5. Lift, verified release and absence of retouch use the 20-second window. The same direct planner appears only once.

| Setup | Per phase | Lifts | Clean 12 s | Clean 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO · original | 6 | 4 → 2 | 0 → 0 | 0 → 0 | — | — |
| π0.5-LIBERO · corrected | 6 | 4 → 6 | 0 → 0 | 0 → 0 | — | — |
| π0.5-LIBERO + local | 12 | 10 → 10 | 0 → 0 | 2 → 6 | 0 → 0 | 0 → 0 |
| π0.5-LIBERO + local + Astra | 12 | 12 → 12 | 0 → 2 | 3 → 6 | 2 → 3 | 0 → 3 |
| Versal-9B · original | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-9B · corrected | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-9B + local | 12 | 9 → 8 | 0 → 0 | 0 → 4 | 0 → 3 | 0 → 1 |
| Versal-9B + local + Astra | 12 | 12 → 12 | 0 → 0 | 0 → 6 | 0 → 4 | 0 → 4 |
| Versal-16B · original | 6 | 0 → 1 | 0 → 0 | 0 → 0 | — | — |
| Versal-16B · corrected | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-16B + local | 12 | 6 → 5 | 0 → 0 | 0 → 1 | 0 → 1 | 0 → 1 |
| Versal-16B + local + Astra | 12 | 12 → 11 | 0 → 0 | 0 → 1 | 0 → 0 | 0 → 0 |
| Direct Astra + local | 12 | 10 → 12 | 0 → 0 | 0 → 5 | 0 → 5 | 0 → 5 |

The median time to the first available motion command was 0.11 s for π0.5, 2.05 s for Versal-9B, 2.01 s for Versal-16B, 4.18 s for direct Astra. A command can ask the hand to stay still. This measures the entire response path in this setup. Different hardware, action lengths, and implementations can change it.

## What changed with the local controller?

| Setup | Per phase | Lifts | Clean 12 s | Clean 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed | 42 | 36 → 34 | 0 → 2 | 3 → 17 | 1 → 9 | 0 → 8 |
| Adaptive | 42 | 35 → 36 | 0 → 0 | 2 → 12 | 1 → 7 | 0 → 6 |
| Bottles | 42 | 36 → 35 | 0 → 0 | 0 → 4 | 0 → 1 | 0 → 1 |
| Cups | 42 | 35 → 35 | 0 → 2 | 5 → 25 | 2 → 15 | 0 → 13 |
| **All with tracking** | 84 | 71 → 70 | 0 → 2 | 5 → 29 | 2 → 16 | 0 → 14 |

Fixed grip had 8 verified transfers without another touch in 42 attempts. Adaptive grip had 6 in 42. Each scene and setup ran once per grip. Of 84 tracked pairs, 16 gained a verified clean result, and 2 lost one. The same starts were used for local tuning and live evaluation. These results describe the six starts we tried.

### What success actually means

Imagine picking up the jade cup. If the robot tilts it 50°, then sets it down upright with every bead still inside, the simulator gives it a placement and withholds the clean score. That happened on the corrected-timing π0.5 run. If the cup slips out just above the table and lands upright, it can earn a clean score without proving the hand let go deliberately. The checks below separate those cases.

1. **Clean at 12 seconds** is the primary benchmark. After lifting the object, the hand must leave it on the blue table inside the target area, upright within 10°, and free of finger and gripper contact for 10 consecutive 50 ms steps. Movement must stay below 1.5 mm per step. Any tilt above 45°, drop more than 35 mm below the tabletop or lost bead disqualifies it.
2. **Clean at 20 seconds** applies the same rule to the longer window of that same attempt. It includes early successes.
3. **Verified clean** adds a local controller record of deliberate lowering and opening, followed by three consecutive finger-clear samples at a sufficient opening. The two VLA controls lack this controller. Their verification columns are blank.
4. **No retouch** also requires zero recorded finger contact with the item after clearance through the end of that attempt. Recording ends at success, a drop or timeout. We cannot rule out contact after recording ends.

### Four changes to the hand

**5A · Grip height.** The hand estimates height from the depth camera. For profiles over 110 mm, aim 26 mm below the top. For shorter profiles, aim 60% of the way up from the base. In the local screen this combination passed the stationary hold 12 times out of 12. The lower bottle grips struggled to lift at all.

**5B · Movement.** Use a smooth acceleration curve. Allow 1.2 seconds to reach the bottle speed limit and 0.8 seconds for a cup. Slow down as distance to the destination shrinks. These limits apply after the same two-second stationary check. The grip trials still alternate fixed and adaptive pressure. Fixed requests 4.5 N for a tall object and 3.3 N for a short one during carry. Adaptive varies the request using the measured forces, contact shift and finger spacing. Both use the same closing and set-down logic.

**5C · Slip recovery.** A contact point can move even if the object stays between the fingers. If both fingers still sense the object, slow down over at most five steps. If a finger loses contact, stop travel immediately. A small shift that stabilizes for six readings can become the new reference at most twice per grasp. The robot then needs four clear readings to move again. The selected controller keeps Phase 4's grip force rules. The optional extra squeeze during slip warnings did not reliably help.

**5D · Release.** A hand can stop descending a few millimeters above its original pickup height when the table starts supporting the object. We treat a stall within 7 mm of that height, with pressure on both fingers inside the safe zone, as a possible landing. This is an estimate. It can be wrong. Once the model requests opening and the controller starts set-down, the fingers stay spread through withdrawal. The tracker still requires an opening request and retains the same 400 ms grace period.

### How the settings were selected

All 240 local simulations used the same scripted approach, grip and placement request. The script uses the measured camera position, requests a grasp, and keeps requesting placement once the grip is verified. It has no model latency other than the deliberate start delays. These are development checks on repeated scenes. They have **zero weight in the live scores**.

| Local comparison | Attempts | What changed |
| --- | ---: | --- |
| 5A | 72 | Six grip heights × both grip settings × six starts |
| 5B | 36 | Three new speed profiles compared with the 5A reference |
| 5C | 36 | Controlled braking, optional extra squeeze and two speed profiles |
| 5D | 48 | Four release behaviors under the same approach and recovery |
| Delay and pressure checks | 48 | 36 starts with a cup pressure variant and 12 delayed cup checks without it |

In the first release row below, 9 transfers scored clean, but only 3 had a verified release. All 3 touched again. The selected setting gave up one clean score in this small test to achieve **6 verified transfers without retouch**.

| 5D release test | Clean 12 s | Clean 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: |
| Previous opening behavior | 3/12 | 9/12 | 3/12 | 0/12 |
| Keep fingers open | 3/12 | 9/12 | 3/12 | 3/12 |
| Keep open and check for a stall · selected | 4/12 | 8/12 | 6/12 | 6/12 |
| Extra centering and slower withdrawal | 3/12 | 7/12 | 0/12 | 0/12 |

The delay checks varied the initial command time by 0, 0.9 and 2.1 seconds, which also changed the object's starting position when the hand began to move. Only 2 of 18 bottle runs had a verified clean release without retouch. For cups, combining the selected immediate and delayed runs gave 13 of 18, compared with 12 of 18 with extra squeeze. These tiny comparisons guided a design choice. They do not establish a general advantage.

### How the live test works

The moving source table follows the same six trajectories. The blue target table stays fixed. Every run starts from the same front and wrist images as its Phase 4 partner. The five configurations use the following division of work.

- **Original VLA** consumes each motion prediction starting with its first command.
- **Corrected timing** skips obsolete commands when the hand has already moved.
- **VLA + local** adds the camera tracker, grip verification, automatic retries, two-second hold, travel guard and release checks. The controller can take over much of the physical movement.
- **VLA + local + Astra** adds a supervisor that can change the instruction, speed scale and finger request while the VLA runs. It cannot supply exact hand coordinates.
- **Direct Astra + local** uses a live planner that sends timed hand poses and finger commands. It still gets the same local tracking and grip assistance. No VLA runs in this configuration.

The first two configurations each run 3 policies × 6 starts. The next two each run 3 policies × 6 starts × 2 grip settings. Direct Astra runs 6 starts × 2 grip settings once. This totals **120 attempts per phase**. We alternate which grip setting goes first. There is one attempt per combination. Repeating the same six starts limits what we can say about unfamiliar objects.

The control loop runs at 20 Hz and refreshes the tracked camera estimate every other tick. Robot motion continues while the model or planner responds. No new model training was done. π0.5 already has LIBERO training. The VLA checkpoints and camera inputs match Phase 4, but live timing and planner choices can vary. These results compare complete systems. A change in score cannot be assigned solely to one model or controller component. The 28 beads inside each simulated cup are a simplified spill test. They do not reproduce liquid flow.

### What happened overnight

The first worker saved records 1–77 to the Mac. After the connection dropped, the worker logged 34 more summaries with no downloaded trajectories and no live Astra commands. Hugging Face reports the job as canceled. The exact cause is unknown. We [excluded those summaries](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/excluded.csv) regardless of their scores. After recovery we ran all 43 missing records, including all Versal-16B tests. A new GPT-6.3 Astra session supervised trials 78–84 and 109–120 with the same interface. This restart is another source of variation.

### Check the measurements

The job produced 43,337 control ticks, 3,519 applied VLA batches and 127 live planner commands. 15 ticks began over 50 ms late. The maximum recorded delay was 81.5 ms. The simulation never waits for Astra mid-trial. A late or absent response stays in the denominator.

[Five configurations and every model](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/by_setup.csv) · [Matched runs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/phase45.csv) · [Failure stages](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/diagnosis.csv) · [All commands](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/decisions.csv) · [Supervision pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/supervision.csv) · [Latency](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/latency.csv) · [Raw records](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/runs.zip) · [Camera packets](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/carry/results/observations.zip) · [All six replay movies](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/carry/results).

From the project root containing `cafe.py`, install NumPy, SciPy and Pillow and download the `force`, `land` and `carry` results folders from Hugging Face. The audit uses the earlier Phase 3 hashes as an extra integrity check. The Phase 4 comparison uses the same model, scene, grip condition, start image hash and trial order for every pair.

```sh
python -m unittest carry.test_guard land.test_guard force.test_guard hold.test_guard grip.test_guard tracking.test_control
python -m carry.audit --verify
python -m carry.outcomes
python -m carry.contrast
python -m carry.compare
```

To repeat the 240 local checks use `python -m carry.screen --rerun` in the benchmark MuJoCo environment with offscreen rendering. This writes the per-run traces and a separate local CSV under `../work/carry`. The released [controller](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/carry/guard.py) and [schedule](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/carry/schedule.py) record the live configuration. Recreating the live test also needs the checkpoints, an NVIDIA worker, two live agents and a camera relay. Replaying the evidence needs none of those services.
