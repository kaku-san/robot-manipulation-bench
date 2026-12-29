# Phase 8 · Can the robot learn from its best runs?

Tuned Versal-9B with Astra verified 4 of 6 releases on new starts. Local control alone verified 3. Both landed 4 items cleanly. Only the rose cup passed the stricter check in both setups.

[Download the interactive comparison](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/eight.html) · [All results](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/matrix.csv) · [Pair-by-pair changes](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/pairs.csv) · [Failure details](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/diagnostics.csv)

## Six new scenes

Each cell gives **verified releases out of six**, followed by the broader count of clean landings. The local controller alone recorded **3/6 (4 clean)**.

| Motion model | Base | Base + Astra | Tuned | Tuned + Astra |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 0/6 (2 clean) | 3/6 (4 clean) | 0/6 (3 clean) | 2/6 (4 clean) |
| Versal-9B | 2/6 (2 clean) | 3/6 (3 clean) | 2/6 (2 clean) | 4/6 (4 clean) |
| Versal-16B | 2/6 (2 clean) | 1/6 (3 clean) | 1/6 (2 clean) | 1/6 (3 clean) |

On the new scenes, tuning gained 2 verified releases, lost 3 and left 31 outcomes unchanged across 36 matched pairs. On the 12 repeat scenes, it gained 4 and lost 4 across 72 pairs. Each comparison holds the model family and supervision setting fixed.

Start with the lilac cup, C6. The local hand lifted it at 3.05 seconds but never released it. Tuned Versal-9B lifted at 9.70 seconds and ran out of time on the way over. With Astra, the tuned arm lifted at 6.45 seconds and cleared the cup at 14.55 seconds. The original 9B with Astra also passed. On the bronze bottle, B8, tuned π0.5 with Astra cleared at 12.80 seconds and touched again at 12.85. The broader landing metric would miss that.

The best setup depended on the object. Tuned 9B with Astra verified all three cups and one bottle. Local control alone verified two bottles and one cup. One run per scene leaves real uncertainty. The next useful test is to repeat those six starts with different seeds and compare the same live instructions against a fixed pick-and-release request.

The clearest distinction appears in the 9B results. With Astra, the tuned model added a verified release on the rose cup (C8) relative to the original 9B. Without Astra, tuning improved the number of lifts from two to six on these starts, while the same two transfers passed. Against local-only control, tuned 9B with Astra gained B8, C6 and C7 and lost B6 and B7.

### What each setup does

- **Local only** uses a programmed approach to follow a moving item and ask for a pickup. It estimates the target from camera measurements.
- **Base** uses the released motion model to propose arm and finger commands. π0.5 was already trained for LIBERO. The two Versal models use their released checkpoints.
- **Tuned** uses that same model with a fitted final action layer. Its vision, language and other action layers stay frozen.
- **+ Astra** allows GPT-6.3 Astra to revise the instruction, request a grip mode and scale the requested movement speed. Its command must arrive while the attempt is running. Both solo and supervised VLAs still use the same local software.
- **Shared controller** means the local hand code can change the request, check contact, retry, stabilize a lift, slow down for slip, lower the object and confirm withdrawal. We kept the fixed-force version from Phase 7. This tests how much a learned model or a live planner adds on top of those safeguards. It does not measure unassisted VLA skill.

### Which changes helped on the new starts?

Read each cell from the first setup toward the second. A gain means only the second setup passed. A loss means only the first passed. All other starts had the same result. The first two columns measure tuning without and with the same supervision assignment. The last column measures adding Astra to the tuned checkpoint.

| Model | Base → tuned | Change with Astra | Tuned alone → tuned + Astra |
| --- | --- | --- | --- |
| π0.5-LIBERO | Gained none · Lost none | Gained C7 · Lost B8, C8 | Gained C6, C7 · Lost none |
| Versal-9B | Gained none · Lost none | Gained C8 · Lost none | Gained C6, C8 · Lost none |
| Versal-16B | Gained none · Lost C7 | Gained none · Lost none | Gained none · Lost none |

Across models without Astra, the original checkpoints passed 4/18 and the tuned versions passed 3/18. With Astra, they passed 7/18 and 7/18 respectively. These totals reuse six scenes across three models. Each configuration has just one attempt per scene.

### Where did the task break down?

