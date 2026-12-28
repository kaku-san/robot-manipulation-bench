# Moving bottle and cup · Phase 3

**The key distinction is holding versus delivering.** For the 42 trials using the local controller, the number of level two-second holds changed from 1 in Phase 1 to 1 in Phase 2 and 28 in Phase 3. The clean deliveries by 20 seconds were 1 → 0 → 0. A steady pickup only tests the beginning of the trip.

[Open the synchronized replay offline](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/force.html) · [π0.5-LIBERO replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/P.mp4) · [Versal-9B replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/N.mp4) · [Versal-16B replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/X.mp4)

![Direct Astra and the jade cup at three points during the transfer](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/story.jpg)

Direct Astra · Jade cup. The final open request ended at 17.90 s. The hand reached the release zone at 18.15 s and continued holding the cup.

## What changed on the robot?

Think about carrying coffee. If your fingers barely touch the top, the cup can twist. Squeezing harder can also disturb the cup. Even if it arrives upright, lifting your hand while a finger is still touching the rim can knock it over.

1. **Phase 1 checked the grasp.** Center on the moving target, ask for contact on both fingers, then try a short vertical lift. If contact fails, back away and search again up to twice.
2. **Phase 2 added a pause in arm motion.** Keep the hand within 5 mm of its anchor for 40 consecutive control intervals. A pad moving down 3 mm or a finger gap changing 2 mm for two readings signals possible slip. Missing contact brakes immediately. Start transport gradually, limiting lateral requests to 20%, 50% and 100% of the local limit. Simulation time keeps running.
3. **Phase 3 changes three decisions.** Aim slightly higher, adjust squeeze from the contact readings and verify finger clearance after opening. The same local rules serve both tracked VLA configurations and direct Astra. We wrote them in this project. No VLA weights changed, and there was no new model training.

## The five configurations

| Setup | Runs per phase | Level 1 s | Level 2 s after check | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original timing | 18 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 122 → 146 → 107 |
| Timing fix | 18 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 125 → 143 → 103 |
| Local controller | 18 | 3 → 5 → 13 | 0 → 0 → 9 | 0 → 0 → 0 | 0 → 0 → 0 | 85 → 100 → 2 |
| Controller + Astra | 18 | 7 → 4 → 17 | 0 → 0 → 15 | 0 → 0 → 0 | 0 → 0 → 0 | 154 → 129 → 0 |
| Direct Astra + local controller | 6 | 2 → 2 → 6 | 1 → 1 → 4 | 0 → 0 → 0 | 1 → 0 → 0 | 17 → 55 → 0 |

Each arrow reads **Phase 1 → Phase 2 → Phase 3**. The first two rows repeat the same code each time. They show the variation possible across runs. The next two add the phase-specific controller to the timing fix. Direct Astra has its own clocked waypoints and the same local grip controller, with no VLA. The local controller supplies alignment, a short test lift, retries, motion constraints and set-down logic. A VLA or direct Astra still has to request horizontal travel and opening.

- **Original timing** starts each fresh model prediction at its first action. **Timing fix** can skip stale actions when a previous command moved the hand during inference.
- **Local controller** can correct motion once the estimated target is within 120 mm. A VLA still has to approach and request closure. **Controller + Astra** adds an external supervisor that can change the instruction, pace and finger request. It cannot issue arm coordinates.
- **Direct Astra** selects timed hand poses and grip commands from camera and sensor packets. It still relies on the same controller and simulator. The six direct runs appear alongside every VLA in the videos but count once.

## All policies on the same starts

