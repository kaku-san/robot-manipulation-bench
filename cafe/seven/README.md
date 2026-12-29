# Phase 7 · Moving bottles and cups

## Phase 7 · Live Astra and a fixed instruction

**Across the same 300 conditions, Phase 6 finished 63 clean transfers and Phase 7 finished 72. The stricter count changed from 44 to 48 out of 192 eligible trials. At the 12-second deadline clean scores fell from 11 to 6.** On the 120 attempts shared with Phase 5, the clean counts were **29 → 18 → 25**.

[Download the interactive replays](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/seven.html) · [Full comparison](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/seven/README.md) · [372 trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/trials.csv) · [72 instruction pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/instructions.csv) · [300 Phase 6 matches](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/phase6_pairs.csv) · [120 Phase 5 matches](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/pairs.csv)

| Controller | 5 original | 6 original | 7 original | 6 held out | 7 retest | 7 strict, both sets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VLA original | 0/18 | 0/18 | 0/18 | 1/18 | 1/18 | — |
| VLA timing fix | 0/18 | 0/18 | 0/18 | 0/18 | 0/18 | — |
| VLA + local | 11/36 | 4/36 | 9/36 | 4/36 | 11/36 | 13/72 |
| VLA + local + Astra | 13/36 | 12/36 | 15/36 | 18/36 | 15/36 | 21/72 |
| Astra + local | 5/12 | 2/12 | 1/12 | 3/12 | 3/12 | 4/24 |
| Local only | — | 7/12 | 7/12 | 12/12 | 10/12 | 10/24 |
| VLA + Astra minimal | — | 0/18 | 0/18 | 0/18 | 0/18 | — |
| VLA + local + script | — | — | 17/36 | — | 17/36 | 20/72 |

The five scene columns count clean transfers by 20 seconds. Strict requires a verified release without a later touch. Only local controllers record those checks. The retest uses the same six scenes first held out in Phase 6. Each exact setup contributes one complete recording. A dash means unavailable.

**Does Astra add anything here?** With the same local controller, live Astra finished 30/72 clean transfers. A preset instruction finished 34/72. The live setup passed 0 pairs that the script missed. The reverse happened 4 times. Both instructions took effect at the same tick in 72 pairs. In 12 pairs, even the wording, finger directive and speed matched exactly. The first Astra command took effect before the first closure command reached the fingers in 43 of 72 trials with both events. The frame used for the decision contained a load estimate in 0 cases. All 72 live plans selected the preset pickup-and-place option. The live agent varied speed. Its console supplied the wording for that option. Motion predictions could also arrive at different times. Each live plan here was issued once. The local controller handled the load estimate. The fixed instruction inherits the time of the live response. This tests the instruction under matched delay. A separate experiment would be needed to measure a script that always starts immediately.

**What improved?** With local control and no Astra, the VLAs rose from 8/72 to 20/72 clean transfers and from 3/72 to 13/72 strict passes. With Astra, clean transfers moved from 30/72 to 30/72, and strict passes from 23/72 to 21/72. The largest gain came from the controller without live supervision. These are system comparisons. The models’ weights stayed frozen.

**Connection interruption.** Two interruptions left 189 complete recordings. We retained all of them and filled the 183 missing slots. [Compare the first logs and replacements](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/recovery.csv). Estimated GPU cost across all nine jobs was $9.66.


## Read this first

Count a transfer as controlled only if the hand deliberately opens and stays clear. In the 72 paired tests per side, Astra recorded 21/72 strict passes and the preset recorded 20/72. Repeat the same command on the same start before attributing small differences to planning. On the six retested scenes, strict transfers declined from 28 to 26 of 96.

A clean landing means the object reached the blue table and stayed upright, settled and free of the gripper for ten ticks, with no recorded drop, excessive tip or lost coffee beads. A slip that ends upright can pass. Strict also requires the set-down, release, three clear readings and no later contact through the recording. It is unavailable on configurations without that controller. The simulated coffee uses 28 beads per cup. These are custom MuJoCo results.

### The three motion models, with clean and strict counts

| VLA | Original timing | Corrected timing | Minimal Astra | Local | Local + Astra | Local + script |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 1/12 | 0/12 | 0/12 | 6/24 · 0/24 | 8/24 · 3/24 | 10/24 · 3/24 |
| Versal-9B | 0/12 | 0/12 | 0/12 | 7/24 · 6/24 | 12/24 · 9/24 | 12/24 · 9/24 |
| Versal-16B | 0/12 | 0/12 | 0/12 | 7/24 · 7/24 | 10/24 · 9/24 | 12/24 · 8/24 |

