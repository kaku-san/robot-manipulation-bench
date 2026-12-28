# Phase 2 · Does the object slip before the hand moves?

Of the **42 trials with the updated controller**, 34 passed the short test lift, 1 passed the two-second stationary hold and 1 reached the top movement limit. The primary 12-second score was **0/42 in both phases**. By 20 seconds clean transfers fell from **1/42 to 0/42**. The same 36 timing controls ran again, bringing the total to 78 paired starts.

In 33 trials the robot lost a verified grip while trying to hold still. A slower carry cannot fix a grip that fails before travel starts.

[Download the side-by-side viewer](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/hold.html) · [Field guide](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/hold.md) · [Scoreboard CSV](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/scoreboard.csv) · [Phase 1](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/README.md)

Open the downloaded HTML in a browser. Choose an object and a setup, then select any warning or speed change. The chart shows measured hand speed, tilt or object height. Expand **See all five configurations** for both phases on a shared timeline. The two films use a shared clock. Open Astra’s input panel to see which instructions and waypoints actually arrived.

**Five synchronized views** · [π0.5‑LIBERO](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/P.mp4) · [Versal‑9B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/N.mp4) · [Versal‑16B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/X.mp4)

![A lifted blue bottle, the hand opening near the edge and the bottle tipped over](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/story.jpg)

Direct Astra, tall blue bottle. Watch from 8.5 seconds through 15.5 seconds. The hold succeeded. The release failed.

## How to read the experiment

Imagine picking up a cup and waiting before walking. If it slides while your hand stays still, slowing down the walk comes too late. We tested that idea in MuJoCo with a Panda arm, a closing gripper, three moving bottles and three moving cups. Each cup holds 28 beads as a spill proxy.

1. **Verify the lift.** We retained the Phase 1 rule. After three readings of contact on both fingers, the hand lifts about 39 mm. The hand and contact points must rise together for four consecutive readings. An unsuccessful check or a lost grip can trigger two more pickup attempts.
2. **Stay still.** The controller fixes the measured hand position, keeps closing and corrects drift. It needs 40 complete simulation ticks within 5 mm of that point, both pads touching, and a clear slip signal at the end. That is two simulated seconds at 20 Hz.
3. **Increase travel speed.** Only a VLA or direct Astra supplies the horizontal route. The controller caps the movement request at 20%, 50%, then 100% of Phase 1’s maximum horizontal command. Each lower limit lasts 15 ticks with a requested sideways move. The change per tick is also limited. No requested movement means no ramp progress.
4. **Watch the contact.** A contact patch sliding down at least 3 mm relative to the hand, or finger spacing changing by at least 2 mm in either direction, raises an alert after two readings. A missing contact triggers it immediately. The controller brakes, keeps the fingers closed and resumes gently after four clear readings. It cannot command extra squeezing force. Three missing-contact readings or a collapsed opening trigger the existing recovery rules.

The sensor thresholds are engineering choices informed by the earlier recordings. The same six starts are a development benchmark. Fresh tasks, unfamiliar shapes and real liquid would need separate tests.

## Side by side

| Setup | Runs | Level ¼ s | Level 1 s | Hold passed | Top limit | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original timing | 18 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 122 → 146 |
| Revised timing | 18 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 125 → 143 |
| VLA + tracker | 18 | 12 → 14 | 3 → 5 | 0 | 0 | 0 → 0 | 0 → 0 | 85 → 100 |
| VLA + tracker + Astra | 18 | 16 → 15 | 7 → 4 | 0 | 0 | 0 → 0 | 0 → 0 | 154 → 129 |
| Direct Astra + tracker | 6 | 6 → 5 | 2 → 2 | 1 | 1 | 0 → 0 | 1 → 0 | 17 → 55 |

Arrows read **Phase 1 → Phase 2**. Hold passed and Top limit are Phase 2 counts. Dashes mark controls without these checks. Level and bead totals use the 20-second window. Losing fewer beads can also mean the hand never reached the cup.

