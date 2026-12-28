# Moving tabletop study 2 · Timing and local tracking

**With tracking, both fingers reached the object in 18/18 VLA trials, up from 4/18 with timing alone. Lifts rose from 4 to 10. Only tracked π0.5 and direct Astra with tracking finished a clean delivery. Each delivered one cup after the 12-second cutoff.** Astra reached 14/18 supervised trials by 12 seconds and 15/18 by 20 seconds. In 7 of those 15, both fingers had already touched the object.

[Read the illustrated lesson](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/tracking.md) · [Offline field guide](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/index.html) · [Scores for every attempt](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/trials.csv)

## Watch the same start five ways

[π0.5-LIBERO](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/P.mp4) · [Versal-9B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/N.mp4) · [Versal-16B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/X.mp4)

Each movie has five views on one timeline. Trials are recorded separately and synchronized by simulation step. The columns show original timing, revised timing, revised timing plus tracking, that same setup with live Astra supervision, then Astra sending a path directly with tracking. The direct column reuses one run across the three films. The camera shows four images per second. An early finish holds the last frame.

| Start in film | Scene | Start in film | Scene |
|---|---|---|---|
| 0 s | B0 · Short amber bottle | 60 s | C0 · Coral cup |
| 20 s | B1 · Tall blue bottle | 80 s | C1 · Jade cup |
| 40 s | B2 · Wide plum bottle | 100 s | C2 · Wide ivory cup |

## Results on the shared starts

The primary score counts clean deliveries by **12 seconds**. Each trial continues to **20 seconds** or an early terminal event, with no reset between readings. The first five columns below use the full attempt. Bead loss is a count out of 84 in the three cups. Every other count is out of six attempts.

| Setup | Contact | Lift | Level lift | Placed | Beads lost | Clean by 12 s | Clean by 20 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Versal-9B · original timing | 0 | 0 | 0 | 0 | 43 | **0/6** | **0/6** |
| Versal-9B · timing fix | 0 | 0 | 0 | 0 | 32 | **0/6** | **0/6** |
| Versal-9B · timing + tracker | 6 | 3 | 1 | 0 | 18 | **0/6** | **0/6** |
| Versal-9B · tracker + Astra | 6 | 1 | 0 | 0 | 34 | **0/6** | **0/6** |
| π0.5-LIBERO · original timing | 3 | 3 | 0 | 0 | 78 | **0/6** | **0/6** |
| π0.5-LIBERO · timing fix | 3 | 3 | 0 | 0 | 68 | **0/6** | **0/6** |
| π0.5-LIBERO · timing + tracker | 6 | 6 | 5 | 1 | 56 | **0/6** | **1/6** |
| π0.5-LIBERO · tracker + Astra | 6 | 6 | 5 | 0 | 53 | **0/6** | **0/6** |
| Versal-16B · original timing | 2 | 1 | 0 | 0 | 8 | **0/6** | **0/6** |
| Versal-16B · timing fix | 1 | 1 | 0 | 1 | 0 | **0/6** | **0/6** |
| Versal-16B · timing + tracker | 6 | 1 | 1 | 0 | 0 | **0/6** | **0/6** |
| Versal-16B · tracker + Astra | 6 | 4 | 4 | 0 | 36 | **0/6** | **0/6** |
| Astra direct + tracker | 6 | 4 | 2 | 1 | 0 | **0/6** | **1/6** |

No trial passed by 12 seconds. The two clean deliveries by 20 seconds were A-C2 (direct Astra with the ivory cup) and P2-C1 (tracked π0.5 with the jade cup).

**How many runs?** Three VLAs × four conditions × six starts, plus six direct runs, gives 78. We verified six matching pairs of initial camera views across the 13 rows using the hash of each combined front and wrist image. These are the same challenge cases that motivated the fix. There is no fresh holdout, randomized condition order or repeated seed for each scene. Model speed, network delay and which actions were executed vary. Interpret the changes as paired observations.

