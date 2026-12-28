# Moving tabletop · Can the hand catch up?

**[Follow-up experiment · timing and local tracking](../tracking/README.md)** compares the same moving starts under five configurations. This page preserves the earlier results. For the original 16B camera interface, use the [archived worker](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/979eb8e58c7b3f5efbbb2ae59145788e75b86d04/benchmark/worker.py).

A bottle or an open cup rides a sliding tabletop. The robot must pick it up, move it to the fixed blue table, let go and leave it upright. A cup starts with 28 loose beads. A clean transfer keeps all of them inside. A bead is a simple spill indicator. The simulator cannot predict the behavior of hot coffee.

## Moving tabletop results

[Watch all five solo vs supervised pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/pairs.mp4) · [Original four + specialized routine](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/four.mp4) · [Five VLAs alone](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/solo.mp4) · [Same VLAs with Astra](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/supervised.mp4)

[Summary CSV](results/summary.csv) · [All trials](results/scores.csv) · [Live guidance](results/guidance.csv) · [Public guide](https://github.com/kaku-san/robot-manipulation-bench-guide)

Each row counts six attempts. Grasp through Lost refer to the first 12 seconds. The last three columns show the same attempts at 20 seconds.

| Controller | Grasp | Lift | Place | Clean | Lost | Place at 20 s | Clean at 20 s | Lost at 20 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Fixed depth routine | 3 | 0 | 0 | **0** | 0 | 0 | **0** | 0 |
| B · Astra direct | 3 | 2 | 2 | **1** | 0 | 3 | **1** | 1 |
| K · Specialized routine | 0 | 0 | 0 | **0** | 0 | 0 | **0** | 0 |
| C · π0.5-LIBERO | 2 | 2 | 0 | **0** | 80 | 0 | **0** | 83 |
| D · π0.5 + Astra | 2 | 2 | 0 | **0** | 75 | 0 | **0** | 78 |
| E · Versal-9B | 1 | 1 | 0 | **0** | 20 | 0 | **0** | 48 |
| F · Versal-9B + Astra | 1 | 0 | 0 | **0** | 0 | 0 | **0** | 14 |
| G · Tuned Versal-9B | 0 | 0 | 0 | **0** | 0 | 0 | **0** | 44 |
| H · Tuned 9B + Astra | 2 | 2 | 0 | **0** | 27 | 0 | **0** | 35 |
| I · Versal-16B | 0 | 0 | 0 | **0** | 1 | 0 | **0** | 48 |
| J · Versal-16B + Astra | 1 | 0 | 0 | **0** | 24 | 0 | **0** | 78 |
| L · Versal-4B | 3 | 3 | 0 | **0** | 27 | 0 | **0** | 38 |
| M · Versal-4B + Astra | 1 | 1 | 0 | **0** | 17 | 0 | **0** | 46 |

## Does live supervision improve the same VLA?

In the [side-by-side replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/pairs.mp4), the short, tall and wide bottles start at 0, 21 and 42 seconds. The coral, jade and ivory cups start at 63, 84 and 105 seconds. Each arrow below reads **solo → supervised**. Grasp, lift and clean results are counts out of six. Lost beads are counts out of 84. Finger overrides count individual control steps when the gripper command changed sign. A sustained override can affect many steps.

| VLA | Clean at 12 s | Clean at 20 s | Lifts at 20 s | Lost at 20 s | Guided trials | Astra commands | Finger overrides |
|---|---:|---:|---:|---:|---:|---:|---:|
| π0.5-LIBERO | 0 → 0 | 0 → 0 | 4 → 2 | 83 → 78 | 6/6 | 15 | 68 |
| Versal-9B | 0 → 0 | 0 → 0 | 2 → 2 | 48 → 14 | 6/6 | 22 | 392 |
| Tuned Versal-9B | 0 → 0 | 0 → 0 | 0 → 2 | 44 → 35 | 6/6 | 19 | 163 |
| Versal-16B | 0 → 0 | 0 → 0 | 2 → 1 | 48 → 78 | 6/6 | 18 | 396 |
| Versal-4B | 0 → 0 | 0 → 0 | 3 → 3 | 38 → 46 | 3/6 | 8 | 112 |

At 12 seconds, the five VLA setups scored 0/30 clean transfers alone and 0/30 with Astra assigned. The robot received live guidance in 27 of those 30 attempts. No instruction reached the arm on the three Versal‑4B bottle trials. We kept those attempts in the score because the clock never stopped. The extended 20-second score was the same.

An Astra command reached the controller before the first deadline in **27 of 30 supervised trials**. Of 82 applied supervisor commands, 81 led to at least one new VLA sequence that reached the controller before that trial ended. An earlier instruction can be superseded before a new sequence is ready. Finger overrides and motion scales can act before the next prediction. No packet was submitted on the first two 4B bottles. The relay rejected all three updates to the third as late or invalid. Restricting the comparison to the 27 pairs with delivered guidance leaves zero placements on both sides.

Losses depend on whether the robot even lifted the cup. By 20 seconds the stock 9B arm running alone had lost 48 beads, against 14 with supervision. Neither version placed a cup. In the 16B pair the loss count moved in the other direction, from 48 to 78. These small samples give us no consistent evidence of spill prevention.

## How fast did each system respond?

| Controller | First motion command | First Astra command | VLA prediction |
|---|---:|---:|---:|
| Astra direct | 6.23 s | 6.21 s | — |
| π0.5-LIBERO | 0.10 s | — | 68 ms |
| π0.5 + Astra | 0.10 s | 2.87 s | 68 ms |
| Versal-9B | 2.00 s | — | 1,995 ms |
| Versal-9B + Astra | 2.05 s | 2.79 s | 2,002 ms |
| Tuned Versal-9B | 2.05 s | — | 2,021 ms |
| Tuned 9B + Astra | 2.05 s | 2.91 s | 2,031 ms |
| Versal-16B | 2.00 s | — | 1,976 ms |
| Versal-16B + Astra | 2.00 s | 3.41 s | 1,968 ms |
| Versal-4B | 2.00 s | — | 1,992 ms |
| Versal-4B + Astra | 2.03 s | 3.81 s | 1,996 ms |

The first two columns are medians across trials in which that signal arrived. First motion means the first available arm command. First Astra means receipt of a packet on the GPU host, including remote interaction time. The last column is the median time for a VLA prediction used during a trial, including the local model process and file exchange. The arm may be executing an older sequence while the model computes. These numbers describe this deployment.

We checked 29,039 control steps. 0 started more than one 50 ms period late. The largest start delay was 44.49 ms. All 13 controllers shared the same initial camera hash within each of the six scenes. The cameras change after movement begins. There were 90 applied direct and supervisor decisions with associated image packets. The [relay log](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/transmission.csv) records 4 additional packets that did not affect a trial.

## Controller roles

**Compare A, B, C and D first.** These repeat the controller roles from the [stationary experiment](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/four/README.md). The new experiment changes both target motion and response time. Differences from the earlier scores cannot isolate the effect of either change.

| ID | Who chooses the arm motion? | What can change during a trial? |
|---|---|---|
| A | The existing fixed depth routine | Estimates the object once, then follows the same sequence. |
| B | A fresh GPT‑6.3 Astra agent | Estimates positions from camera data and sends timed poses, finger commands and revisions. |
| C / D | π0.5‑LIBERO | C runs alone. In D, a second fresh Astra agent can update the instruction, slow down or control the fingers. |
| E / F | Versal‑9B | Stock checkpoint, alone and supervised. |
| G / H | Versal‑9B with the earlier café adapter | The same pair after training on stationary demonstrations. |
| I / J | Versal‑16B | Stock checkpoint, alone and supervised. |
| K | Specialized learned routine | Estimates a starting position from color and uses a previously learned path. If its detector cannot locate the object it holds still. |
| L / M | Versal‑4B | Stock checkpoint, alone and supervised. |

These conditions ran with the weights available for this test. The [π1 announcement](https://www.pi.website/blog/pi1) describes a separate model. We could verify a runnable [π0.5‑LIBERO checkpoint](https://github.com/Physical-Intelligence/openpi#checkpoints) but could not verify public π1 weights for this interface.

## What does real time mean here?

- Three bottles and three cups, one object at a time. Each controller faces the same six starting scenes. Objects ride the table through friction. The simulator drives only the source tabletop, along one axis by ±55 mm, reversing direction smoothly. Periods are 7.6, 8.4 and 9.2 seconds. The table is narrower than in the earlier experiment to clear the robot base.
- One simulated Franka Panda with two fingers. MuJoCo runs 25 physics steps of 2 ms per control step. A monotonic clock schedules 20 commands per second. We use the PGS solver with a pyramidal contact cone and 12 iterations. The renderer is recorded in the worker log.
- **First score at 12 seconds.** That is the original 240-command allowance at 20 Hz. We take a second reading at 20 seconds, up to 400 commands total. A settled delivery or a drop ends an attempt early. The extra eight seconds are part of the same attempt. The two readings must never be added together.
- Inference and camera delivery run asynchronously. The controller starts with zero arm motion and open fingers. When a command queue empties, it holds position and the current finger command. The simulator never waits for an agent response. We log the actual time, step count, holds and late ticks, including any compute overruns.
- A and K use their original routines. Each has one initial measurement. Neither receives an updated object position. K uses frozen coefficients fitted on 24 stationary demonstrations. A missing color detection is a failure to start.
- The VLAs run on the GPU host. Each gets upright head and wrist images with the appropriate camera convention and robot state. Each model warms up on blank images before a scored scene. An asynchronous request starts when at least four ticks have passed since the last request and the previous request has finished. The newest action sequence replaces the old one. π0.5 predicts 10 actions and Versal predicts 50. We adapt Versal’s right-arm camera targets to the Panda controller each tick. The two model families have different action formats and training histories.
- The VLA starts immediately in a supervised trial. An arriving instruction applies to the next inference call. A finger override or movement scale can change the current action. A supervisor cannot send a hand coordinate. The direct agent can, and its motion controller interpolates those targets without choosing the grasp. B receives no VLA actions.
- Two independent Astra sessions see the goal, RGB views, calibrated per-pixel depth coordinates, current hand pose, finger opening and force change. The latest camera pair is offered every eight steps. They can build their own camera analysis helpers. Agents have no evaluator coordinates, success flags or old grasp program. Session context persists across attempts within each role. A VLA runs locally on the GPU host while agent responses cross a network. A timing comparison includes both that connection and the agent interface.

## What counts as success?

1. **Grasp.** Both fingers touch the item simultaneously at a sampled step.
2. **Lift.** After a grasp, the base rises more than 25 mm above table height with at least one finger still touching.
3. **Place.** The item is lifted, released on the destination within the target zone, upright within 10°, moving less than 1.5 mm per step, and settled for ten consecutive steps.
4. **Clean transfer.** The item meets placement requirements without tipping beyond 45°, dropping below the table threshold or losing a bead. Every bead that leaves the cup counts once. Zero losses while the cup sits untouched say nothing about spill prevention during transport.

This is a small, custom MuJoCo test. These scores do not measure performance on LIBERO or on a physical robot. There is one trial per object and condition. The six scenes test different items, so a single additional success changes the displayed rate by almost 17 percentage points.

## What did Astra actually do?

In **B**, we supplied two cameras, depth measurements, a goal and a way to send timed hand poses. The fresh agent wrote [its own camera and waypoint helper](agents/pilot.py) during the experiment. It grouped visible points, chose grasp and destination targets, specified when to open and close, and sometimes sent a new plan. The helper reused a sequence of approach, close, lift, carry, lower, release and retract steps with common durations. The controller interpolated between targets.

That distinction matters. A human did not supply an object location or a previous successful transfer. The agent did write code with reusable timing. It sent eight plans across six attempts, including two revisions. It was planning in bursts while the controller kept executing at 20 Hz. It did not issue a fresh pose at every tick.

In **D, F, H, J and M**, a separate agent received live sensor updates and could send a new instruction, change finger behavior or reduce the motion scale. Only the VLA could choose the arm direction. An instruction could reach the simulator immediately, then wait for a policy prediction. If an earlier prediction was still running, the robot continued executing available commands.

### How can live guidance arrive too late?

On the short bottle with stock Versal‑9B, the robot sent a camera view to the VLA at 4.10 s. The first Astra instruction reached the simulator at 4.14 s. That prediction was already in flight. The VLA took the next view at 6.15 s, and its first motion based on the new text became available at 8.20 s. The supervisor sent a second instruction at 6.77 s. By the time the arm started using the first instruction, the agent had already revised it.

An explicit command to open the fingers takes a different path. It applies at the next control step without waiting for the VLA. The [guidance log](results/guidance.csv) separates these two events. This example explains why a supervisor can be active and still fail to correct a moving target.

### Three moments worth replaying

| Trial | What the log shows | What to look for |
|---|---|---|
| Short bottle · direct | First plan at 5.95 s. Close command at 7.10 s. The horizontal gap after that step was 80.5 mm. | The hand closed roughly a bottle width away. The log alone cannot distinguish a poor position estimate from a stale one. |
| Ivory cup · direct | First plan at 5.83 s. Placement after 219 steps, about 10.95 simulated seconds. Peak tilt was 7.91°. | The cup stays upright and keeps all 28 beads. |
| Jade cup · direct | A second plan arrived at 13.41 s. Placement came at step 372. One bead left the cup. | The second try changes the placement count at 20 seconds. The clean score stays the same. |

Two harder cases show why the score matters. With direct Astra, the coral cup reached the table with all 28 beads but tipped 56.93° on the way. With supervised π0.5, the wide bottle received a close override at about 2.53 seconds. It changed 39 finger commands but the bottle fell. A plan can affect the hand and still miss the goal.

The earlier 9B adapter changed timing without solving the first bottle. The stock model first closed at step 50 with a 231 mm horizontal gap. The tuned version first closed at step 181 with a 101 mm gap. The supervised tuned version first closed at step 179 with a 125 mm gap. Moving closer still left the hand too far away to secure the bottle.

## How much did movement change the fixed routine?

We ran [a separate local control](diagnostic.py) with the same arm, controller A, new table geometry and new contact settings. We turned only the table drive off and on. The starting images were identical within each pair. These twelve checks are outside the main benchmark.

| Fixed routine in the local simulator | Median horizontal gap at first close | Lifts | Clean transfers |
|---|---:|---:|---:|
| Table stopped | 7.7 mm | 3/6 | 0/6 |
| Table moving | 26.2 mm | 0/6 | 0/6 |

Movement made the initial alignment worse in this check. The stopped table also exposed trouble carrying the load. The earlier stationary benchmark used different physics settings and scored 4/6. We cannot attribute that whole difference to motion. The practical next test would compare the contact settings with the table stopped, before training on motion. [Control scores](results/motion-control.csv) · [Recorded control commands](results/motion-control.npz)

## What would we change next?

Use the same moving scenes and keep the supervisor’s job simple. Let it choose the object and specify that the cup must stay upright. Give a fast controller the job of estimating motion between camera frames and updating the hand target until the fingers make contact. Test that controller both with and without the supervisor. Score the distance at finger closure first, then the share of grasps that become stable lifts and clean placements. This is a proposed test. None of these trials used a supplied tracking skill.

## Audit the experiment

- [Summary](results/summary.csv) and [all trials](results/scores.csv) show results at both deadlines. The two checkpoints describe one continuous attempt. A two-finger grasp can be momentary. A lift can occur after tipping. Look at placement, tipping and loss together.
- [Astra commands](results/decisions.json) are the actual applied commands. [Guidance timing](results/guidance.csv) shows receipt, control step and how soon the next instruction reached a returned VLA sequence. The transport attaches the latest camera packet when sending. It may be newer than the image that informed the plan. Its timestamp is a lower bound on observation age, not a measurement of the agent’s reasoning time.
- [Camera archive](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/observations.zip) contains a pair of RGB views, the main depth point cloud in millimeters and the robot feedback associated with each applied agent packet. [Controller inputs](results/inference.json) give each VLA request, seed, instruction and time to produce a returned sequence. Requests that finished after the deadline do not count as applied.
- [Trace archive](results/commands.npz) stores arrays under a controller and scene ID such as `B-C2_actions` or `B-C2_trace`. Actions are the six normalized arm deltas and signed finger control sent to the simulated robot. The [trace schema](results/audit.json) names each column. Times are seconds from the start of that scene. Distances are in millimeters. The trace’s hand and object positions are measured after each control step. The object base coordinates are evaluator data and were hidden from the models.
- The controller log uses one-based step numbers. Agent `used` and VLA `step` and `used` are zero-based indices into that log. A `used` value of 119 means the 120th action.
- [Original trial logs and camera frames](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/results/runs.zip) contain the 78 compressed NumPy records, one per trial. Each includes native JPEG bytes and frame boundaries, the numeric trace, actions, summary, requests and decisions. Unpack the archive under `../work/motion/` and run `python -m moving.film` from the project root with Pillow, NumPy and FFmpeg installed. To validate the published package directly, leave the score files intact and run the verification below.
- [Verification](check.py) checks the score tables, action counts, timing, sensor packet IDs, model instructions, per-scene starting image hashes and the two deadlines. Use the [public archive](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/moving/results) for large files. Download observations.zip to `cafe/moving/results` and run `python -m moving.check` from `cafe/` with NumPy installed. The camera comparisons use four recorded frames per second. Each completed scene holds its last frame while the others finish.

## Software and run history

The two private Hugging Face Jobs each used one NVIDIA RTX PRO 6000 and EGL camera rendering. The first completed the non-Versal conditions. The initial Versal loader supplied `cuda` without a device index and stopped before any scored Versal attempt. We fixed it to `cuda:0` and resumed only the missing groups on a second worker of the same type. The supervisor session resumed for the later groups. No model was trained on these six moving scenes.

The π0.5 checkpoint was already trained for LIBERO. The Versal models used an eager PyTorch path with the single right arm enabled and 10 inference steps. For 16B, [the loader](infer.py) routes variable-length attention through PyTorch scaled dot-product attention. Absolute times depend on these implementation choices. The tuned 9B arm uses a previously saved adapter from 24 stationary café demonstrations. The same six starting images were checked across workers. A model’s opportunity to recover depends on its timing, the controller interface and the scene.

The launcher also accepts `--versal --submit` to reproduce the 32-minute recovery job after 30 earlier trials. Use `python -m moving.client --versal` with a separate `../work/motion/phase2` directory containing fresh agent directories. One run needs only the default launcher. The two launch modes are alternatives for complete and interrupted experiments.


Estimated GPU use was **$1.45** across both jobs at $2.75 per hour, using the platform’s start and finish timestamps. This includes setup and the failed loader. No separate paid Astra API was used.

## Inspect or repeat

The experiment is run from the directory containing `cafe.py`. [environment.py](environment.py) defines motion, [race.py](race.py) defines the clock and decision rules, [policy.py](policy.py) handles inference, and [bridge.py](bridge.py) accepts decisions. [worker.sh](worker.sh) records the software setup. The three Versal JSON files pin model revisions and checksums. The [public model repository](https://huggingface.co/kakusanjain/robot-manipulation-bench) holds the earlier adapter and routine coefficients. No new training occurs during this benchmark.

Run `python -m moving.launch` to validate the source package offline. Only `--submit` starts a paid HF job. The launcher checks the listed hardware price, limits runtime to 60 minutes and uses a private authenticated port. It requires an existing writable `../work/motion` directory without a previous job ID. Create subdirectories `runs`, `hand` and `supervise`. The relay runs separately with `python -m moving.client` using the signed-in local account. Each agent gets a copy of [console.py](console.py) in its own sensor directory and marks readiness by creating a file named `ready`. No agent or API key is bundled. A rerun with fresh agents will make different decisions.