Read each two-number cell as clean · strict. Direct Astra and local-only are separate controls without a VLA. The three frozen checkpoints are π0.5-LIBERO, Versal-9B and Versal-16B. No weights were trained. All seven previous configurations retained their order. The 72 additional scripted attempts ran last on the same workers.

### Compare matched attempts only

| Set | Metric | Earlier | Phase 7 | Newly passed | Newly failed |
| --- | --- | ---: | ---: | ---: | ---: |
| Phase 5 | Lifted | 79/120 | 82/120 | 13 | 10 |
| Phase 5 | Clean by 12 s | 2/120 | 1/120 | 0 | 1 |
| Phase 5 | Clean by 20 s | 29/120 | 25/120 | 12 | 16 |
| Phase 5 | Strict release | 14/84 | 18/84 | 12 | 8 |
| Phase 6 | Lifted | 180/300 | 196/300 | 37 | 21 |
| Phase 6 | Clean by 12 s | 11/300 | 6/300 | 3 | 8 |
| Phase 6 | Clean by 20 s | 63/300 | 72/300 | 25 | 16 |
| Phase 6 | Strict release | 44/192 | 48/192 | 22 | 18 |

### How did speed and reliability change across the two scene sets?

| Seven repeated setups | Attempts | Clean by 12 s, P6 to P7 | Clean by 20 s, P6 to P7 | Strict, P6 to P7 |
| --- | ---: | ---: | ---: | ---: |
| Original six | 150 | 6 → 4 of 150 | 25 → 32 of 150 | 16 → 22 of 96 |
| Held-out six, retested | 150 | 5 → 2 of 150 | 38 → 40 of 150 | 28 → 26 of 96 |
| Both sets | 300 | 11 → 6 of 300 | 63 → 72 of 300 | 44 → 48 of 192 |

The longer deadline matters. Fewer attempts finished cleanly by 12 seconds. Strict passes improved on the original starts and fell on the retest. For moving objects, keep the brief close memory as a candidate and test the grip during the hold and the start of travel. Avoid treating Phase 7 as a universal upgrade.

All scene pairs were checked using the initial head and wrist image hashes, model, grip and controller. Phase 5 covers five setups on the original six scenes. Phase 6 adds local-only and minimally assisted control plus a second set of six scenes. The second set was excluded from Phase 7 development, but we had already seen Phase 6 scores on it. A new random split would test generalization more strongly.

### Did the scripted command reach the hand?

The live supervisor could select grip behavior, wording and speed. The scripted comparison sends a preset conditional PICK_PLACE request at normal speed. It activates on the same 50 ms step as the corresponding live decision. It receives no Astra content. A four-second fallback applies if no live command was received. We flag trials where either side never received its command.

> Pick up the moving object, lift and hold upright for two seconds, then carry it upright to the stationary blue table and release gently.

| Subset | Pairs | Live clean | Script clean | Live only | Script only |
| --- | ---: | ---: | ---: | ---: | ---: |
| assigned | 72 | 30 | 34 | 0 | 4 |
| both applied | 72 | 30 | 34 | 0 | 4 |
| identical instruction and pace | 12 | 0 | 1 | 0 | 1 |
| different instruction or pace | 60 | 30 | 33 | 0 | 3 |
| unmatched | 0 | 0 | 0 | 0 | 0 |

The rows overlap. With matching commands and activation tick, remaining variation can include inference scheduling and frame timing. We cannot infer a benefit from reasoning on those pairs. “Local only” is a camera-driven feedback rule that supplies its own commands. It differs from the fixed instruction, which still runs a VLA. The direct agent supplies timed waypoints. In the minimal configuration a VLA and Astra act without the local grip controller.

## Local development

We ran 150 local checks on the six original scenes. One short request lifted 0/12 objects before memory and 8/12 in the selected controller. With continuous commands it finished 6/12 cleanly, compared with 7/12 at baseline. The stricter count was 5/12 for each.

- **7A** Estimate weight from the median of five wrist-force readings during the stationary hold. Set a bounded minimum squeeze for adaptive grip. Fixed grip keeps the original carry effort.
- **7B** Use 65% of the estimated neck length, limited to 24–26 mm below the top on tall objects. Short objects use 60% of measured height. We screened neck, shoulder, lower and body grasps.
- **7C** Retain a close request made within 36 mm for up to 16 ticks. Clear it on stale tracking, a gap over 55 mm, loss of control or explicit planner opening. The 4 mm final alignment checks remain.
- **7D** Look 100 ms ahead from the last four readings. Require two warning signs among contact motion, changing finger gap and falling pressure. A warning briefly slows lateral travel and can raise adaptive effort. The reactive brake remains active.