**What changed within a pair?** Each cell shows improved / unchanged / worse on 18 matched starts at 20 seconds. Timing compares row 2 to row 1. Tracking compares row 3 to row 2. Supervision compares row 4 to row 3. The direct arm has different control authority, so it is excluded here.

| Added | Contact | Lift | Level lift | Clean delivery |
|---|---:|---:|---:|---:|
| Timing | 1 / 15 / 2 | 1 / 16 / 1 | 0 / 18 / 0 | 0 / 18 / 0 |
| Tracker | 14 / 4 / 0 | 7 / 10 / 1 | 7 / 11 / 0 | 1 / 17 / 0 |
| Supervision | 0 / 18 / 0 | 3 / 13 / 2 | 3 / 14 / 1 | 0 / 17 / 1 |

## What each part actually controls

- **1 · Original timing** restarts every new prediction at its first sample. The 16B input correction is in all four 16B conditions, including this row. Use the [archived version](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/979eb8e58c7b3f5efbbb2ae59145788e75b86d04/moving) for the original worker and the [diagnosis](../moving/diagnosis/NOTES.md) for why the reference mattered.
- **2 · Revised timing** uses sample zero on the first plan or for less than 3 mm of hand motion. Otherwise, for Versal’s absolute poses, it searches the elapsed prefix for the closest position and rotation, with a slight preference for later samples. For π0.5’s ten relative moves it skips up to six elapsed steps. Both reserve at least four predicted samples. Replanning can replace a chunk before it runs out. When no sample is available, the base command has zero arm movement and the last finger signal. The tracker and supervisor may still intervene.
- **3 · Add local tracking.** A calibrated depth camera updates at 10 Hz. Code fits a circle to the lower wall on the source side and follows a visible table edge through brief occlusions. It rejects estimates older than 16 control steps. Once motion starts it can veto a close even before the hand is near the object. Within a predicted 120 mm horizontal gap, it also steers the arm and wrist. It centers to within 14 mm before descending to the grip band. Tall objects over 110 mm get an 82% height target. Short objects get 57%. The final alignment test uses less than 9 mm of horizontal and vertical error and at least 68 mm of finger opening. A close request is required. During closure, it steadies the gripper for about 0.4 seconds, then checks width. With a hold, it limits wrist and translation, blocks lateral movement until the hand rises 25 mm and returns control after release. It cannot initiate the lift or choose where to carry. The guard is hand-written for round objects and this source surface. The tracker has no access to object IDs, true object coordinates or scores.
- **4 · Add supervision.** A fresh GPT‑6.3 Astra agent sees synthetic RGB, calibrated depth and wrist views, the tracker estimate, current hand and finger readings, a wrist force-change reading, time and task. The VLA can act immediately. Astra can update text for the next prediction and scale or override speed and grip. It cannot send a target pose in this role. The local guard runs after those changes. The agent can inspect the packets through its own helper. Only the packet associated with each decision is known. The agent used tracker feedback and had access to the images.
- **A · Direct Astra with tracking.** A second fresh GPT‑6.3 Astra agent sent a sequence of timed positions and grip choices per scene. Its [helper](agents/hand/pilot.py) used a live tracked center and velocity, an approach, close, lift, carry and release sequence, and a target chosen by the agent. The simulator interpolated those positions, then the same local tracker and robot controller ran. This approach combines a general model with programmed movements. Astra sent one plan per attempt. It did not generate each motor command.

The two agents had separate observation folders and roles. They were instructed to use only the task and sensor interface, without scores or model names. A role continued across scenes. This is a procedural separation within one workspace. Each agent can adapt its decisions based on earlier attempts. We tested controller changes with released weights, without training.

**What happened with supervision?** Across the three VLAs, lifts went from 10/18 with tracking to 11/18 with supervision. Versal-16B went from one level lift to four. Versal-9B fell from one to zero and π0.5 stayed at five. The 16B cup trials lost 36 beads under supervision versus zero with tracking alone. No supervised setup finished a clean transfer. A model that leaves an item on the table can lose fewer beads than one that tries to carry it.

## When could Astra have influenced the motion?

