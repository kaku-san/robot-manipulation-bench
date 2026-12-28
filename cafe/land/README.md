# Phase 4 · Can the hand let go?

No run finished cleanly by 12 seconds. By 20 seconds, the 42 matched starts produced **0 clean scores in Phase 3, 3 with fixed grip and 2 with adaptive grip**. Each grip setting had one verified clean release.

[Watch the ivory cup](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/ivory-cup.mp4) · [Download the interactive comparison](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/land.html) · [Scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/scoreboard.csv) · [Raw trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/land/results)

![Three matched views of the ivory cup](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/story.jpg)

Ivory cup · π0.5-LIBERO with Astra at 13 s. With fixed grip the hand has withdrawn. With adaptive grip the fingers are opening. Both cups finished upright with all 28 beads.

## What counts as clean?

Imagine carrying coffee between two tables. The first test asks where the cup ended up. The second asks how the hand got it there.

- **Clean transfer** uses the unchanged Phase 3 rule. After two-finger contact, lift the base more than 25 mm while still touching it. Finish on the blue table inside the scoring area. The hand must be commanded open and clear of the object. The base must be within 7 mm of table height, tilt under 10° and motion under 1.5 mm per tick for ten consecutive ticks, or half a second. A tilt over 45° at any time, a fall more than 35 mm below table height or even one lost bead disqualifies it.
- **Verified clean transfer** is an extra check on the local controller. The run must also log a deliberate set-down, an opening command during that set-down and three consecutive clearance samples at a sufficient finger gap. A slip can end upright on the table and pass the original rule. This second check makes that visible.
- The **12-second** result is primary. **20 seconds** is the extended score from the same attempt. Final frames are held for replay. A cup contains 28 loose beads, a simplified stand-in for coffee. Neither score measures liquid slosh.

## Five configurations

Read the counts as **Phase 3 → Phase 4 fixed → Phase 4 adaptive**. The first two setups have no grip controller, so they show **Phase 3 → one fresh control**. Lift and placement use 20 seconds. The three VLA families each have six starts per setting. Direct Astra is counted once per setting.

| Setup | Starts | Lift | Placed | Clean 12 s | Clean 20 s | Verified clean 20 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original timing | 18 | 7 → 4 | 1 → 0 | 0 → 0 | 0 → 0 | — |
| Corrected timing | 18 | 5 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| VLA + local | 18 | 14 → 12 → 13 | 0 → 1 → 1 | 0 → 0 → 0 | 0 → 1 → 1 | 0 → 0 → 0 |
| VLA + local + Astra | 18 | 18 → 18 → 18 | 0 → 2 → 1 | 0 → 0 → 0 | 0 → 2 → 1 | 0 → 1 → 1 |
| Direct Astra + local | 6 | 6 → 6 → 4 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |

No bottle finished cleanly. Of the five clean scores, two were verified releases, both on the ivory cup. The other three followed grip loss.

The 36 controls and 84 grip trials are **120 new live attempts**. Only 34 pairs reached the carry phase under both settings, so eight comparisons include a failure before the pressure setting could matter in at least one run. Each force setting has 42 distinct matched controller and scene combinations. Each can also be compared with Phase 3 using the same 36 shared controls for a total of 78. Do not add the two 78-run columns together.

## A transfer you can inspect

On the wide ivory cup, π0.5-LIBERO with local tracking reached the landing zone without Astra. Both grip settings stayed closed at the point where lowering could have started. In the fixed trial the hand kept holding. In the adaptive trial it lost its grip, and the cup happened to land upright.

| π0.5 + local on the ivory cup | First Astra OPEN | Lowering starts | Finger clearance | Outcome |
| --- | ---: | ---: | ---: | --- |
| Fixed without Astra | — | — | — | No placement |
| Fixed with Astra | 10.00 s | 11.30 s | 12.35 s | Verified clean in 13.18 s |
| Adaptive without Astra | — | — | — | Upright after grip loss |
| Adaptive with Astra | 10.65 s | 11.60 s | 15.30 s | Verified clean in 16.08 s |

Within each grip setting, all seven commands sent to the simulated arm and gripper matched tick for tick up to the start of lowering. The measured object positions also matched within 0.01 mm through that point. The supervisor's open request was already active. The local controller waited for two eligible ticks before it began lowering. Both supervised attempts kept all 28 beads. The first three time columns use control time. The outcome time uses the measured end of the live attempt.

**One more check.** In both verified transfers, the fingers touched the cup again for four ticks during withdrawal. Both cups then settled upright without losing a bead. Requiring zero recontact would leave zero successes. Each run still passed the original ten-tick settling requirement after that last contact. [Inspect each release](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/diagnosis.csv).