| Setup | Runs per phase | Level 1 s | Level 2 s after check | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO · Original timing | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 78 → 80 → 70 |
| π0.5-LIBERO · Timing fix | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 68 → 77 → 79 |
| π0.5-LIBERO · Local controller | 6 | 2 → 2 → 5 | 0 → 0 → 3 | 0 → 0 → 0 | 0 → 0 → 0 | 31 → 48 → 0 |
| π0.5-LIBERO · Controller + Astra | 6 | 2 → 2 → 6 | 0 → 0 → 5 | 0 → 0 → 0 | 0 → 0 → 0 | 30 → 48 → 0 |
| Versal-9B · Original timing | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 20 → 47 → 21 |
| Versal-9B · Timing fix | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 57 → 22 → 0 |
| Versal-9B · Local controller | 6 | 1 → 1 → 4 | 0 → 0 → 4 | 0 → 0 → 0 | 0 → 0 → 0 | 39 → 52 → 0 |
| Versal-9B · Controller + Astra | 6 | 4 → 0 → 5 | 0 → 0 → 5 | 0 → 0 → 0 | 0 → 0 → 0 | 66 → 58 → 0 |
| Versal-16B · Original timing | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 24 → 19 → 16 |
| Versal-16B · Timing fix | 6 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 44 → 24 |
| Versal-16B · Local controller | 6 | 0 → 2 → 4 | 0 → 0 → 2 | 0 → 0 → 0 | 0 → 0 → 0 | 15 → 0 → 2 |
| Versal-16B · Controller + Astra | 6 | 1 → 2 → 6 | 0 → 0 → 5 | 0 → 0 → 0 | 0 → 0 → 0 | 58 → 23 → 0 |
| Direct Astra + local controller | 6 | 2 → 2 → 6 | 1 → 1 → 4 | 0 → 0 → 0 | 1 → 0 → 0 | 17 → 55 → 0 |

There are four VLA setups × three policies × six scenes plus six direct runs. Across three phases we matched **234 trial records**. Phase 3 is the only new set of 78. We checked the controller and scene IDs, model labels and initial front and wrist image hashes against the earlier studies. Matching the start cannot fix model latency or guarantee identical later camera frames. Each model and setup gets only one attempt on each of six familiar development scenes. We used these scenes for engineering checks too. Treat differences as observations on this task.

**What changed on the same starts?** Against Phase 2, 27 of the 42 gained a level two-second hold and 0 lost one. Against Phase 1, the equivalent counts were 27 gained and 0 lost. Phase 1 allowed immediate travel. Its two-second metric measures level support during that interval, even if the hand moved.

## How far did they get?

| What happened | Bottle runs / 21 | Cup runs / 21 | All / 42 |
| --- | ---: | ---: | ---: |
| Verified a short lift | 18 | 20 | 38 |
| Hand passed the two-second hold | 18 | 12 | 30 |
| Object stayed level for two seconds after verification | 18 | 10 | 28 |
| Object and hand also stayed within 5 mm | 4 | 5 | 9 |
| Triggered at least one slip warning | 18 | 18 | 36 |
| Started the speed ramp | 17 | 12 | 29 |
| Reached the middle limit | 10 | 11 | 21 |
| Reached the full limit | 3 | 10 | 13 |
| Commanded opening | 0 | 0 | 0 |
| Verified finger clearance | 0 | 0 | 0 |
| Clean at 20 s | 0 | 0 | 0 |

The hand check and object check answer different questions. The hand can stay in place while the object tilts inside the fingers. We use the simulator's target identity, orientation and height only for scoring. The controller receives measured hand pose, camera estimates, finger spacing and contact readings. It does not receive true item position, mass, spill score or a success flag.

During travel, **4 of 42** crossed to positive y while still supported and level. That only means crossing the middle of the workspace. **2** entered the permitted release region during travel or lowering. **1** had any overlap between that region and an open request. 1 of 42 trials began lowering. 0 commanded opening and 0 confirmed finger clearance. On the jade cup, a 350 ms extension would have let lowering begin on the recorded readings. It cannot prove a clean release.

### Where the closest attempts stopped

