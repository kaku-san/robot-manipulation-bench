# Moving tabletop · Can the hand catch up?

A bottle or an open cup rides a sliding tabletop. The robot must pick it up, move it to the fixed blue table, let go and leave it upright. A cup starts with 28 loose beads. A clean transfer keeps all of them inside. A bead is a simple spill indicator. The simulator cannot predict the behavior of hot coffee.

**Read the first four rows together.** These repeat the controller roles from the [stationary experiment](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/four/README.md). The new experiment changes both target motion and response time. Differences from the earlier scores cannot isolate the effect of either change.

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

These are the planned conditions. A row needs a valid trial log to earn a score. The [π1 announcement](https://www.pi.website/blog/pi1) describes a separate model. We could verify a runnable [π0.5‑LIBERO checkpoint](https://github.com/Physical-Intelligence/openpi#checkpoints) but could not verify public π1 weights for this interface.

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

## Inspect or repeat

The experiment is run from the directory containing `cafe.py`. [environment.py](environment.py) defines motion, [race.py](race.py) defines the clock and decision rules, [policy.py](policy.py) handles inference, and [bridge.py](bridge.py) accepts decisions. [worker.sh](worker.sh) records the software setup. The three Versal JSON files pin model revisions and checksums. The [public model repository](https://huggingface.co/kakusanjain/robot-manipulation-bench) holds the earlier adapter and routine coefficients. No new training occurs during this benchmark.

Run `python -m moving.launch` to validate the source package offline. Only `--submit` starts a paid HF job. The launcher checks the listed hardware price, limits runtime to 60 minutes and uses a private authenticated port. It requires an existing writable `../work/motion` directory without a previous job ID. Create subdirectories `runs`, `hand` and `supervise`. The relay runs separately with `python -m moving.client` using the signed-in local account. Each agent gets a copy of [console.py](console.py) in its own sensor directory and marks readiness by creating a file named `ready`. No agent or API key is bundled. A rerun with fresh agents will make different decisions.