| Setup | Grasp | Lift | Held | Reached | Clean | Verified | Cups with loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local only | 6 | 6 | 6 | 4 | 4 | 3 | 0/3 |
| π0.5-LIBERO · base | 6 | 6 | 6 | 5 | 2 | 0 | 0/3 |
| π0.5-LIBERO · base + Astra | 6 | 6 | 6 | 5 | 4 | 3 | 0/3 |
| π0.5-LIBERO · tuned | 6 | 6 | 6 | 5 | 3 | 0 | 0/3 |
| π0.5-LIBERO · tuned + Astra | 6 | 6 | 6 | 5 | 4 | 2 | 0/3 |
| Versal-9B · base | 2 | 2 | 2 | 2 | 2 | 2 | 0/3 |
| Versal-9B · base + Astra | 6 | 6 | 6 | 4 | 3 | 3 | 0/3 |
| Versal-9B · tuned | 6 | 6 | 5 | 3 | 2 | 2 | 0/3 |
| Versal-9B · tuned + Astra | 6 | 6 | 6 | 4 | 4 | 4 | 0/3 |
| Versal-16B · base | 5 | 5 | 4 | 2 | 2 | 2 | 0/3 |
| Versal-16B · base + Astra | 6 | 6 | 6 | 3 | 3 | 1 | 0/3 |
| Versal-16B · tuned | 6 | 6 | 5 | 4 | 2 | 1 | 0/3 |
| Versal-16B · tuned + Astra | 6 | 6 | 5 | 2 | 3 | 1 | 0/3 |

Counts are out of six except the last column. A grasp means the two fingers touched the object. A lift needs a rise above 25 mm with finger contact. A steady hold and an arrival describe events the controller recorded. Landing and verified withdrawal come from separate checks, so these columns can diverge. Across the 36 tuned attempts here, 36 lifted the item, 18 finished cleanly and 10 met the stricter criterion.

A clean landing requires an object less than 10° from upright settled on the target table and free of the gripper for ten ticks, with no spill, drop or tip over 45°. A verified release also requires a deliberate release, confirmed hand clearance and no renewed finger contact before recording ends. The simulator recorded zero lost beads across the 162 Phase 8 runs, including failed attempts where the robot never carried the cup. Spill counts alone cannot distinguish these setups. A cup contains 28 movable beads weighing 112 g in total. A clean bead test is limited evidence about real coffee.

## Twelve repeat scenes

Local only recorded **6/12 (10 clean)**. The base and base + Astra results use 72 fixed-grip Phase 7 recordings. The tuned and local-only attempts were run again. Old and new runs share the initial head and wrist camera hashes. Live responses and GPU timing can still differ across runs.

| Motion model | Base | Base + Astra | Tuned | Tuned + Astra |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 0/12 (3 clean) | 2/12 (5 clean) | 0/12 (2 clean) | 4/12 (7 clean) |
| Versal-9B | 5/12 (6 clean) | 7/12 (8 clean) | 5/12 (5 clean) | 7/12 (7 clean) |
| Versal-16B | 3/12 (3 clean) | 6/12 (6 clean) | 2/12 (2 clean) | 5/12 (6 clean) |

### Verified releases by object and split

| Setup | Repeat | New | All 18 | New bottles | New cups |
| --- | ---: | ---: | ---: | ---: | ---: |
| Local only | 6/12 | 3/6 | 9/18 | 2/3 | 1/3 |
| π0.5-LIBERO · base | 0/12 | 0/6 | 0/18 | 0/3 | 0/3 |
| π0.5-LIBERO · base + Astra | 2/12 | 3/6 | 5/18 | 1/3 | 2/3 |
| π0.5-LIBERO · tuned | 0/12 | 0/6 | 0/18 | 0/3 | 0/3 |
| π0.5-LIBERO · tuned + Astra | 4/12 | 2/6 | 6/18 | 0/3 | 2/3 |
| Versal-9B · base | 5/12 | 2/6 | 7/18 | 1/3 | 1/3 |
| Versal-9B · base + Astra | 7/12 | 3/6 | 10/18 | 1/3 | 2/3 |
| Versal-9B · tuned | 5/12 | 2/6 | 7/18 | 1/3 | 1/3 |
| Versal-9B · tuned + Astra | 7/12 | 4/6 | 11/18 | 1/3 | 3/3 |
| Versal-16B · base | 3/12 | 2/6 | 5/18 | 0/3 | 2/3 |
| Versal-16B · base + Astra | 6/12 | 1/6 | 7/18 | 0/3 | 1/3 |
| Versal-16B · tuned | 2/12 | 1/6 | 3/18 | 0/3 | 1/3 |
| Versal-16B · tuned + Astra | 5/12 | 1/6 | 6/18 | 0/3 | 1/3 |