**Original timing** and **revised timing** are unchanged controls with the VLA choosing movement and grip. The three updated setups share the depth tracker, lift proof, retries, hold, ramp and slip checks. In **VLA + tracker** the VLA supplies the movement. **VLA + tracker + Astra** also takes a short instruction, grip choice and pace from a separate live GPT‑6.3 Astra supervisor. In **direct Astra**, a fresh GPT‑6.3 Astra planner specifies waypoint coordinates, finger commands and their timing. It still relies on local tracking, the grip rules and the robot controller. No VLA runs in this last condition.

| Model | Setup | Runs | Level ¼ s | Level 1 s | Hold passed | Top limit | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| π0.5-LIBERO | Original timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 78 → 80 |
| π0.5-LIBERO | Revised timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 68 → 77 |
| π0.5-LIBERO | VLA + tracker | 6 | 5 → 5 | 2 → 2 | 0 | 0 | 0 → 0 | 0 → 0 | 31 → 48 |
| π0.5-LIBERO | VLA + tracker + Astra | 6 | 5 → 5 | 2 → 2 | 0 | 0 | 0 → 0 | 0 → 0 | 30 → 48 |
| Versal-9B | Original timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 20 → 47 |
| Versal-9B | Revised timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 57 → 22 |
| Versal-9B | VLA + tracker | 6 | 5 → 4 | 1 → 1 | 0 | 0 | 0 → 0 | 0 → 0 | 39 → 52 |
| Versal-9B | VLA + tracker + Astra | 6 | 6 → 5 | 4 → 0 | 0 | 0 | 0 → 0 | 0 → 0 | 66 → 58 |
| Versal-16B | Original timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 24 → 19 |
| Versal-16B | Revised timing | 6 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 0 → 44 |
| Versal-16B | VLA + tracker | 6 | 2 → 5 | 0 → 2 | 0 | 0 | 0 → 0 | 0 → 0 | 15 → 0 |
| Versal-16B | VLA + tracker + Astra | 6 | 5 → 5 | 1 → 2 | 0 | 0 | 0 → 0 | 0 → 0 | 58 → 23 |
| GPT‑6.3 Astra | Direct Astra + tracker | 6 | 6 → 5 | 2 → 2 | 1 | 1 | 0 → 0 | 1 → 0 | 17 → 55 |

Each table row above covers all six scenes. The four VLA configurations × three checkpoints × six starts give 72 distinct attempts. Adding the six direct Astra attempts gives **78**. All three comparison films reuse those same six direct attempts. The checkpoints were held fixed. π0.5 was already trained for LIBERO. The Versal checkpoints are stock. None received new café training here.

## How much of the lift was real?

| Object | Trials | Lift proof | Level for 2 s | Steady hand | Steady item | Hold passed | Early warning | Clean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bottles | 21 | 15 → 15 | 1 → 1 | 1 | 1 | 1 | 12 | 1 → 0 |
| Cups | 21 | 19 → 19 | 0 → 0 | 0 | 0 | 0 | 17 | 0 → 0 |

“Lift proof” means the local sensor check passed at least once. The evaluator independently measured whether both fingers kept touching the actual target, with the base above 25 mm and tilt under 15° for the next two seconds. Phase 1 allowed immediate travel. Its two-second figure measures retention in any motion. In Phase 2 “steady hand” also requires the hand to stay within 5 mm. “Steady item” adds the same test for the object. “Hold passed” records the controller's own decision, which may come later after a reset.

In Phase 2 the controller let these trials through to the speed test — **A-B1**. The hold and speed criteria apply only to the 42 tracked starts. The other 36 follow the timing control protocols.

## Did the hand actually go faster?

| Limit | Trials sampled | Ticks | Hand mm/s | Object mm/s |
| --- | --- | --- | --- | --- |
| Phase 1 carry | 34 | 936 | 44.392 | 64.225 |
| 20% | 1 | 15 | 24.49 | 22.581 |
| 50% | 1 | 15 | 60.826 | 58.961 |
| 100% | 1 | 47 | 84.138 | 81.187 |