**Versal-16B and the wide ivory cup.** With the local controller and no Astra, lowering began at 19.10 s. At the deadline, the base was still 6.5 mm above the table, tilted 13.3° with both fingers touching. The cup retained all 28 beads. It never reached an opening command. No tracked run tested the final three-sample clearance rule to completion. [Watch from 01:58 in the third panel](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/X.mp4#t=118).

**π0.5 and the coral cup.** One original-timing control registered a settled placement. It had already tipped past 45° and lost 17 beads. That is why the complete benchmark has one placement and zero clean deliveries.

### Why the jade cup stayed in the hand

The direct Astra plan went into effect at 5.75 s. The controller verified the lift at 10.80 s, held until 12.80 s, then allowed lateral travel. The cup remained supported and level through the end of the run. Its final tilt was about 2.8°. All 28 beads stayed in the cup.

| Time | Observation |
| --- | --- |
| 14.90 s | The last open command began while the hand was still moving toward the destination. |
| 17.50 s | The hand was over the detected blue surface but outside the narrower release region. The controller kept gripping. |
| 17.90 s | The waypoint sequence ended. During idle ticks the software reused the last executed grip, which was closed. Astra did not send a new close command. |
| 18.15 s | The hand first met the location gate. The open request had already expired. |
| 20.00 s | The cup was still held above the blue table. The evaluator correctly scored no delivery. |

On this recorded stream, retaining the pending request for 300 ms gave just one eligible tick. **350 ms** gave the two consecutive eligible ticks needed to start lowering at 18.20 s. The analysis stops at the first action that would differ. The cup's subsequent motion is unknown. [Check the timing calculation](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/window.csv).

## Did Astra intervene in time?

The supervisor read tracker and force data. The direct planner also used front-camera color and depth to locate the table. Live commands reached 18 of 18 supervised trials. In 10 of 18 that closed, a command arrived by the first close tick.

| VLA | Applied trials | Before or at first close | Median first input | Grip overrides in ticks |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 6/6 | 1/6 | 4.70 s | 274 |
| Versal-9B | 6/6 | 5/6 | 4.08 s | 1118 |
| Versal-16B | 6/6 | 4/6 | 4.21 s | 986 |

**The same jade cup with π0.5.** With and without Astra, the controller verified the lift at 3.15 seconds and kept the cup level for the remaining 16.85 seconds. The supervised version received its first input at 3.90 seconds. Later commands kept the grip latched and asked for travel. The cup reached only 4 mm past the middle of the workspace while supported and level, versus 32 mm without supervision and 117 mm under direct Astra. Neither π0.5 setup issued an open request during transport. This example separates maintaining a grip from choosing a route.

The close denominator includes trials with an executed close. The median is over trials with an applied input. One grip override tick means the supervisor changed the sign of a VLA finger request before the local checks. An accepted message can arrive too late to affect a particular grasp. The two fresh GPT-6.3 Astra agents used separate consoles. The supervisor used live tracker and force metadata. The direct planner additionally filtered the blue pixels and their 3D coordinates from the front view in its first two trials, then reused its table estimate. Neither agent reported directly inspecting wrist images. The experiment therefore tests assistance with a supplied tracker, rather than unaided visual perception. Both saw synthetic live observations without model labels, target poses or scores. The first role supplied direct waypoints. The second adjusted the three policies. The simulator continued at a target 20 Hz during inference.

### How long did a fresh VLA prediction take?

| VLA | Used predictions | Median inference | Median age at use |
| --- | ---: | ---: | ---: |
| π0.5-LIBERO | 2095 | 67.72 ms | 100.00 ms |
| Versal-9B | 202 | 1995.53 ms | 2000.00 ms |
| Versal-16B | 207 | 2033.96 ms | 2050.00 ms |

These medians pool the four configurations per VLA. Age at use counts elapsed simulation ticks from the camera capture to the first action taken from the prediction. Inference includes saving the views, running one request in a separate process and reading the action file on the same worker. The Versal bridge selects its baseline speed configuration and adapts attention for 16B. The models can also return different action sequence lengths. It omits the physical travel and says little about how fast the same model could run on a different inference stack. Astra uses a live camera relay, so its first decision time includes more than model inference.

## How the Phase 3 controller works

- **Where to close.** For a measured height above 110 mm, aim 21 mm below the top. Otherwise aim at 70% of measured height. Phase 2 used 82% and 57%, respectively. The same 4 mm final centering and height tolerance applies. This changes the grasp point on existing fingers. Mass, friction, collision shapes and moving support trajectories are unchanged.
- **How hard to close.** Stock finger actuators take position targets. At a 2 ms physics step, offset the symmetric half-opening by the requested force divided by the existing 1,000 N/m spring gain. Clamp the target position to the actuator limits. Each 50 ms control tick uses the weaker measured contact, pad descent and increasing finger gap to update this request. Nominal preload is 4.5 N on a tall profile and 3.3 N on a short one. The feedback request is bounded from 2.5 to 8 N. Free closure and set-down use separate requests. The measured actuator output and normal contact force can differ from the request. The simulator supplies idealized touch signals.
- **When to let go.** The hand must be inside the detected blue area with an extra margin of at least 30 mm or the estimated radius plus 18 mm, whichever is larger. If the direct route supplies a landing point, the hand must be within 25 mm of it. Two open requests there let the hand lower. It opens near its original grasp height with both fingers touching. It can withdraw only after three consecutive clear readings with a measured gap at least 4 mm wider than at verification, capped at 76 mm.

## What can we isolate?

**Force during a stationary hold.** From 26 matched pickups, a gentle fixed squeeze kept 24 level for two seconds. Adaptive force kept 19 level and the original close command kept 5 level. We excluded 12 of 38 pickups that missed the starting checks. All exclusions were cups. Both reduced-force branches passed all 18 eligible bottle starts. On the eight eligible cups, fixed force passed six and adaptive force passed one. This small, selected subset is a reason to test a fixed squeeze on more cups. It does not isolate the contribution of the higher grasp position. Each branch began with a replay up to the first verified lift. We required both target contacts, the base above 25 mm, tilt below 15°, hand, object and finger gap errors within 2 mm and orientation tilt error within 3°. The same hand position correction then ran for up to 40 ticks under each law. The fixed branch kept the nominal preload. The stock branch kept sending the ordinary close command. The archived scoring and these CPU reconstructions are separate. Contact dynamics can diverge even for nearby initial states. This test excludes unverified attempts and says nothing about a new grasp or complete delivery. [Individual branches](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/squeeze.csv)

**Release in the Phase 2 blue bottle replay.** The old hand opened 105 mm from its requested point. The new location gate would block that opening. To isolate the second guard we deliberately allowed the old opening. The local trajectory stayed within 0.72 mm of the recorded item position beforehand. The old rule withdrew with one finger still touching and the bottle tipped. The new rule withheld withdrawal through all 60 observed ticks. The final tilt was about 6.7° with contact remaining. This shows why blocking withdrawal can help, and why the robot also needs a way to resolve persistent contact. [Side-by-side contact readings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/clearance.csv)

## Scoring, time and limitations

- One attempt is scored at **12 seconds**, then allowed to continue to **20 seconds** unless the object falls off or placement settles. A level lift requires two fingers touching the target, its base above 25 mm and tilt below 15°. The one-second version can occur anywhere. The two-second version covers the first 40 full ticks after any verified lift.
- Placement requires an earlier lift, an open gripper clear of the object, contact with the destination, tilt below 10°, enough centering, little motion and ten settled ticks. Clean also requires no drop, tip beyond 45° or bead loss. Three cups carry 84 beads per setup per model. The capped bottles have no spill score. This is a granular proxy for coffee. Leaving a cup untouched can also score zero loss.
- One RTX PRO 6000 job used approximately USD 1.32 in compute. The worker ran for 28 min 42 s at USD 2.75/hour including setup. No separately paid inference API was used. Of 28,756 control ticks, 18 started more than 50 ms late. Worst delay was 135.9 ms. Every trial, including slow ones, stays in the denominator. Replays use control time, with the last frame held for early endings.
- **Why no π1?** Physical Intelligence [describes π1](https://www.pi.website/blog/pi1), but we could not verify a public runnable checkpoint or a compatible inference service for this robot. [OpenPI publishes π0.5-LIBERO](https://github.com/Physical-Intelligence/openpi/blob/main/examples/libero/README.md), which we ran unchanged. π0.5 was already fine-tuned for LIBERO. No model was fine-tuned for this phase. π1 remains untested and has no score.

## What to test next

Next, test keeping an open request pending for up to 400 ms while the hand finishes aligning. Cancel it on a slip, lost grip or a new plan. Compare that change with the current behavior on identical starts. Separately compare fixed and adaptive effort with the same grasp height. Run multiple repetitions on unseen positions before generalizing.

## Files for independent checks

[All phases](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/three.csv) · [Matched trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/triples.csv) · [Grip summary](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/forces.csv) · [Every force sample](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/effort.csv) · [Travel](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/travel.csv) · [Hold episodes](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/stability.csv) · [Controller events](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/events.csv) · [Warnings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/warnings.csv) · [Astra inputs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/decisions.csv) · [Timing](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/supervisor_timing.csv) · [Applied observations](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/observations.zip) · [Raw runs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/runs.zip)

The release and force branch checks are excluded from the scores. The private code repo mirrors the source and tables. The [public Hugging Face folder](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/force) includes the source and recordings. For a local check, use the full benchmark tree from Hugging Face including the grip and hold results. From the folder containing cafe.py with NumPy and SciPy installed, run the following.

```sh
python -m unittest force.test_guard hold.test_guard grip.test_guard tracking.test_control
python -m force.audit --verify
python -m force.window
```

The first command checks controller behavior with artificial sensor readings. The second checks the archives, recomputes the paired outcomes and compares the measurement tables. The third reproduces the timing calculation. With the matching robosuite and MuJoCo setup, run `python -m force.isolate` and `python -m force.clearance` for the separate physics diagnostics. Solver and platform differences can change the replays.
