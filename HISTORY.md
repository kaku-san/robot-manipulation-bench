# Robot manipulation benchmark

Run and compare robot controllers on virtual tabletop tasks. This repository contains the original bowl experiments and the moving café benchmark for GPT‑6.3 Astra, π0.5‑LIBERO, Versal and two specialized routines.

[Moving tabletop experiment](cafe/moving/README.md) · [Public data and videos](https://huggingface.co/kakusanjain/robot-manipulation-bench) · [Learning guide](https://github.com/kaku-san/robot-manipulation-bench-guide)

## Phase 8 · Fine-tuning on successful transfers

Tuned Versal-9B with Astra verified 4 of 6 releases on new starts. Local control alone verified 3. Both landed 4 items cleanly. Only the rose cup passed the stricter check in both setups. All configurations used the same Phase 7 tracking and release rules with fixed grip force.

**Six new scenes.** Each cell gives verified releases out of six. Parentheses show the broader clean landing count. Local control alone scored **3/6 (4 clean)**.

| Motion model | Base | Base + Astra | Tuned | Tuned + Astra |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 0/6 (2 clean) | 3/6 (4 clean) | 0/6 (3 clean) | 2/6 (4 clean) |
| Versal-9B | 2/6 (2 clean) | 3/6 (3 clean) | 2/6 (2 clean) | 4/6 (4 clean) |
| Versal-16B | 2/6 (2 clean) | 1/6 (3 clean) | 1/6 (2 clean) | 1/6 (3 clean) |

On the new scenes, tuning gained 2 verified releases, lost 3 and left 31 outcomes unchanged across 36 matched pairs. On the 12 repeat scenes, it gained 4 and lost 4 across 72 pairs. Each comparison holds the model family and supervision setting fixed.

The best setup depended on the object. Tuned 9B with Astra verified all three cups and one bottle. Local control alone verified two bottles and one cup. One run per scene leaves real uncertainty. The next useful test is to repeat those six starts with different seeds and compare the same live instructions against a fixed pick-and-release request.

[Method, all 18 starts and replays](cafe/eight/README.md) · [Trial matrix](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/matrix.csv) · [Astra decisions](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/eight/results/decisions.csv)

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

## Phase 6 · Can the hand adapt to hidden weight?

**Phase 5 remains the stronger baseline.** On 120 matched attempts, **2 → 2** finished cleanly by 12 seconds and **29 → 18** by 20. Verified releases with no later finger contact changed from **14 to 13 of 84** eligible attempts.

[Download the replay viewer](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/adapt.html) · [Three hidden weights on video](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/weights.mp4) · [300 trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/trials.csv) · [120 pairs](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/pairs.csv) · [258 local checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/local.csv)

| Controller | P5 original | P6 original | P6 unseen | P6 strict · both |
| --- | ---: | ---: | ---: | ---: |
| VLA · original timing | 0/18 | 0/18 | 1/18 | — |
| VLA · corrected timing | 0/18 | 0/18 | 0/18 | — |
| VLA + local | 11/36 | 4/36 | 4/36 | 3/72 |
| VLA + local + Astra | 13/36 | 12/36 | 18/36 | 23/72 |
| Direct Astra + local | 5/12 | 2/12 | 3/12 | 5/24 |
| Local controller alone | — | 7/12 | 12/12 | 13/24 |
| VLA + Astra · minimal | — | 0/18 | 0/18 | — |

The first three columns count clean landings by 20 seconds. The strict column adds a deliberate release and no later touch through the last recorded step. A dash means unavailable. VLA rows pool three models. Direct Astra and local-only have one run per grip and scene. Only the first five rows repeat Phase 5.

**Where did the decisions happen?** Across all 12 scenes, adding Astra to VLA + local coincided with 30/72 clean transfers versus 8/72 without it. All 68 replies used the same conditional pickup and release instruction with varying pace. None used an observation containing a wrist weight estimate. Local code handles weight and can slow the arm. Treat this as a test of the whole system, including its delays. The cups use 28 beads each as a spill proxy.

[Full Phase 6 report](cafe/adapt/README.md)

## Phase 5 · Verified transfers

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

[Read the full experiment](cafe/carry/README.md)

## Phase 4 · Clean transfers

No run finished cleanly by 12 seconds. By 20 seconds, the 42 matched starts produced **0 clean scores in Phase 3, 3 with fixed grip and 2 with adaptive grip**. Each grip setting had one verified clean release.

Read the counts as **Phase 3 → Phase 4 fixed → Phase 4 adaptive**. The first two setups have no grip controller, so they show **Phase 3 → one fresh control**. Lift and placement use 20 seconds. The three VLA families each have six starts per setting. Direct Astra is counted once per setting.

| Setup | Starts | Lift | Placed | Clean 12 s | Clean 20 s | Verified clean 20 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original timing | 18 | 7 → 4 | 1 → 0 | 0 → 0 | 0 → 0 | — |
| Corrected timing | 18 | 5 → 4 | 0 → 0 | 0 → 0 | 0 → 0 | — |
| VLA + local | 18 | 14 → 12 → 13 | 0 → 1 → 1 | 0 → 0 → 0 | 0 → 1 → 1 | 0 → 0 → 0 |
| VLA + local + Astra | 18 | 18 → 18 → 18 | 0 → 2 → 1 | 0 → 0 → 0 | 0 → 2 → 1 | 0 → 1 → 1 |
| Direct Astra + local | 6 | 6 → 6 → 4 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 | 0 → 0 → 0 |

On the ivory cup, π0.5 with local control and Astra completed verified clean transfers in **13.18 s fixed** and **16.08 s adaptive**. Without supervision neither setting produced a verified release. An upright landing after a slip can earn the original clean score. The extra check requires a deliberate release and verified finger clearance. Both successful runs had brief recontact during withdrawal before settling.

[Watch the ivory cup](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/ivory-cup.mp4) · [Download the interactive comparison](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/land.html) · [Scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/land/results/scoreboard.csv) · [Raw trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/land/results) · [Full Phase 4 lesson](cafe/land/README.md)

## Phase 3 · Can a lighter grip help?

**0/78 clean transfers at 12 seconds and 0/78 at 20 seconds.** The 42 runs with local grip control held the object level for two seconds after the lift check in **1 → 1 → 28** trials. Clean transfers in those runs went **1 → 0 → 0**. The other 36 repeated the unchanged control setups.

Read each cell as **Phase 1 → Phase 2 → Phase 3**. Each VLA row pools π0.5-LIBERO, Versal-9B and Versal-16B over the same six moving scenes. Direct Astra uses the local controller without a VLA and runs only once per scene. The 12 s and 20 s deadlines score the same attempt. A low bead count alone can mean the cup never moved. The tracked setups lost 256 → 284 → 2 beads across 21 cups per phase.

| Setup | Runs per phase | Level 1 s | Level 2 s after check | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original timing | 18 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 122 → 146 → 107 |
| Timing fix | 18 | 0 → 0 → 0 | — | 0 → 0 → 0 | 0 → 0 → 0 | 125 → 143 → 103 |
| Local controller | 18 | 3 → 5 → 13 | 0 → 0 → 9 | 0 → 0 → 0 | 0 → 0 → 0 | 85 → 100 → 2 |
| Controller + Astra | 18 | 7 → 4 → 17 | 0 → 0 → 15 | 0 → 0 → 0 | 0 → 0 → 0 | 154 → 129 → 0 |
| Direct Astra + local controller | 6 | 2 → 2 → 6 | 1 → 1 → 4 | 0 → 0 → 0 | 1 → 0 → 0 | 17 → 55 → 0 |

**A close call.** Direct Astra · Jade cup. The final open request ended at 17.90 s. The hand reached the release zone at 18.15 s and continued holding the cup. The supervisor read tracker and force data. The direct planner also used front-camera color and depth to locate the table. Live commands reached 18 of 18 supervised trials. In 10 of 18 that closed, a command arrived by the first close tick.

[Compare the three recordings offline](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/force.html) · [Learn the method](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/force/README.md) · [All model scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/three.csv) · [Each matched start](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/triples.csv) · [Force requests and measurements](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/force/results/effort.csv)

## Phase 2 · Does the object slip before the hand moves?

Of the **42 trials with the updated controller**, 34 passed the short test lift, 1 passed the two-second stationary hold and 1 reached the top movement limit. The primary 12-second score was **0/42 in both phases**. By 20 seconds clean transfers fell from **1/42 to 0/42**. The same 36 timing controls ran again, bringing the total to 78 paired starts.

In 33 trials the robot lost a verified grip while trying to hold still. A slower carry cannot fix a grip that fails before travel starts.

[Download the side-by-side viewer](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/hold.html) · [Field guide](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/hold.md) · [Scoreboard CSV](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/scoreboard.csv) · [Phase 1](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/README.md)

Open the downloaded HTML in a browser. Choose an object and a setup, then select any warning or speed change. The chart shows measured hand speed, tilt or object height. Expand **See all five configurations** for both phases on a shared timeline. The two films use a shared clock. Open Astra’s input panel to see which instructions and waypoints actually arrived.

**Five synchronized views** · [π0.5‑LIBERO](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/P.mp4) · [Versal‑9B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/N.mp4) · [Versal‑16B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/results/X.mp4)

![A lifted blue bottle, the hand opening near the edge and the bottle tipped over](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/story.jpg)

Direct Astra, tall blue bottle. Watch from 8.5 seconds through 15.5 seconds. The hold succeeded. The release failed.

| Setup | Runs | Level ¼ s | Level 1 s | Hold passed | Top limit | Clean 12 s | Clean 20 s | Beads lost ↓ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original timing | 18 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 122 → 146 |
| Revised timing | 18 | 0 → 0 | 0 → 0 | — | — | 0 → 0 | 0 → 0 | 125 → 143 |
| VLA + tracker | 18 | 12 → 14 | 3 → 5 | 0 | 0 | 0 → 0 | 0 → 0 | 85 → 100 |
| VLA + tracker + Astra | 18 | 16 → 15 | 7 → 4 | 0 | 0 | 0 → 0 | 0 → 0 | 154 → 129 |
| Direct Astra + tracker | 6 | 6 → 5 | 2 → 2 | 1 | 1 | 0 → 0 | 1 → 0 | 17 → 55 |

Arrows read **Phase 1 → Phase 2**. Hold passed and Top limit are Phase 2 counts. Dashes mark controls without these checks. Level and bead totals use the 20-second window. Losing fewer beads can also mean the hand never reached the cup.

The four VLA rows each pool six starts per model. Direct Astra has six shared trials. We counted it once. [Open the full comparison](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/hold/README.md) · [See the 42 hold tests](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/retention.csv) · [Inspect the warnings](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/hold/results/warnings.csv)

## Phase 1 · Can the hand recover after a missed grip?

We built a grip check and an automatic retry on top of the earlier depth tracker. The motion models kept their released weights.

The new grip checks and retries ran in **42 trials**. A level hold of at least a quarter-second went from **18/42 to 34/42**. Clean deliveries by 20 seconds went from **2/42 to 1/42**. The other 36 trials repeated the two timing controls unchanged.

[Download the offline comparison](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/grip.html) · [Side-by-side scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/scoreboard.csv) · [Experiment notes](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/README.md) · [See the code and run notes](cafe/grip/README.md)

[![The hand closes for a third try, passes a short lift test, and loses the bottle a fraction of a second later](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/grip/results/story.jpg)](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/grip.html)

**Astra on the wide plum bottle.** The third grip passed at 14.05 seconds. It lost contact 0.40 seconds later.

| Setup | Attempts | Two fingers | Lift | Level ¼ s | Level 1 s | Placed | Clean by 12 s | Clean by 20 s | Beads lost ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original timing | 18 | 5 → 4 | 4 → 3 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 129 → 122 |
| Revised timing | 18 | 4 → 3 | 4 → 3 | 0 → 0 | 0 → 0 | 1 → 0 | 0 → 0 | 0 → 0 | 100 → 125 |
| VLA + tracker | 18 | 18 → 12 | 10 → 12 | 7 → 12 | 3 → 3 | 1 → 0 | 0 → 0 | 1 → 0 | 74 → 85 |
| VLA + tracker + Astra | 18 | 18 → 16 | 11 → 16 | 9 → 16 | 4 → 7 | 0 → 0 | 0 → 0 | 0 → 0 | 123 → 154 |
| Direct Astra + tracker | 6 | 6 → 6 | 4 → 6 | 2 → 6 | 1 → 2 | 1 → 1 | 0 → 0 | 1 → 1 | 0 → 17 |

Read each arrow as **previous → Phase 1**. Counts use the same six starting scenes per setup. All columns use the 20-second window except the 12-second primary score. Beads lost are totals across cups, with up to 28 per cup. An untouched cup can lose zero beads. Rows 3 to 5 got the new checks. The 18-run rows pool three VLAs across six starts. The six direct Astra runs count once.

The arm looked for the object again in 32 trials. It closed again in **13**. Both fingers held contact for three readings on a retry in **12**. A repeated lift test passed in **11**. **0** finished cleanly after a retry. Each trial counts once per stage, even if the robot retried twice.

[Versal-9B film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/N.mp4) · [π0.5-LIBERO film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/P.mp4) · [Versal-16B film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/grip/results/X.mp4)

## Live tracking on a moving table

**With tracking, both fingers reached the object in 18/18 VLA trials, up from 4/18 with timing alone. Lifts rose from 4 to 10. Only tracked π0.5 and direct Astra with tracking finished a clean delivery. Each delivered one cup after the 12-second cutoff.** Astra reached 14/18 supervised trials by 12 seconds and 15/18 by 20 seconds. In 7 of those 15, both fingers had already touched the object.

Inspect the five configurations in the [interactive field guide](https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/index.html#tracking). Download the HTML file and open it in a browser. For the recorded comparisons, choose a motion model below.

[π0.5-LIBERO](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/P.mp4) · [Versal-9B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/N.mp4) · [Versal-16B](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/results/X.mp4)

| Motion model | 1 · Original | 2 · Timing | 3 · + tracker | 4 · + tracker and Astra |
|---|---:|---:|---:|---:|
| Versal-9B | 0 lifts · 0 clean | 0 lifts · 0 clean | 3 lifts · 0 clean | 1 lift · 0 clean |
| π0.5-LIBERO | 3 lifts · 0 clean | 3 lifts · 0 clean | 6 lifts · 1 clean | 6 lifts · 0 clean |
| Versal-16B | 1 lift · 0 clean | 1 lift · 0 clean | 1 lift · 0 clean | 4 lifts · 0 clean |

**A · Direct Astra with tracking** used no VLA. It recorded four lifts and one clean delivery by 20 seconds.

Each cell counts six attempts by 20 seconds. **No attempt finished cleanly by the primary 12-second deadline.** The direct Astra comparison uses one shared group of six attempts. With the three VLA families, that makes 78 attempts in this experiment. The [complete results](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/tracking/README.md) include both deadlines, one line per configuration and a timing audit.

[Every attempt](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/trials.csv) · [Supervision coverage](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/supervision.csv) · [Astra commands](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/tracking/results/decisions.csv) · [Which changes helped?](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/tracking.md)

[Local code and instructions](cafe/tracking/README.md) · [Earlier movement diagnosis](cafe/moving/diagnosis/NOTES.md)

## Earlier moving café test

The five VLA setups scored 0/30 clean transfers alone and 0/30 with Astra assigned. The robot received live guidance in 27 of those 30 attempts. No instruction reached the arm on the three Versal‑4B bottle trials. We kept those attempts in the score because the clock never stopped. Direct Astra placed two cups by 12 seconds and three by 20 seconds. Only the ivory cup stayed within all limits.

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

[Full method](cafe/moving/README.md) · [Public recordings and checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/moving/README.md) · [Per-attempt timings](cafe/moving/results/scores.csv)

## Earlier bowl experiments

**[Why did Versal take over 100 steps to close?](benchmark/APPROACH.md)** · [Compare the three hand paths](results/approach/height.png). At step 40 the latest Versal gripper was still about 32 cm above the bowl center. We tested what happened when it closed earlier.

**[Live test with GPT-6.3 Astra](benchmark/LIVE.md)** · [Watch the 39-second comparison](results/paired/comparison.mp4). We trained a new Versal-9B adapter and ran each starting scene twice. With supervision, the bowl ended closer to the plate in all three scenes. Both versions scored 0/3.

[Earlier gripper-only test](benchmark/SUPERVISION.md) · See what a simple rule could reproduce when the arm commands stayed fixed.

**[Did fine-tuning Versal-9B help?](benchmark/TUNING.md)** We trained a small adapter on 41 bowl demonstrations. The bowl came closer to the plate in all three trials. Both the [original](benchmark/README.md) and fine-tuned Versal scored 0/3 for placement. Kratik’s published Inkling commands scored 3/3 on the same starts. [Watch all three methods side by side](results/tuned-comparison.mp4).

**Can a camera model learn to pick up a bowl?** We gave it pictures from two cameras and a small set of demonstrations from an existing simulator. Then we let it move a virtual robot on its own.

[Watch the bowl comparison](results/bowl.mp4) · [Watch the coffee test](results/desk.mp4) · [Explore all 11 handbook layers](HANDBOOK.md) · [Try LatentVerse](#where-versal-fits)

## What happened on the Mac

The task in [LIBERO Spatial](https://github.com/Lifelong-Robot-Learning/LIBERO) is to pick up the black bowl between the plate and the ramekin and put it on the plate. Robosuite supplies a virtual Franka Panda arm and controller. MuJoCo simulates contact and movement. LIBERO decides whether the goal was reached.

**The strongest predictor matched 149 of 160 recorded gripper commands. When it had to control the whole robot, it placed zero of three bowls.** A hand can close at the right moment and still be a few centimeters away. The next camera view then differs from anything in the demonstration.

### Test 1 · Predict the next gripper command

We used [SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) and [one public demonstration file](https://huggingface.co/datasets/yifengzhu-hf/LIBERO-datasets/tree/main/libero_spatial). Training used 10 evenly spaced frames from each of 16 demonstrations, with a front view and a wrist view per frame. Testing used 16 different demonstrations. The question was always the same. Should the gripper be commanded open or closed at this instant?

| Method | Correct / 160 | What it could use |
|---|---:|---|
| Original vision-language model (VLM) | 70 | Two views and the instruction. It always chose close. |
| Always choose the most common training command | 90 | No images. It always chose open. |
| VLM with a trained LoRA adapter | 102 | Two views and the same instruction. LoRA trains a small addition to a frozen model. |
| Timing shortcut | 144 | Which tenth of the recording we sampled. This uses the full demonstration length, a clue unavailable during normal operation. |
| Numeric action predictor | 149 | A separate linear layer trained on the frozen visual features of both views. It outputs all seven commands for this one task. |
| Same numeric predictor with scrambled camera pairs | 77 | The paired views now come from the wrong moments. |
| Same numeric predictor with a frozen wrist view | 90 | Only the front view updates. |

**What changed during training?** The LoRA adapter learned 92,160 parameters in the last six language blocks over 12 passes through the training frames. We compared the next-token scores of 0 and 1. The separate numeric head used ridge regression to map camera features to three translation controls, three rotation controls and one grip command. Its task is fixed. It has no mechanism for switching tasks based on language. This tests two ways to produce actions on a small sample. It cannot rank all VLAs against all VLMs.

There was an earlier [pilot](results/pilot.json) on eight separate demonstrations. After three passes, the adapter simply guessed open every time. We reserved that pilot set when comparing longer training and the numeric approach. The 160 test frames share 16 trajectories, so adjacent predictions are correlated. [Exact counts and movement errors](results/bowl.json) · [Per-frame decisions](results/decisions.csv)

### Test 2 · Put the controller back in the loop

Each step now changes the world. For each of the first three held-out starts, we restored the same recorded initial simulator state for every method. Each run had at most the length of its original recording. The camera models saw fresh views after every movement. The success check is LIBERO's built-in task predicate. This small diagnostic does not reproduce the full official benchmark.

| Who chose the arm movement? | Who chose the grip? | Placed / 3 |
|---|---|---:|
| Recorded demonstration | Recorded demonstration | 3 |
| Numeric predictor | Numeric predictor | 0 |
| Numeric predictor | LoRA adapter | 0 |
| Recorded arm commands | Numeric predictor | 1 |
| Numeric predictor | Recorded grip commands | 0 |

The first row checks whether the simulator can reproduce the task. The last two rows provide part of the correct answer. They help locate errors. Restoring grip timing alone was insufficient. Restoring the arm commands helped once. Three starts are too few to establish which method is best.

[Live run logs](results/rollouts.json) · [Partial replay checks](results/diagnostic.json) · [Simulator code](libero_sim/rollout.py)

### How close is this to Kratik's project?

[Kratik Lodha's release](https://huggingface.co/kratikl/Inkling-MuJoCo) trained an Inkling 2 Mini adapter with 1,604 LIBERO demonstrations. It writes whole robot action sequences as text and repeatedly acts on fresh observations. Our smaller text experiment learns only the gripper decision on one bowl task. A separate numeric model supplies the six arm channels. It would be misleading to compare our frame accuracy to his whole-task completion rate. [His code and methodology](https://github.com/kratik1/inkling-libero)

## Run it yourself

The existing Mac checkout is already set up. Open Terminal in the repo. Run individual commands with the environments shown below. On a fresh clone use [uv](https://docs.astral.sh/uv/) and Python 3.12. The training environment is separate from the older MuJoCo runtime that LIBERO expects.

```bash
# Fresh clone only. The training dependencies include PyTorch.
uv sync --locked --extra train

# Start with these. No accounts, weights or GPU needed for the scripted checks.
.venv/bin/python desk.py
.venv/bin/python layers.py
.venv/bin/python -m unittest -v
# Optional local graphics. Creates runs/desk.mp4.
.venv/bin/python desk.py --video
```

In the coffee task the paddle must push the orange cube inside the green zone, avoid touching the cup and keep its peak displacement below 5 mm. Try changing the position error in [layers.py](layers.py) from 4 cm to 1 cm. Predict which layouts will still work, then run the file. These scripted checks use simulator coordinates.

```bash
# Download about 1 GB of public model and task data on first run. Train locally.
.venv/bin/python gripper.py

# Prepare and verify only the required scene assets in an isolated simulator.
.venv/bin/python libero_sim/setup.py
# Run the actual task using the trained head and adapter from runs/bowl/.
.vendor/libero-lab/.venv/bin/python libero_sim/rollout.py </dev/null
.venv/bin/python libero_sim/compare.py --demo 24
# Repeat with one part of the answer supplied by the demonstration.
.vendor/libero-lab/.venv/bin/python libero_sim/rollout.py --policies given_arm given_grip </dev/null
```

Use a Mac terminal with graphics support for the rendered tests. The simulator runs offline after setup and training. Standard input is redirected to skip LIBERO's optional path prompt. Playback is at 20 simulated steps per second. Real elapsed time includes camera rendering, inference, physics and recording. The comparison holds each last pre-action frame when its run ends. The result labels use the post-action simulator check.

Local outputs under `runs/` can be overwritten on each rerun. Reference summaries and videos live in `results/`. Model weights, raw datasets, private tokens, local environments and upstream repos stay outside Git.

## Where Versal fits

[LatentVerseTech on Hugging Face](https://huggingface.co/LatentVerseTech) publishes [4B](https://huggingface.co/LatentVerseTech/versal4b), [9B](https://huggingface.co/LatentVerseTech/versal9b) and [16B](https://huggingface.co/LatentVerseTech/versal16b). Anonymous metadata checks succeeded for all three. We ran the official VersalScope communication test locally. The first cloud job ran the released Versal-9B weights. The second trained and tested a small adapter with those weights frozen. The Mac runs the simulator and can replay the saved robot commands offline.

```bash
.venv/bin/python versal.py hub                  # Check model file sizes, metadata only
.venv/bin/python versal.py fetch                # Pin the two upstream Git repos under .vendor
.venv/bin/python versal.py tasks                # Five existing tasks
.venv/bin/python versal.py tasks --task organize_table
.venv/bin/python scope_check.py                # One synthetic request to a local hold policy
```

The [VersalScope benchmark](https://github.com/LatentVerseTech/VersalScope) contains 360 subtasks and 1,800 trials. The local check confirms 16 unchanged control steps from the official hold policy. It verifies the connection only. A useful follow-up in VersalScope would be [pressing a single button](HANDBOOK.md#existing-simulation-tasks-worth-trying).

- **Browser route.** [LatentVerse's platform](https://versal.latentversetech.com/platform/) links to [Sim Studio](https://versal.latentversetech.com/studio/). Access requires separate permission. Confirm which hosted model and scenario you can use before treating a hosted result as a specific checkpoint.
- **Exact weights.** The [reference environment](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/ENVIRONMENT.md) uses Linux and NVIDIA CUDA. [LatentVerse lists](https://github.com/LatentVerseTech/Versal/tree/44f5aa877339f0c2ee2d52819af3cdaae50f8e04) about 12, 20 and 40 GB of inference GPU memory for 4B, 9B and 16B respectively. Simulation and training need additional resources. These numbers differ from download sizes. Versal code and weights carry a CC BY-NC 4.0 license.
- **Connecting the two.** Live VersalScope uses RoboDojo assets, Isaac Sim, Isaac Lab and cuRobo. Implement the [policy adapter](https://github.com/LatentVerseTech/VersalScope/blob/f2fa3c882910900fd9763fee6685ed770fddd55a/docs/POLICY_INTERFACE.md) between its observations and the [Versal camera and action format](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md). LIBERO's seven relative controls and Versal's dual-arm camera-frame output have different meanings. Swapping the model ID alone would produce an invalid test. Build and validate the conversion before scoring or fine-tuning.

Replaying the saved actions locally requires no paid job, model upload or access token. Rerunning full Versal inference on Hugging Face incurs GPU charges. Only use these scripts in simulation.