| With supervision | Active by 12 s | Active by 20 s | Inputs used | First input after contact | First applied | Image age |
|---|---:|---:|---:|---:|---:|---:|
| Versal-9B | 6 | 6 | 15 | 3 | 5.08 s | 3.75 s |
| π0.5-LIBERO | 2 | 3 | 9 | 3 | 4.30 s | 4.30 s |
| Versal-16B | 6 | 6 | 23 | 1 | 4.70 s | 3.58 s |

Times are medians among reached trials. First applied is the wall time since the trial started. Image age is elapsed time since the corresponding source tick at application, including transmission and agent turnaround. It is a different quantity from model inference time.

The supervisor sent 47 applied inputs. Direct Astra supplied six plans. Across both roles the client logged [63 submissions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/requests.csv) and 53 inputs were applied. Rejected retries with the same camera key share one receipt in the relay table. The [relay log](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/relay.csv) distinguishes submission from use. Only messages in [decisions.csv](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/decisions.csv) affected the controller inputs. A zero-input assignment is retained, since the arm never stopped for an agent.

The first π0.5 bottle trial ended while the agent’s local command monitor buffered output. The next two bottle instructions were rejected after the scenes passed. These three trials cannot establish what timely guidance would have done. In the jade cup case, the opening observation led to a close request at 4.30 s when two-finger contact had already ended. Read the [agent timing table](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/supervision.csv) before attributing a win or loss to Astra.

## Where plans fall behind

| Setup | Plan ms | Skipped ahead | Gap Δ mm | Backtrack mm | Asked mm | Sent mm | Sent in |
|---|---:|---:|---:|---:|---:|---:|---:|
| Versal-9B · original timing | 2010.9 | 0 / 54 | 64.0 | 114.5 | 177.8 | 177.8 | 6 |
| Versal-9B · timing fix | 2007.1 | 36 / 45 | 42.8 | 0.1 | 178.1 | 178.1 | 6 |
| Versal-9B · timing + tracker | 2008.7 | 36 / 48 | 6.3 | -2.1 | 177.8 | 3.8 | 6 |
| Versal-9B · tracker + Astra | 2037.7 | 33 / 42 | -1.0 | -14.9 | 177.8 | 4.2 | 6 |
| π0.5-LIBERO · original timing | 68.1 | 0 / 479 | -57.1 | -58.2 | 91.3 | 91.3 | 6 |
| π0.5-LIBERO · timing fix | 68.2 | 359 / 525 | -63.6 | -59.3 | 81.7 | 81.7 | 6 |
| π0.5-LIBERO · timing + tracker | 68.6 | 403 / 478 | -69.6 | -63.6 | 4.4 | 4.3 | 6 |
| π0.5-LIBERO · tracker + Astra | 68.4 | 352 / 478 | -69.6 | -63.6 | 4.4 | 4.3 | 6 |
| Versal-16B · original timing | 2046.1 | 0 / 46 | 106.7 | 99.4 | 135.9 | 135.9 | 6 |
| Versal-16B · timing fix | 2026.8 | 36 / 46 | 17.6 | -9.8 | 183.9 | 183.9 | 6 |
| Versal-16B · timing + tracker | 2020.4 | 38 / 48 | -7.3 | -8.3 | 140.3 | 2.9 | 6 |
| Versal-16B · tracker + Astra | 2005.5 | 46 / 54 | -13.1 | -18.5 | 183.7 | 3.8 | 6 |
| Astra direct + tracker | — | 0 / 0 | — | — | 5.9 | 2.4 | 6 |

**Plan ms** measures median wall time per used prediction in our worker, including data exchange. **Skipped ahead** counts replacement plans with nonzero offsets over all used plans. **Gap Δ** compares horizontal hand-to-object distance just before the first replacement with the distance 10 ticks later. Negative means closer. **Backtrack** is the reduction in 3D distance back to the hand pose at capture in that interval. Positive values mean moving back toward that prior pose. **Asked** and **Sent** are the median horizontal gaps measured immediately after the first requested and first executed close, respectively. **Sent in** counts trials that ever received a close command. A missing close is excluded from that median. Different commands affect later observations. Treat gaps as diagnostics.

