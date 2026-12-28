# Phase 1 · Grip checks and automatic retries

The new grip checks and retries ran in **42 trials**. A level hold of at least a quarter-second went from **18/42 to 34/42**. Clean deliveries by 20 seconds went from **2/42 to 1/42**. The other 36 trials repeated the two timing controls unchanged.

The arm looked for the object again in 32 trials. It closed again in **13**. Both fingers held contact for three readings on a retry in **12**. A repeated lift test passed in **11**. **0** finished cleanly after a retry. Each trial counts once per stage, even if the robot retried twice.

### Watch the same trial twice

[Download the offline comparison](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/grip.html) · [Side-by-side scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/scoreboard.csv) · [Experiment notes](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/README.md)

[Versal-9B film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/N.mp4) · [π0.5-LIBERO film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/P.mp4) · [Versal-16B film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/X.mp4)

To use the viewer, download the HTML file and open it in a browser. Both studies, all four VLA configurations and the shared direct Astra runs are embedded. Select the model, controller and object. Use the event list to jump to a failed test or a retry. The five-camera films show the new study in the same order as the earlier films. Their frames and positions come from the simulator logs.

| Time | Bottle | Time | Cup |
|---|---|---|---|
| 0 s | B0 · Short amber | 60 s | C0 · Coral |
| 20 s | B1 · Tall blue | 80 s | C1 · Jade |
| 40 s | B2 · Wide plum | 100 s | C2 · Wide ivory |

Each view has a 20-second slot. Finished trials hold the last recorded frame. Video is 4 frames per second. Control and measurements are 20 Hz, so the exact contact change can fall between images. The film clock is simulation time.

### Compare all five configurations

Read each arrow as **previous → Phase 1**. Counts use the same six starting scenes per setup. All columns use the 20-second window except the 12-second primary score. Beads lost are totals across cups, with up to 28 per cup. An untouched cup can lose zero beads.

| Setup | Attempts | Two fingers | Lift | Level ¼ s | Level 1 s | Placed | Clean by 12 s | Clean by 20 s | Beads lost ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original timing | 18 | 5 → 4 | 4 → 3 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 129 → 122 |
| Revised timing | 18 | 4 → 3 | 4 → 3 | 0 → 0 | 0 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 100 → 125 |
| VLA + tracker | 18 | 18 → 12 | 10 → 12 | 7 → 12 | 3 → 3 | 1 → 0 | 0 → 0 | 1 → 0 | 74 → 85 |
| VLA + tracker + Astra | 18 | 18 → 16 | 11 → 16 | 9 → 16 | 4 → 7 | 0 → 0 | 0 → 0 | 0 → 0 | 123 → 154 |
| Direct Astra + tracker | 6 | 6 → 6 | 4 → 6 | 2 → 6 | 1 → 2 | 1 → 1 | 0 → 0 | 1 → 1 | 0 → 17 |

The VLA rows pool three models, each tested on six starts. The direct Astra row is shared. Counting each attempt once, the clean deliveries in this run came from **A-B1**. Previously clean trials that no longer finished cleanly were **A-C2**, **P2-C1**.

### Break down the motion models

| Setup | Attempts | Two fingers | Lift | Level ¼ s | Level 1 s | Placed | Clean by 12 s | Clean by 20 s | Beads lost ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Versal-9B · Original timing | 6 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 43 → 20 |
| Versal-9B · Revised timing | 6 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 32 → 57 |
| Versal-9B · VLA + tracker | 6 | 6 → 5 | 3 → 5 | 1 → 5 | 0 → 1 | 0 → 0 | 0 → 0 | 0 → 0 | 18 → 39 |
| Versal-9B · VLA + tracker + Astra | 6 | 6 → 6 | 1 → 6 | 0 → 6 | 0 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | 34 → 66 |
| π0.5-LIBERO · Original timing | 6 | 3 → 3 | 3 → 3 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 78 → 78 |
| π0.5-LIBERO · Revised timing | 6 | 3 → 3 | 3 → 3 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 68 → 68 |
| π0.5-LIBERO · VLA + tracker | 6 | 6 → 5 | 6 → 5 | 5 → 5 | 3 → 2 | 1 → 0 | 0 → 0 | 1 → 0 | 56 → 31 |
| π0.5-LIBERO · VLA + tracker + Astra | 6 | 6 → 5 | 6 → 5 | 5 → 5 | 3 → 2 | 0 → 0 | 0 → 0 | 0 → 0 | 53 → 30 |
| Versal-16B · Original timing | 6 | 2 → 1 | 1 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 8 → 24 |
| Versal-16B · Revised timing | 6 | 1 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Versal-16B · VLA + tracker | 6 | 6 → 2 | 1 → 2 | 1 → 2 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 15 |
| Versal-16B · VLA + tracker + Astra | 6 | 6 → 5 | 4 → 5 | 4 → 5 | 1 → 1 | 0 → 0 | 0 → 0 | 0 → 0 | 36 → 58 |
| Direct Astra + tracker | 6 | 6 → 6 | 4 → 6 | 2 → 6 | 1 → 2 | 1 → 1 | 0 → 0 | 1 → 1 | 0 → 17 |