On the **jade cup**, the applied fixed-grip arm and gripper commands matched throughout the paired runs with and without supervision. In both, the cup slipped out and landed upright. A live instruction can arrive and still leave the executed movement unchanged. [Compare all 36 supervised pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/supervision.csv).

## All models side by side

| Setup | Starts | Lift | Placed | Clean 12 s | Clean 20 s | Verified clean 20 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO · original | 6 | 4 → 4 | 1 → 0 | 0 → 0 | 0 → 0 | — |
| π0.5-LIBERO · timing | 6 | 5 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| π0.5-LIBERO · local | 6 | 5 → 5 → 5 | 0 → 1 → 1 | 0 → 0 → 0 | 0 → 1 → 1 | 0 → 0 → 0 |
| π0.5-LIBERO · local + Astra | 6 | 6 → 6 → 6 | 0 → 2 → 1 | 0 → 0 → 0 | 0 → 2 → 1 | 0 → 1 → 1 |
| Versal-9B · original | 6 | 1 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| Versal-9B · timing | 6 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| Versal-9B · local | 6 | 5 → 4 → 5 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |
| Versal-9B · local + Astra | 6 | 6 → 6 → 6 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |
| Versal-16B · original | 6 | 2 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| Versal-16B · timing | 6 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| Versal-16B · local | 6 | 4 → 3 → 3 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |
| Versal-16B · local + Astra | 6 | 6 → 6 → 6 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |
| Direct Astra + local | 6 | 6 → 6 → 4 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |

| Object / 21 starts | Clean at 12 s | Clean at 20 s | Verified clean by 20 s | Tipped | Fell below table |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bottle | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 13 → 4 → 14 | 7 → 0 → 4 |
| Cup | 0 → 0 → 0 | 0 → 3 → 2 | 0 → 1 → 1 | 1 → 2 → 0 | 1 → 2 → 0 |

## What changed underneath the model?

1. **Find the destination.** The source table moves throughout the attempt. The blue destination remains stationary, as in Phase 3. Ten times per second the controller uses a calibrated camera, depth and blue pixels near table height to estimate the edges. It smooths the estimate and rejects severely occluded views. A stale estimate blocks landing. We have yet to test a moving destination.
2. **Steer after a request.** The VLA or Astra first asks for travel or placement. The controller then corrects the hand's horizontal error at 20 Hz, even between policy updates. Direct Astra can supply a placement waypoint. For a VLA without a waypoint, the controller chooses a point toward the near edge in the hand's lane. The target is constrained to an interior area. A brake can interrupt travel.
3. **Compare force during carry.** The same approach, grasp height, lift verification, stationary hold, slip brake and two retries apply in both branches. Fixed effort requests 4.5 N for a measured height above 110 mm and 3.3 N otherwise. Adaptive effort adjusts a 2.5–8 N request based on finger spacing, pad pressure and contact drift. These are servo requests. Actual pad pressure can vary in both. The branch begins only after verification. Lowering uses 3 N in both.
4. **Give permission to open.** An eligible open request can stay active for eight additional 50 ms ticks. A fresh close, replaced plan, loss of contact, stale target or slip brake cancels pending permission. The hand must remain within 18 mm of the safe target for two eligible ticks. A sustained supervisor OPEN stays active until changed. A new command can grant fresh permission.
5. **Clear the fingers.** During the first eight opening ticks the servo commands outward effort to overcome residual squeeze. If just one finger still touches at a wide opening, the hand shifts slightly for clearance. Withdrawal waits for three contact-free checks. The 400 ms grace period does not extend the test deadline.

| Same 42 starts | Phase 3 | Fixed | Adaptive |
| --- | ---: | ---: | ---: |
| Lifted | 38 | 36 | 35 |
| Verified lift | 38 | 36 | 35 |
| Object level for two seconds | 28 | 32 | 28 |
| Passed hand hold | 30 | 34 | 28 |
| Entered new landing zone | — | 4 | 2 |
| Began set-down | 1 | 3 | 1 |
| Requested mechanical release | 0 | 2 | 1 |
| Verified finger clearance | 0 | 1 | 1 |
| Placed, including earlier spills or tips | 0 | 3 | 2 |
| Clean by 20 s | 0 | 3 | 2 |
| Clean with verified release | 0 | 1 | 1 |
| Beads lost across 21 cups, out of 588 | 2 | 2 | 0 |

π0.5-LIBERO with Astra made both deliberate releases on the ivory cup. The other three clean scores followed grip loss. No bottle reached the landing zone. One run used the extra window. It never reached the zone. Both verified deliveries used an open request that was still active.