On B0, Versal‑9B asked to close about 231 mm from the bottle before the second prediction was ready. The timing fix skipped 21 samples at that first replacement, too late for the first close. With the tracker, the first request came at step 48 and the first close command at step 182. After the latter, the horizontal gap was 0.75 mm. Both fingers made contact on step 188. The loose lift rule fired at step 400 despite a peak tilt above 90°. The level lift rule never passed. This is why the final outcome matters.

### Did the fingers keep holding?

In both tracked jade cup attempts with π0.5, the base was 158 mm above the surface when contact vanished at 4.10 seconds. The close signal was still on. Only P2-C1 made two-finger contact again at 12.90 seconds and eventually delivered. The original drop rule means falling below table height. Losing a grip and recovering on a surface can still score clean.

We added a separate [contact check](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/contact.csv) after seeing this pattern. After a level lift it finds the first five consecutive samples with neither finger in contact. It flags a separation if the base is over 25 mm up at the first sample and the close signal stays positive for all five steps before and all five starting at separation. This flags a possible slip. It cannot by itself distinguish dynamics from perception, controller behavior or contact modeling. It does not change benchmark scores.

## Scoring protocol

1. Each independent trial uses a simulated Panda arm. A tan tabletop oscillates up to ±55 mm at a period of 7.6, 8.4 or 9.2 seconds. Friction moves the bottle or cup. The destination is static. The simulator steps 25 times per 50 ms command.
2. Contact requires both fingers on the item in the same step. The historical lift flag requires a prior or current contact, the base more than 25 mm above the tabletop and at least one finger touching. A brief level lift is stricter. Both fingers must touch, with the base above 25 mm and tilt below 15°, for five consecutive steps. This 0.25-second check is a separate diagnostic.
3. A placement requires a lift, a release without gripper contact, destination contact inside the goal, base within 7 mm of the surface, movement under 1.5 mm per step and tilt below 10° for ten steps. Clean requires placement, no tilt past 45°, no drop more than 35 mm below table height, and zero beads lost. A cup holds 28 simulated beads. Any bead leaving the scoring cylinder counts once even if it returns. The capped bottle has no spill test. No continuous fluid simulation was used.
4. Placement or a drop ends a trial. A second snapshot extends the deadline from 12 to 20 seconds in the same episode. Models warm up between groups. During a trial the simulation never waits for a remote planner or a pending prediction. It samples the latest available input. Asynchronous rendering and computing still incur jitter. Of 27,155 recorded ticks, 70 began over 50 ms late. The maximum start lag was 209.2 ms. The no-pause protocol does not guarantee every tick is punctual.

## Model versions and cost