The two timing controls do not get the new checks. Across 36 runs per study, the count of lifts was 8 → 6, level holds were 0 → 0 and clean deliveries were 0 → 0. A change there illustrates run-to-run variation. The study used one repeat per case and did not freeze the agents’ decisions.

### Bottle versus cup with the new checks

| Setup | Attempts | Two fingers | Lift | Level ¼ s | Level 1 s | Placed | Clean by 12 s | Clean by 20 s | Beads lost ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Capped bottles | 21 | 21 → 15 | 11 → 15 | 7 → 15 | 2 → 2 | 0 → 1 | 0 → 0 | 0 → 1 | 0 → 0 |
| Open cups | 21 | 21 → 19 | 14 → 19 | 11 → 19 | 6 → 10 | 2 → 0 | 0 → 0 | 2 → 0 | 197 → 256 |

There are 21 attempts per object type. Each combines six VLA configurations and direct Astra across three starts. Each open cup contains 28 beads, so up to 588 beads could be lost across the 21 guarded cup attempts. A lower total can come from fewer pickups.

### Follow the wide plum bottle

[![Direct Astra's second retry, its lift test and the subsequent loss of contact](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/story.jpg)](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/P.mp4)

The direct Astra run **A-B2** started a second retry at 13.00 seconds. The grip passed at 14.05 seconds. Contact failed at 14.45 seconds. Over that interval the hand moved at most **2.63 mm** sideways while the bottle moved **24.82 mm**. Both fingers were off the bottle at the failure signal. That is a successful regrasp and an unsuccessful transfer. In **A-B1**, the tall bottle stayed in hand for 5.25 seconds between verification and release. The release began at 12.20 seconds, so that clean delivery only counts at the extended deadline. Both clocks start at the opening camera view.

### What failed after verification?

Across the 42 changed trials, the controller recorded **42 passed lift tests** in **34 trials**. Of those tests, 40 were followed by a failed hold signal, 1 by a release command and 1 by the trial ending before either event. For checks followed by a failed hold, the median time to detection was **1.27 seconds** of simulated time. A single trial can produce more than one test.

The evaluator confirms two fingers touching the target at 42 of the 42 checks that passed. At 29 of the 40 later failure signals, neither finger still touched the target. Some triggers come from one finger losing contact or the gap falling below 7 mm while contact remains. A failure signal calls for intervention. The separate drop score records whether the item actually fell below the table.

In 19 of those 40 failures, the hand had traveled no more than 50 mm sideways from the verification point. This distance is the maximum straight-line displacement in the horizontal plane. It excludes the vertical test lift.

The arm looked for the object again in 32 trials. It closed again in **13**. Both fingers held contact for three readings on a retry in **12**. A repeated lift test passed in **11**. **0** finished cleanly after a retry. Each trial counts once per stage, even if the robot retried twice.

**A request is only a proposal.** With Versal-16B and tracking alone, the model asked for a close on the short amber bottle, tall blue bottle and coral cup. No close reached the gripper in those trials. On the amber bottle, the VLA requested closure on 90 ticks, but no request met the controller’s alignment and approach conditions. A retry starts after a physical close, so it could never help those attempts.

**Running out of time.** On the jade cup with Versal-9B and tracking alone (**N2-C1**), the controller marked the first grip verified at 19.75 seconds. That left just 0.25 seconds to cross the gap and put the cup down. Even a successful grip test can happen too late.

The jade cup with π0.5 **P2-C1** shows the cost of being cautious. The controller detected a lost grip and located the cup again. It spent 178 ticks, or 8.90 seconds in total, in the tighter alignment check and never closed a second time. That run also had 82 ticks starting over 50 ms late. This is one failure trace. The data do not isolate the effects of the alignment threshold and timing lag.

**Next test.** Keep the same six starts and checkpoints. Compare the current controller with one that predicts slip from contact motion while the object is still held, slows down during a loss of stability and gently sets the object back on the source when possible. Separately test a maximum alignment time before reacquiring. Give each change its own run, and keep clean delivery at 12 seconds as the primary score. No later fix is included in these numbers.

### Did Astra get there in time?

Supervision reached 18/18 trials. In the 16 supervised trials where the hand closed, Astra had sent an input that took effect by the first closure in **10/16**. A command that arrived later could still affect the carry or retry. A gripper or pace request can affect the current tick. A new text instruction has to wait for the next prediction. Being on time gives the supervisor an opportunity, without proving it caused a particular outcome.

| Supervised VLA | Received input | Median first input | Input by first close | Commands applied | Clean by 20 s |
|---|---:|---:|---:|---:|---:|
| Versal-9B | 6/6 | 3.83 s | 5/6 | 14 | 0/6 |
| π0.5-LIBERO | 6/6 | 5.83 s | 0/5 | 11 | 0/6 |
| Versal-16B | 6/6 | 3.58 s | 5/5 | 15 | 0/6 |

The first input column measures delay from trial start, including camera transfer and planning.

On the tall bottle, Versal-9B alone (**N2-B1**) never closed the gripper. In **N3-B1**, Astra requested closure and a pace of 0.60× at about 7.4 seconds. The first pinch failed. The controller verified the retry at 14.75 seconds, then flagged failure at 17.15 seconds. Those two runs show a difference in behavior. One pair cannot tell us which change caused it.

In the 16 trials with a failed pinch, failed test or contact loss, the supervisor had an input applied by the first failure in 13. On the short amber bottle **P3-B0**, contact failed at 4.50 seconds. The first command reached the controller at 8.60 seconds. The arm couldn't use that input to save the first grip.

Direct Astra provided live plans in 6/6 trials. Across both roles the relay recorded 50 submissions and the simulator applied 48. We include late and unsuccessful attempts in the denominators. See the [timing by supervised trial](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/supervisor_timing.csv) and [complete command log](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/decisions.csv).

### Where the build came from

We wrote [the Phase 1 controller](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/guard.py) in this project. It extends [our previous tracking controller](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/2ec131dc893fdbe3f94971bfb2ac60bea4ff3779/tracking/control.py). The local controller uses hand-written rules and simulated touch. Model weights stayed fixed throughout both studies.

There are commercial precedents. The [Robotiq 2F-85 and 2F-140 manual](https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_UR_PDF_2026-03-17.pdf#page=64) describes a built-in feature that can move the fingers again if an object slips. Our controller also uses a camera to find a reachable object again after a miss. We used a simulated Panda gripper, with no Robotiq hardware or software.

[Calandra and colleagues](https://arxiv.org/abs/1805.11085) trained a robot to adjust a grasp with camera and touch data. [James and Lepora](https://arxiv.org/abs/2010.01928) tested slip detection on a tactile hand. Our code uses contact thresholds instead of their learned methods. It responds to a failed hold and can miss the earlier signs of slip. Those papers give context for the design. Their results do not establish how well our controller works.

We reused [Physical Intelligence’s openpi code](https://github.com/Physical-Intelligence/openpi/tree/215abfb217dbac7d5f1273282331b9b1866c0479) with its π0.5-LIBERO checkpoint, plus [LatentVerse Versal-9B](https://huggingface.co/LatentVerseTech/versal9b/tree/ddce17e3543c4ed3877619afc312e7bdc8b34474) and [Versal-16B](https://huggingface.co/LatentVerseTech/versal16b/tree/9e9dfdaaa3db08f17129a3e9cc352ba6981c9c10). We ran the released checkpoints without a café adapter. π0.5 already has LIBERO training. The worker uses the same model input conversion as the previous tracking study, including the corrected 16B reference view. All trials used the project's moving MuJoCo café simulation. These are custom tasks, separate from the published LIBERO benchmark.

### What the five configurations mean

| Row | Motion source | Local controller | Astra's role |
|---|---|---|---|
| 1 | VLA, original timing | None beyond normal robot control | None |
| 2 | Same VLA, revised timing | Skip motion samples made obsolete while predicting | None |
| 3 | Same VLA and revised timing | Camera tracking, plus the Phase 1 checks in the new run | None |
| 4 | Same VLA and revised timing | Same assistance as row 3 | Change the instruction, gripper request or pace while the simulation runs |
| 5 | Direct Astra, no VLA | Camera tracking, plus the Phase 1 checks in the new run | Choose waypoints, durations, angles and finger requests |

Three models × four VLA configurations × six starts gives 72 trials. The last six use direct Astra and appear in every film. They count **once**, bringing the total to 78. Rows 1 and 2 rerun the original control conditions to measure repeatability. Rows 3, 4 and 5 receive the controller changes. This comparison tests the bundle of tighter alignment, vertical verification, retries, transport limits and guarded opening together.

Two fresh GPT-6.3 Astra agents used separate role folders. They were instructed to work from the task, camera observations, estimated track, hand position, opening, simulated contact readings and force feedback. Exact scene parameters, model names and scores were withheld. Each role could learn from earlier views within its own sequence. The direct agent wrote a waypoint helper and a camera color filter during the run. It selected the numbers from live views. The supervisor could send words, a grip mode and a speed factor. It could not send exact motion coordinates. Neither role drives individual motors. The program kept running while decisions were in flight.

### What the hand actually does

1. **Find the moving object.** A calibrated depth camera checks the source side ten times a second. The tracker fits a circle to a visible wall and uses table motion to bridge brief occlusion. It starts helping within 120 mm. The model still has to approach and ask for an initial close.
2. **Line up and close.** The older build used a 9 mm alignment window. Phase 1 adds a 4 mm check on horizontal error and grasp height inside that window. Both fingers must report contact for three consecutive readings, with more than 9 mm between them. Contact alone can be misleading.
3. **Test the hold.** The controller aims for a 39 mm vertical lift and blocks sideways transport. It requires four readings in a row with at least 32 mm of hand rise, at least 24 mm of contact rise, less than 12 mm difference between them, no more than 8 mm change in opening, and a near-vertical hand. The verification signal is a local estimate.
4. **Carry or retry.** If the test passes, the planner chooses the horizontal direction. The controller caps the horizontal command and how fast it changes, keeps the gripper nearly vertical and limits the carry height. During transport, three consecutive missing two-finger readings or a gap below 7 mm trigger recovery. A missed pinch or a failed test can trigger it earlier.
5. **Look again.** The controller opens, backs up and looks for an object on the source side consistent with the earlier height and radius. It can make up to two recovery attempts. Each needs a fresh location and alignment. A rescan may end without a new closure if the target has fallen, moved away or stayed out of alignment. A retry uses the remaining clock and the current motion plan. The local controller supplies the repeat close, even if the upstream plan has moved on to opening. This gives the retry rule priority over the planner and can put them out of sync.
6. **Set down.** Two open requests over an estimated blue tabletop initiate lowering. The estimate comes from calibrated camera color and depth. The local controller opens near pickup height. The evaluator independently checks whether the object stays on the correct table.

The gripper reports idealized contact positions on its two simulated fingers. The rule never checks the target body's name, its true pose, hidden mass or the evaluator's score. It could feel the wrong surface. The evaluator alone inspects true object contact. Camera calibration, the shape assumption and the color of the destination are task-specific engineering choices.

### How a trial earns a clean delivery

The evaluator records simultaneous contact between both fingers and the target. A lift requires prior contact, a base above 25 mm and at least one finger still touching. A level lift needs both fingers, that same height and less than 15° of tilt for five consecutive 50 ms samples. The one-second column uses 20 consecutive samples. These two metrics are independent of the controller's verification flag.

For placement, the lifted object must rest inside the destination region on the blue surface after release, under 10° from upright, stable for ten samples. Clean delivery additionally excludes a tilt above 45° at any time, a fall below the table and any lost beads. The cup uses 28 small spheres as a spill proxy. They cannot reproduce real coffee sloshing.

The primary deadline is 12 seconds. The same attempt continues to 20 seconds unless placement or a drop ends it early. A brief hold, an issued release and a settled delivery answer different questions. These small results use one run per start and configuration. They cannot rank the models for general robotics.

### Execution and timing

A single Hugging Face RTX PRO 6000 job ran for 28.20 minutes. At $2.75 per hour that is **about $1.29 of GPU time**. We calculated the estimate from the job timestamps. Your invoice can differ. No additional inference API was called.

All six initial front and wrist camera pairs matched their [earlier hashes](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/2ec131dc893fdbe3f94971bfb2ac60bea4ff3779/tracking/results/audit.json). Each run used the same initial geometry, target, support trajectory and scoring as its corresponding earlier run. Contacts and decisions can then change the trajectory. We used two fresh Astra agent sessions, one for direct planning and one for supervision. Live agents could adapt across scenes within a role.

The worker never paused physics to wait for Astra. The renderer, model calls and network still take time. Of 27,931 ticks, **648** started more than 50 ms late, versus 70 of 27,155 previously. Maximum delay in the new study was 1358.4 ms. We kept those runs. Simulated time in the films follows control steps. Primary and extended scores use the recorded deadlines. No hard real-time guarantee follows from this setup.

The group order was direct, π0.5, Versal-9B, Versal-16B. VLA groups ran rows 1 to 4. Within each row, B0 to B2 came before C0 to C2. Seeds follow the same sequence per scene. Responses depend on wall-clock timing. The scene checks and hand-written rules were developed using the same task family, including local tests on B0 and C0 with artificial missed-contact readings. This is a repeated engineering check on known scenes, with no claim of generalization to unseen objects.

### Recheck the measurements

| Evidence | What to look for |
|---|---|
| [Previous study](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/2ec131dc893fdbe3f94971bfb2ac60bea4ff3779/tracking) · [compact score table](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/scoreboard.csv) · [78 matched pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/matched.csv) | Every before and after result, including losses |
| [Trial scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/trials.csv) · [grip events](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/events.csv) · [hold durations](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/holds.csv) | Times, retries and per-trial behavior |
| [Outcomes](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/outcomes.csv) · [timing](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/supervisor_timing.csv) · [raw decisions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/decisions.csv) | First contact, time to first command and applied decisions |
| [Runs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/runs.zip) · [observations](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/observations.zip) | Raw actions, controller requests, contact readings, physics measurements and recorded frames used by the agents |
| [Timing audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/audit.json) · [paired totals](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/phase1.csv) · [receipt log](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/requests.csv) | Clock delays, matching initial views, numbers of submissions |
| [Controller](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/guard.py) · [tests](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/test_guard.py) · [replay audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/audit.py) | How the rules work and how to reproduce the analysis |

From the repository directory containing `cafe.py`, with NumPy, SciPy and Pillow installed, run the following. The GitHub code copy omits large media. For that copy download the two linked archives into `grip/results/` first. Verification checks all 78 pairs and recreates the primary measurements on CPU.

```sh
python -m unittest tracking.test_control grip.test_guard
python -m grip.audit --verify
```

Each NumPy record stores a JSON report, commands, motion proposals, a time trace and camera frames. `history` has six fields per tracked step. They are touch on fingers 1 and 2, verification active, recovery searches begun, total close events and estimated destination overhead. `touch_mm` records median world height of each contact patch and uses null for missing contact. The rule uses differences in height. An event's first step is 1. Event time is (step − 1) / 20. In contrast, `control_tick` in the decision log starts at 0. The per-scene timing control rows have no tactile history.

For a new run create an empty sibling `work/grip` directory with `runs`, `hand` and `supervise` folders. Copy only the corresponding [direct](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/grip/agents/hand) or [supervisor](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/grip/agents/supervise) console helpers to each role. A fresh agent in each folder writes a ready file and watches the current packet. Specify two live decision makers separately. The console helpers alone cannot substitute for them. The launcher defaults to a package check. Running `python -m grip.launch --submit` uses paid Hugging Face credits. The relay is `python -m grip.client`. Generate tables and archives with `python -m grip.audit --pack` and videos with `python -m grip.film` using FFmpeg. Downloaded observations include the frames for applied decisions. Submitted commands and receipt status are retained separately.

[Read the field guide lesson](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/grip.md) · [Full field guide PDF](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/robot-models.pdf)