[114 development trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/local.csv) · [12 shoulder checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/confirmation.csv) · [24 final checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/bounded.csv). These local checks use a feedback rule with no VLA or live agent. The sensitivity check included a one-tick close pulse. The combined variant changed both grip depth and the warning threshold. It cannot isolate the effect of either change. The band column in the first two files is the final tracker estimate, which can reset to zero. The final check uses the first aligned closure height.

### Did the controller use the close request?

In 14 of the 24 Versal-16B runs with local control and no Astra, the first aligned close happened while the immediate request was open. The controller had kept a recent close request alive. Those trials produced 13 lifts and 3 strict transfers. This describes the command log. A replay with memory disabled would be needed to isolate its effect.

[Every tracked close request](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/closing.csv)

## Where did the hand lose contact?

Of 109 recorded bottle grip losses, 107 followed a weight reading on that grasp and 59 came before the two-second hold passed. The new forecast fired on 0 of the grasps that failed. Retries count separately. Across both objects, fixed grip made 44/132 strict releases and adaptive grip made 24/132. This comparison includes the extra scripted trials.

In the half-second preceding 98 of the 109 bottle losses, the old brake was already active during at least one measurable four-sample window. The new forecast is suppressed while braking. Review the [loss timeline](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/losses.csv) and [last ten ticks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/alerts.csv). Warning counts in the last-ten-ticks file use rounded logs to approximate signal trends. The actual trigger columns come from the recorded events.

With local control, bottles finished **22/132** clean and **8/132** strict. Cups finished **83/132** clean and **60/132** strict. This includes the extra scripted trials.

## Timing and reproducibility

The controller applied agent decisions in 132 of 132 assigned attempts. The simulator ran at 20 Hz without waiting for them. 28 of 135,694 steps started more than 50 ms late. Estimated GPU cost was $9.66. Two connection interruptions left 189 complete recordings. We retained them all. Three final workers ran the other 183 slots with a private backup. Of all 372 slots, 86 had a score logged before their first complete recording. Those first scores included 24 clean transfers. The corresponding recorded trials had 28, with 5 changes to pass and 1 to fail. We used one complete recording per slot. The recovery workers received the first applied tick of earlier assisted decisions, with no instruction, speed or outcome. Costs include all nine jobs. As a sensitivity check, counting the first logged result wherever available gives 70/300 clean transfers in the repeated setups, 29/72 for live supervision and 32/72 for the script. We cannot verify deliberate releases from those summary logs.

[Interrupted job records](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/recovery.csv) · [GPU runtime and cost](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/cost.json)

| Motion model | Backend | Batches used | Median ms | p95 ms | Median age when used, ms |
| --- | --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | JAX | 9498 | 67.28 | 70.59 | 100.0 |
| Versal-9B | decoder_graph | 5381 | 328.09 | 333.61 | 350.0 |
| Versal-16B | baseline | 927 | 1966.73 | 2019.76 | 2000.0 |

The GPU timing is per model batch. The client and inference worker exchange data during prediction. Age at use includes waiting for the next 50 ms tick. The planner used live camera-derived tracking and hand feedback through a separate authenticated connection. It could not see the scores, true object weight or VLA identity. Two fresh GPT-6.3 Astra agents handled the direct and supervisory controls. Each trial had a 12-second primary deadline and up to 20 seconds total. The controller did not wait for the agents.

The [frozen manifest](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/plan.json) lists the implementation hashes and order. The direct and supervisor consoles are under agents/. The [decisions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/seven/results/decisions.csv) record the observations and applied ticks. Each worker archive includes the motion traces, camera frames, control requests, model predictions and observations for applied agent packets.

To verify locally from the benchmark root, download the source and seven/results including P.zip, N.zip and X.zip, carry/results/trials.csv, carry/results/diagnosis.csv and adapt/results/trials.csv. Use the simulator Python environment with NumPy and Pillow. The following audit and analysis commands are offline.

```sh
python -m seven.audit --verify
python -m seven.metrics
python -m seven.intent
python -m seven.losses
python -m seven.alerts
python -m seven.report
```

To rebuild the recordings, run `python -m seven.film` with FFmpeg and H.264 support. For the local screens run `python -m seven.local`, `python -m seven.confirmation` and `python -m seven.bounded`. None of these commands start paid workers. Only the backup worker needs SEVEN_BACKUP_BUCKET set to the owner and name of a private Hugging Face bucket.