The six new cases B6–B8 and C6–C8 change starting position, geometry, color and mass. Bottle masses are 260, 420 and 320 g. Loaded cups weigh 227, 237 and 249 g. The moving support follows the original 55 mm sinusoidal drive with periods of 7.6, 8.4 or 9.2 seconds and a gradual start. This explores new combinations within one simulator.

## What the models learned

We replayed all 68 strict Phase 7 successes using recorded commands and grip effort. That reconstructed the two camera streams and the robot state. We accepted 20 whose replay finished cleanly without later finger contact and whose largest per-axis error in hand and object position stayed under 10 mm. We excluded 48 cup replays. Small changes in simulated contact can change how loose contents move. The selected sample therefore favors reproducible trajectories.

- **Training** used 17 episodes, seven bottles and ten cups. They covered six distinct scenes (B1 × 4, B3 × 2, B4 × 1, C0 × 3, C1 × 2, C3 × 5). Six came from the local controller, six from VLAs with local support, two from supervised VLAs and three from VLAs with a preset instruction. All targets were the commands the simulator actually executed after local intervention.
- **Validation** used three episodes from two separate scenes, B5 and C2. We chose the update strength here. Validation error is a training diagnostic. Only the six new starts test generalization to fresh scenes.
- **Fitting** used 12 windows per recording, 204 training windows and 36 validation windows. For each, the model received noisy versions of the next commands at three noise levels. We fitted the last layer to better predict the correction used to generate motion. We used regularized least squares, balanced the two object types and capped the size of the change. π0.5 predicts 10 control steps. Versal predicts 50 targets, excluding padded steps. The models kept their own command conventions.

| Model | Weights fitted | Error before → after | Median prediction | Hand path difference |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 7,168 | 0.3828 → 0.2570 | 68 ms | 23.4 mm |
| Versal-9B | 19,456 | 0.0547 → 0.0349 | 321 ms | 20.2 mm |
| Versal-16B | 68,096 | 0.0570 → 0.0381 | 1945 ms | 4.4 mm |

Prediction time is the median of per-trial median prediction times on the 18 tuned runs per model without Astra. Compare the error before and after within each row. It is a squared error in the training target for the movement generator. It cannot tell you how often the fingers released cleanly.

The hand column is the median across six solo pairs of the root mean square distance between original and tuned hand positions during the first five seconds. We matched the model family, initial camera views, prompt and initial seed. The first prediction changed in 18/18 pairs. The final paths also include timing and feedback effects. The local controller modified a movement component on 80% to 95% of ticks in the tuned runs, including tiny corrections. That proportion measures intervention frequency. It cannot tell us how much credit the model deserves for the transfer.

At startup we checked original, tuned and restored predictions using the same demonstration frame. π0.5 and Versal-9B reproduced the original prediction exactly after restoration. Versal-16B showed a maximum repeat difference of 0.034, smaller than its 0.145 difference after tuning. The worker checked the selected weight tensor on each Versal switch. The raw prediction checks and update hashes are in the fit records.

[Demonstration audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/demonstrations.csv) · [Model fits](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/fits.json) · [Hand movement comparison](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/motion.csv) · [Prediction timings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/timing.csv)

## What Astra actually did

Astra reached 71 of the 72 assigned runs. Its first response took a median of 3.25 seconds. It arrived before the first close in 51 of 71 runs with both events. On the new scenes, adding Astra to tuned models gained 4 verified releases and lost 0 in 18 paired attempts. These are three models facing the same six objects. All 132 accepted messages used the same conditional pickup and release instruction. Timing and pace varied. 61 runs received a decision based on an observation with an estimated load. The selected pace changed during 53 runs.

We used a single separate GPT-6.3 Astra test agent across the supervised trials. It saw measured positions, velocity, hand state, finger gap, force and the estimated load when available. A terminal summarized the camera tracking. It hid model identities, true weights and trial scores. The agent chose from a short menu of predefined task messages, grip requests and a pace between 5% and 100%. It did not generate Cartesian waypoints. The local controller chose the instant to close and the release conditions.