These are median horizontal speeds over the recorded 50 ms movement ticks with both fingers on the object at both ends. They exclude stationary corrections, pickup and set-down. The 20%, 50%, 100% settings limit commands. A model can ask for less. The measured speed also depends on the path, mass and controller. Ticks within a carry are correlated. A speed stage is not an independent sample.

## How fast were model predictions?

| Model | Commands per batch | Original | Revised | With tracker | With tracker + supervisor |
| --- | --- | --- | --- | --- | --- |
| π0.5-LIBERO | 10 | 67.5 ms | 67.6 ms | 67.6 ms | 67.6 ms |
| Versal-9B | 50 | 2,003.1 ms | 1,995.6 ms | 1,974.8 ms | 1,975.2 ms |
| Versal-16B | 50 | 1,936.0 ms | 1,935.2 ms | 1,939.1 ms | 1,936.6 ms |

Median time per returned movement batch used by the controller, including local worker communication and model computation. Each π0.5 batch supplies ten action steps. Each Versal batch supplies 50 target poses and grip requests. The controller can skip outdated commands. The local hand controller still targets 20 updates per second while the model thinks. These measurements describe this setup and differ from GPU-only model latency or elapsed time for delivery. [Worker timings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/summary.csv)

## Did warnings arrive in time?

We saw **44 warnings in 33 trials**. Of these, 34 came before the first loss of two-finger target contact in that grip episode, with a median lead of **200.0 ms** for those early warnings. Another 10 came when or after contact broke. In 0 cases there was no measured gap before lowering or the end of observation. A retry can create another episode in the same trial.

On the coral cup with direct Astra, finger spacing widened by about 2.8 mm. At 6.25 s the controller warned while both fingers still touched. At 6.55 s contact broke. The arm was holding position. A brake can suppress sideways travel, but it offers little help for a cup slipping at rest. On the jade cup the alert came when contact was already lost.

The evaluator uses simulator geometry to check target contact **after** the experiment. The controller only senses contact heights on the fingers, without identifying the contacted object. Rolling and contact changes can trigger alerts too. These logs measure alert timing, not a validated slip-classification accuracy.

## What happened first?

The 34 trials that passed the lift proof produced 41 verified grips because a retry can create a second grip. For each one we checked the first two seconds, starting with the instant of proof. The first failing measurement helps distinguish losing height, tipping and losing touch. Simultaneous failures share a row.

| First issue after proof | Episodes |
| --- | --- |
| Kept level for two seconds | 1 |
| One or both fingers lost contact | 14 |
| Tilt reached 15° | 19 |
| Base fell to 25 mm or lower | 3 |
| Tilt reached 15° and Base fell to 25 mm or lower | 4 |

Of the 40 episodes with an observed failure, the median time to the first issue was **0.35 seconds**. By that instant the hand had moved a median **0.88 mm** from its hold position. This describes how a grip failed. It does not identify a single cause such as friction or squeeze strength.

## Did live Astra input arrive in time?

| VLA | Runs with input / 6 | Commands | First input, median s | By close | By lift proof | By first failure |
| --- | --- | --- | --- | --- | --- | --- |
| π0.5-LIBERO | 6 | 16 | 4.43 | 0/5 | 1/5 | 2/5 |
| Versal-9B | 6 | 17 | 5.18 | 5/6 | 5/5 | 6/6 |
| Versal-16B | 6 | 17 | 3.13 | 4/5 | 5/5 | 5/5 |

The relay sent a fresh camera packet every eight control steps. The direct planner and supervisor were separate GPT‑6.3 Astra test agents using live images, depth, a camera-derived track, measured grip opening, hand pose and a force-change signal. The relay withheld model identity, true object coordinates, hidden properties and scores. The motion model and physics continued running. A frame sent to the supervisor is different from a command applied in time.

**9/16** supervised runs that actually issued a close had a command applied by the first closure. The table uses each event’s own denominator. A 0/0 means there was no such event. A zero in the numerator means no command had arrived yet. A grip override can take effect on that tick, while a language change requires another VLA prediction. In 18 of 18 trials at least one supervisor command took effect. Direct Astra received its own six starts and supplied 7 applied waypoint sequences.

## A cup that recovered contact