Fixed and adaptive grip each achieved one verified clean release in 42 live attempts. In a separate local check, both finished the same two of 25 eligible pickups cleanly. The agent can change its plan on every attempt, and inference and communication delays can change. The live pairs measure a whole system. Comparing Phase 3 with Phase 4 changes several control rules together. There is no isolated live test of the extra 400 ms.

## Giving the same pickup to both settings

The two grip settings each finished 2 of 25 eligible tests cleanly with verified clearance. Both successes used the jade cup, once from each π0.5 configuration with tracking. Neither finished by 12 seconds. The eligible set included 18 bottle and seven cup pickups. Six starts had no verified lift and 11 local replays differed too much from the original. The check cannot identify a better grip law from these few successes.

For each of the 42 pairs we selected the first scheduled member before checking success. We replayed its recorded motions to the first verified lift locally. We required both fingers to touch, less than 15° tilt, a base above 25 mm, no prior spill, tip or fall, and agreement with the recorded hand, object and finger gap within 2 mm and tilt within 3°. The two branches start from identical reconstructed states. They both get a constant travel request and sustained permission to open when safe. They keep the original time remaining, stop after grip loss and receive no more model calls. These local tests are excluded from every live score. [All matched starts and exclusions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/postlift.csv).

## Did Astra get there in time?

| Configuration | Reached trial | Applied plans | Median first input | At or after first close |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 12 / 12 | 39 | 6.82 s | 10 |
| Versal-9B | 11 / 12 | 34 | 6.05 s | 5 |
| Versal-16B | 12 / 12 | 40 | 6.78 s | 2 |
| Direct Astra | 12 / 12 | 12 | 5.30 s | 0 |

Both GPT-6.3 Astra agents used camera-derived tracking and robot feedback. Neither inspected raw RGB images. Live plans reached all 12 direct attempts and 35 of 36 supervised attempts. Trials without an applied input stay in the real-time results. The only missed run was N3-C2 fixed (Versal-9B with Astra on the ivory cup). We count first inputs at or after a close when both are recorded. A close command can precede contact. The median excludes missing inputs.

| Policy | Used batches | Median batch | 95th percentile | Median observation age |
| --- | ---: | ---: | ---: | ---: |
| pi05 | 3259 | 68 ms | 71 ms | 100 ms |
| versal9b | 305 | 2019 ms | 2085 ms | 2050 ms |
| versal16b | 314 | 1975 ms | 2068 ms | 2000 ms |

Batch time is measured from writing the observation to reading the policy response, including worker communication. Observation age is the number of control intervals before that prediction was used. π0.5 and Versal use different action sequences. These are timings for this installation. They do not measure the physical speed of the arm.

## What we can conclude

Keep the fingers open as the hand rises. For bottles, test a slower sideways start. Of 42 attempts, 35 passed the stationary hold. All 35 triggered a slip warning during travel and 27 later lost their grip.

The comparison uses the same six moving starts, camera calibration, simulator, scoring code and unchanged checkpoints. π0.5-LIBERO already has LIBERO training. No new training was performed. We checked all starting front and wrist image hashes against Phase 3. The job alternates which grip law runs first. Each model has only one attempt per scene per configuration and setting. Treat the results as a diagnosis of this setup.

The RTX PRO 6000 job ran for 43 min 22 s, about USD 1.99 at USD 2.75 per hour. The live loop used a monotonic clock and never waited for a planner within a trial. Of 45,309 control ticks, 1 began more than one tick late. The maximum start delay was 53.85 ms. [Recorded timing and actions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/trials.csv) · [Astra decisions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/decisions.csv) · [Failure stages](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/diagnosis.csv) · [Paired settings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/pairs.csv).

## Recheck the evidence

The [Phase 4 folder](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/land) includes the controller and experiment code. In the project root, with NumPy, SciPy and Pillow installed, run the following after downloading the Phase 3 and Phase 4 result folders.

```sh
python -m unittest land.test_guard force.test_guard hold.test_guard grip.test_guard tracking.test_control
python -m land.audit --verify
python -m land.outcomes
python -m land.contrast
```

The audit checks trial order, predictions, requests, sensor packets, timings, scores, per-file hashes and the published tables. The local post-lift diagnostic additionally needs the same robosuite, MuJoCo and camera dependencies. Run `python -m land.paired` to repeat it. Contact-rich replays can differ between machines. This is why the diagnostic checks each starting state before counting it.

The archive contains 120 numbered records in [runs.zip](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/runs.zip). Use [trials.csv](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/trials.csv) to map each number to a controller, start and setting. [observations.zip](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/observations.zip) contains the sensor packets tied to applied planner decisions. [Phase 3 report](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/force/README.md).