We logged 132 applied decisions (132 PICK_PLACE). PICK_PLACE authorizes closing while approaching and opening during delivery, subject to the local checks. The second decision opportunity came after a load reading. Seeing an estimate does not prove that Astra inferred weight accurately or that weight caused its choice. No decision took effect on P8-P042 (C4). Those attempts remain in the assigned group.

Phase 7 used a different live decision schedule. The new six starts provide the cleaner comparison for the effect of tuning. There was no new fixed-message comparison here, so any gain from Astra could partly come from its permission to pick and release. [Phase 7 tested a preset directly](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/seven/README.md).

[Accepted commands](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/decisions.csv) · [Per-call timings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/inference.csv) · [Controller events](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/events.csv)

## Watch all 13 configurations

The local-only run appears once. In each model row, read left to right from base through base + Astra, tuned, and tuned + Astra. P7 and P8 identify the recording phase. A tile freezes on the last recorded image. The replay samples four images a second from a 20 Hz control loop. The simulation ran continuously during each attempt, including while decisions were pending.

| Scene number | Bottle | Coffee cup | Set |
| --- | --- | --- | --- |
| 6 | [Bottle B6](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B6.mp4) | [Coffee C6](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C6.mp4) | New |
| 7 | [Bottle B7](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B7.mp4) | [Coffee C7](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C7.mp4) | New |
| 8 | [Bottle B8](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B8.mp4) | [Coffee C8](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C8.mp4) | New |
| 0 | [Bottle B0](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B0.mp4) | [Coffee C0](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C0.mp4) | Repeat |
| 1 | [Bottle B1](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B1.mp4) | [Coffee C1](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C1.mp4) | Repeat |
| 2 | [Bottle B2](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B2.mp4) | [Coffee C2](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C2.mp4) | Repeat |
| 3 | [Bottle B3](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B3.mp4) | [Coffee C3](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C3.mp4) | Repeat |
| 4 | [Bottle B4](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B4.mp4) | [Coffee C4](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C4.mp4) | Repeat |
| 5 | [Bottle B5](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/B5.mp4) | [Coffee C5](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/C5.mp4) | Repeat |

## Audit and cost

There were 162 new runs and 72 archived comparisons. All 78 entries for the six new scenes ran in Phase 8. The controller-only baseline ran once per scene, shared across all models. Each model worker ran six local trials, 36 tuned trials and 12 fresh base trials. Each trial stopped upon placement, drop or the 20-second deadline.

Across 56,147 controller ticks, 186 started over 50 ms late. All were in two repeat local-only trials, B0 and C3. The controller-only runs overlapped model loading and training. The local control repeated its earlier grasp, lift, landing and release outcomes on 12/12 scenes.

Estimated Hugging Face GPU use was $2.65 for three RTX PRO 6000 workers at $2.75 per hour, including setup, training and evaluation. The combined time cap was 87 GPU minutes. Local processing and the existing Astra subscription are excluded.

[Run plan](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/plan.json) · [Audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/audit.json) · [Local repeat check](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/local.csv) · [GPU time](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/cost.json) · [Trial rows](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/trials.csv)

### Verify without a paid job

Download the simulation source and results from the [benchmark project](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main). The full audit needs the three Phase 8 archives, the Phase 7 plan and trial table, the Phase 5 carry tables and the original source files. Rebuilding the videos and motion diagnostics also uses the three Phase 7 archives. From the directory containing cafe.py, use the simulation Python environment.

~~~sh
python -m unittest seven.test_seven eight.test_eight
python -m eight.audit --verify
python -m eight.contrast
python -m eight.metrics
python -m eight.film
~~~

The first two commands check the study. The last three regenerate derived files. The records keep the Phase 7 engine tag because the runner stayed unchanged. Use the source column and phase-prefixed run ID in the matrix to locate the correct archive. The last π0.5 recording came from the private backup after the camera relay disconnected. It was the original run. We did not repeat or replace any scores. The raw recordings contain simulator images, trajectories, observations used for accepted decisions and predictions. The private training bucket retains the fitted weight changes separately.

[π0.5 worker archive](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/P.zip) · [Versal-9B worker archive](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/N.zip) · [Versal-16B worker archive](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/X.zip) · [Recording checksums](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/hashes.json)