Versal‑16B with Astra on the wide ivory cup, **X3-C2**, illustrates why the two-second hold and the level streak can disagree. After proof at 6.70 s, a finger lost contact at 7.00 s. Contact returned, but the finger spacing then changed sharply. The opening measured about 76 mm at verification and measured about 7 mm later. The simulator counted two contacts and a level cup for 3.90 s from 10.45 to 14.35 s. The brake stayed active, and the controller never permitted travel. This is evidence of a later level interval with an unusual grip. The logs cannot establish a secure grasp around the cup body. [Inspect all 400 readings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/ivory.csv).

## A bottle that survived every speed

In Phase 1, direct Astra released the tall blue bottle at 12.20 s. It settled upright. In Phase 2, the hand held still from 7.40 to 9.40 s and ramped through the three limits at 9.40, 10.15 and 10.90 s. The plan and local controller then got out of sync.

| Simulation time | What the log shows |
| --- | --- |
| 11.55 s | The planned opening segment started. Its target was x −55 mm and y 165 mm. |
| 13.25 s | The local landing check accepted the request as soon as the hand was inside the estimated destination. |
| 13.95 s | The hand started opening at x −21 mm and y 66 mm. It was about 105 mm from the planned point. |
| 14.30 s | The controller began withdrawing while one finger still touched. The bottle rose again during withdrawal. |
| 15.15 s | Tilt exceeded 45°. The delivery failed. |

This was the same starting scene with fresh waypoint choices and different controller timing. The comparison cannot separate their contributions. Checking arrival at the intended point and waiting for both fingers to clear are separate changes worth testing.

## Two local checks outside the model benchmark

- **Same initial pickup, different movement.** We replayed Phase 1 commands on the local CPU up to the first verified lift in 34 runs. The hand position, item position and finger opening had to match within 2 mm, tilt within 3°, and the item had to be raised and level with both fingers touching. Twenty replays missed these criteria and were excluded. Among the 14 that qualified, 13 lost contact, height or level within two seconds of stationary control. The tall blue bottle held up. Repeating its identical local two-second start, it survived 2.25 more seconds in all three branches. With no travel it moved 0.13 mm along the travel axis, with faster acceleration 260 mm, and with the gradual increase 131 mm. These branches used a prescribed one-axis motion with no release or slip interlock. This small diagnostic cannot rank model performance.
- **Wait longer before withdrawal.** An offline replay of the Phase 2 blue bottle trajectory matched the recorded item path within 0.72 mm through the start of withdrawal. We repeated the final open command for eight more steps, adding 0.4 s before lifting the hand. Both local replays tipped. Extra time alone was insufficient in this example.

## What to test next

First test the finger contact location and pad shape with the hand stationary. Measure the tendency to rotate as well as slip down. Then try a controller that checks distance to the commanded landing point and confirms finger clearance before it withdraws. Keep the same deadlines and add unseen starts once those mechanical checks work. No such change was added midway through this benchmark.

## What counted as success?

The primary deadline was **12 seconds**. The same attempt continued up to **20 seconds** unless it ended with a stable placement or an item falling off the table. There was no waiting for a model response during a trial. The starting images matched for all 78 Phase 1 and Phase 2 pairs. These are fresh model inferences under real-time scheduling. Each condition has only one attempt per scene. Differences include changing inference times and new Astra decisions.

- **Contact** means both fingers touched the target. A lift requires a prior grasp and at least one finger still in contact while the base is above 25 mm.
- **Level** requires both fingers on the item, a base above 25 mm and tilt below 15° for the stated duration. It can happen before the local proof. A brief lift can count even if the object tips later.
- **Placed** requires a carried item, an open release on the destination table, sufficient centering, tilt below 10° and 10 consecutive settled steps. A **clean** transfer also requires no drop, no tilt over 45° and no lost beads.
- The bead totals cover three cups per configuration and model, up to 84 beads. A trial that stays on the starting table can lose zero beads. A capped bottle has no spill score. Beads are a simplified payload, so the experiment cannot establish spill prevention for real coffee.

## Budget and timing