- [π0.5-LIBERO](https://github.com/Physical-Intelligence/openpi/tree/215abfb217dbac7d5f1273282331b9b1866c0479) uses the LIBERO-specific pretrained checkpoint and the [pinned assets](../standard/pi05.py). Its prior task training differs from the two general Versal releases.
- [Versal-9B](https://huggingface.co/LatentVerseTech/versal9b/tree/ddce17e3543c4ed3877619afc312e7bdc8b34474) and [Versal-16B](https://huggingface.co/LatentVerseTech/versal16b/tree/9e9dfdaaa3db08f17129a3e9cc352ba6981c9c10) use stock weights, the single-right-arm mask, ten model steps, standard speed with the [portable attention adapter](../moving/infer.py), and 50 decoded target poses. These timings include our integration overhead. For 16B, the first image of a subtask goes into the [documented reference field](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/inference/loader.py#L760-L763). For 9B it is vit_0.
- Hardware was one Hugging Face RTX PRO 6000 job with the EGL renderer. The recorded job duration of 27.53 minutes at $2.75 per hour implies **$1.26 estimated compute**. This includes setup and waiting between groups. The estimate uses job timestamps. Billing may differ. No separate paid inference API or new fine-tuning was used.
- Groups ran in fixed order, A then P then N then X. Within a VLA the order was 0–3, with B0–B2 and C0–C2 for each. Prediction seeds begin at 42 + 100 times the scene index, then increment per request. The next request can see a different state when real-time latency changes. Agent timing and trajectories need not reproduce bit for bit.

## Files for an independent check

| File | How to use it |
|---|---|
| [Trial data](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/trials.csv) · [scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/summary.csv) | Pivot by scene and controller. P, N and X mean π0.5, 9B and 16B. Suffixes 0–3 correspond to setups 1–4. A means direct Astra. |
| [Score snapshots](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/scores.json) · [audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/audit.json) | See both cutoffs, lag, hashes, and names and order of array columns. |
| [Plan handoffs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/handoffs.csv) · [inference](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/inference.json) | Map request time to first use, plan offset, instruction and seed. A last request may complete after a trial ends. |
| [Command timing](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/decisions.csv) · [inputs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/actions.json) · [observations](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/observations.zip) | Every applied decision has an image key. Filenames use condition, scene and command number. Timing columns refer to the robot clock. |
| [Raw trial packages](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/runs.zip) | 78 NumPy archives. Each contains the 20 Hz traces, auxiliary fields, raw prediction chunks that entered the loop, base command, requested command after supervision, final action, local mode and 4 fps JPEG frames with byte offsets. |
| [Matched differences](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/pairs.csv) · [comparison](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/comparison.csv) | Each difference is later minus earlier on the same scene. More beads lost, more drops and more tips are worse. |
| [Player data](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/player.json) | Per-step measurements for the local replay, including finger contacts, tilt, intervention status and cumulative applied commands. |

Trace step numbers start at one. Decision control_tick and request and start indices in the handoff table start at zero. An applied command at tick 86 affects the 87th step. Positions are millimeters. Hand position and object location in the trace are measured after the step. The aperture and tracker fields describe the preceding observation. Positive grip signals request closing. Only the evaluator and offline analysis use true object poses. For the three command streams, raw is the controller-ready action before supervision, requested is after supervision, and actions is after local tracking. A direct path uses millimeters, Euler angles in degrees and durations counted in 50 ms ticks.

### Recompute results without a GPU

Use the folder containing cafe.py in this repository, or the cafe subfolder of the code checkout. Put the two ZIP files from the public release under tracking/results. The small tables are published alongside them. Python 3.12 with NumPy and SciPy handles the reports and controller tests. Install Pillow for the worker adapter test.

```sh
python -B -m tracking.evidence
python -B -m unittest moving.test_reference tracking.test_control
python -B -m tracking.launch
```

The first command verifies the archives, matches decisions to camera hashes, checks plan indexing, checks observer and action ordering, and regenerates the result tables in a temporary directory for bytewise comparison. The second command is a local regression test. The third only validates the package. To regenerate the movies, extract runs.zip so a working directory contains runs/01.npz through runs/78.npz and run `python -B -m tracking.film --source PATH` with Pillow and FFmpeg.

### Run a fresh experiment

Use a new checkout and an empty sibling work/track directory with hand, supervise and runs subfolders. Review [launch.py](launch.py) and [worker.sh](worker.sh). The explicit `--submit` option on tracking.launch starts a paid job, with a price guard and 60-minute limit. A separately signed-in Hugging Face client must run `python -Bu -m tracking.client` from the same root while the job runs. Model downloads use public assets. The account token stays on the client. Do not commit credentials, the active job file or private relay folders.

Provide two separate live decision makers with just their own role folder. Copy the console.py helper from [agents/hand](agents/hand) or [agents/supervise](agents/supervise) into that folder. They signal readiness with a ready file before their groups and submit inputs tied to a fresh observation key. These helpers do not start or simulate an Astra agent. The schema for the two control interfaces is in [moving/bridge.py](../moving/bridge.py). Watch the timestamps. Buffered console output can delay agent responses. After 78 trials, run `python -B -m tracking.report`, `python -B -m tracking.relay_log` and `python -B -m tracking.evidence --pack` on the new run.