One Hugging Face RTX PRO 6000 job ran for **29 minutes 43 seconds**. At $2.75 per GPU hour, its estimated compute cost was **USD 1.36**. Setup and recording are included. We made no separate paid model API calls and performed no training.

The worker recorded 28,627 control ticks at a target 20 Hz. 428 ticks began over 50 ms late. The largest start delay was 1166.9 ms. Some runs reached the wall-clock deadline before the scheduled 400 steps. The affected runs were P2-C1 (390 steps), P3-C1 (390 steps). The remaining shorter runs ended on a terminal event. Logs and plots label simulation ticks and live response times separately. The hand-speed limits describe commands per control tick. The measured speeds use simulated time.

The relay logged 58 command submissions and 57 applied commands across the 24 Astra trials. We counted each trial even when inputs arrived late. [All relay replies](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/requests.csv) · [Applied instructions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/decisions.csv) · [Intervention timing](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/supervisor_timing.csv) · [Timing audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/audit.json)

## Where the changes came from

We built the phase-specific logic in this repository. [The Phase 1 controller](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/guard.py) provided verification, retry and release. [Phase 2](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/guard.py) adds the hold, ramp, slip checks and braking. It runs around the existing tracker and model checkpoints. These rules are specific to the café simulator. They use contact readings from the simulator. The models receive no ground-truth weight.

## Evidence and reproduction

| Question | Files |
| --- | --- |
| Which starts changed? | [All 78 pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/matched.csv) · [Per model](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/scoreboard.csv) · [Trial outcomes](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/trials.csv) |
| Where did the hold fail? | [42 tracked pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/retention.csv) · [Every grip](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/stability.csv) · [Event times](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/events.csv) |
| What was detected? | [Warning cause and lead time](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/warnings.csv) · [Measured speeds](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/speeds.csv) |
| Can I check the recordings? | [Phase 2 actions and frames](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/runs.zip) · [Applied observations](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/observations.zip) · [Phase 1 actions and frames](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/b12f6a9951f46ae36871a2f8b6364e169388ed6d/grip/results/runs.zip) |
| What did the CPU checks find? | [Stationary and speed branches](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/isolated.csv) · [Withdrawal replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/withdrawal.csv) |
| How can I inspect a decision? | [Control code](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/guard.py) · [Race loop](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/race.py) · [Independent evaluator](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/stability.py) |

To verify the benchmark locally, use the project directory containing `cafe.py`. The smaller GitHub code copy omits videos and archives. Place the three linked ZIP files inside their respective `grip/results` and `hold/results` directories, preserving the names. The score audit also reads the previous phase's `audit.json` and `player.json`. With NumPy, SciPy and Pillow available, run the following commands.

```sh
python -m unittest tracking.test_control grip.test_guard hold.test_guard
python -m hold.audit --verify
```

The verifier checks series identities, paired image hashes, contact events, actuation limits, hold duration and decisions, then regenerates and compares the reported tables. It neither submits a GPU job nor calls a model. With the original simulator environment installed, `python -m hold.isolate` and `python -m hold.release` rerun the supplemental local checks. Use a separate output directory with `--folder` for the former. For the latter, copy the Phase 2 runs archive there first. Contact dynamics can vary by machine and the supplemental CSVs are separate from the score audit.

The six fields of each tracked `motion` row are elapsed hold ticks, braking flag, current horizontal command cap, downward contact drift in mm, signed change in grip opening in mm and requested movement ticks since the last brake. A null cap means the speed rule is inactive. `history` retains the two finger signals, verified flag, retry count, closure count and landing-zone flag. `aux` and `trace` have separate evaluator-only fields documented in [the audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/audit.json). The plot uses a camera frame every five ticks, with measurements at every tick.

For a new paid run use a fresh work directory. The launch tool only builds a package unless passed `--submit`. See [launch](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/launch.py), [the relay](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/client.py), and the [direct](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/agents/hand/console.py) and [supervisor](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/agents/supervise/console.py) interfaces. A new run requires live agents for both roles and its own budget.

[Read the full field guide](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/robot-models.pdf) · [Download the interactive study](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/hold.html)
