# Phase 6 · Moving bottles and cups with hidden loads

29 December 2026 · Custom MuJoCo café test · GPT-6.3 Astra, π0.5-LIBERO, Versal-9B and Versal-16B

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


## How to read the experiment

Imagine reaching for a bottle on a moving table. First the hand has to arrive where the bottle will be when the fingers close. Next it has to lift the bottle, wait without slipping, carry it to a stationary blue table, lower it and let go. Each step can fail even when the previous step succeeded.

- **What repeated?** The same three bottles and three cups as Phase 5, with matching first images from both cameras. Five existing configurations account for 120 pairs. The new local-only and minimally assisted configurations add 30 familiar attempts.
- **What was held back?** Six new scenes, 150 attempts. Three bottles share one shape and start but have different masses. The other three scenes use new cups. The local screen used only the original six scenes. “Unseen” means held out from our development, not a claim about any model’s pretraining.
- **What changed?** We changed the interception, grip, weighing and carry software. We also tested faster inference and a conditional action from Astra. There was no fine-tuning. Each exact combination ran once. Do not treat the 300 attempts as 300 independent objects.
- **How was time handled?** The simulation ran on a 20 Hz clock while inference and the agent replies ran asynchronously. The camera tracker refreshed at 10 Hz. New VLA predictions were requested at least four ticks apart with at most one outstanding request. An agent could receive observations every six ticks. The simulator checked connection readiness between trials. During a trial it never waited for a reply. 14 of 108,887 ticks started more than 50 ms late.

The [frozen plan](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/plan.json) records the source hashes, development split, order and three outcomes. The [audit totals](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/audit.json) include late or missing agent replies. The elapsed-time comparison uses the actual systems as run, including their different planning and network delays.

## Recommendation

Keep Phase 5 as the default for the original moving scenes. The 20-second score fell from 29/120 to 18/120. The earliest sign of trouble was pickup. Lifts fell from 79 to 67. The 18 clean Phase 6 matches were all cups. There were no clean bottles among the 60 matched bottle attempts.

With local assistance the VLA + Astra setup scored 30/72, compared with 8/72 without Astra. The assisted version passed 23 pairs the other version missed, and the reverse happened once. The assisted VLA arm used the same conditional grip rule every time a reply arrived. None of those replies used a frame containing the measured weight. This is evidence for a useful command interface. We cannot claim an advantage from the planner interpreting weight.

The local-only rule is a useful control. It scored 7/12 clean on familiar scenes and 12/12 on the held-out set. Only 10 of those 12 new landings had a verified release without a later touch. “Unseen” is not a difficulty rating. These held-out bottles share one shape and drive pattern.

**Next test.** Keep the fast decoder and compare it with the original decoder under an identical controller. Separately, test a short-lived close request that expires on lost alignment. Let the hand complete its descent while the target remains centered, then close only after checking height and alignment. For the weight question, explicitly request a second planner choice using the measured load, log its observation and compare with exactly the same local speed rule alone. Do not count a standing permission as a response to a new measurement.

## 1. What changed in the matched attempts?

Cells show Phase 5 → Phase 6. The first five configurations are matched by controller, grip and starting scene. A model-specific row has six attempts without local assistance or twelve with it. The direct controller appears once.

| Controller | Matched | Lift | Clean 12 s | Clean 20 s | Verified | No retouch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO · original | 6 | 2 → 4 | 0 → 0 | 0 → 0 | — | — |
| π0.5-LIBERO · corrected | 6 | 6 → 5 | 0 → 0 | 0 → 0 | — | — |
| π0.5-LIBERO + local | 12 | 10 → 10 | 0 → 0 | 6 → 2 | 0 → 0 | 0 → 0 |
| π0.5-LIBERO + local + Astra | 12 | 12 → 12 | 2 → 2 | 6 → 4 | 3 → 4 | 3 → 3 |
| Versal-9B · original | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-9B · corrected | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-9B + local | 12 | 8 → 1 | 0 → 0 | 4 → 0 | 3 → 0 | 1 → 0 |
| Versal-9B + local + Astra | 12 | 12 → 12 | 0 → 0 | 6 → 3 | 4 → 3 | 4 → 3 |
| Versal-16B · original | 6 | 1 → 1 | 0 → 0 | 0 → 0 | — | — |
| Versal-16B · corrected | 6 | 0 → 0 | 0 → 0 | 0 → 0 | — | — |
| Versal-16B + local | 12 | 5 → 7 | 0 → 0 | 1 → 2 | 1 → 2 | 1 → 2 |
| Versal-16B + local + Astra | 12 | 11 → 10 | 0 → 0 | 1 → 5 | 0 → 4 | 0 → 3 |
| Direct Astra + local | 12 | 12 → 5 | 0 → 0 | 5 → 2 | 5 → 2 | 5 → 2 |
| **Total** | 120 | 79 → 67 | 2 → 2 | 29 → 18 | 16 → 15 | 14 → 13 |

By 20 seconds, 6 previous failures became clean transfers, 17 previous successes failed, and 12 passed in both phases. For strict releases the corresponding counts are 6, 7 and 7. Counts at the original 12-second deadline are separate. [See each paired change](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/changes.csv).

| Object | Phase 5 clean at 20 s | Phase 6 clean at 20 s | Phase 5 strict | Phase 6 strict |
| --- | ---: | ---: | ---: | ---: |
| Bottle | 4/60 | 0/60 | 1/42 | 0/42 |
| Cup | 25/60 | 18/60 | 13/42 | 13/42 |

## 2. Which model and who controls it?

Phase 6 clean transfers by 20 seconds across all 12 scenes. The very same three frozen checkpoints appear in each row. Each local row includes two grip settings.

| Controller | π0.5-LIBERO | Versal-9B | Versal-16B |
| --- | ---: | ---: | ---: |
| VLA · original timing | 1/12 | 0/12 | 0/12 |
| VLA · corrected timing | 0/12 | 0/12 | 0/12 |
| VLA + local | 5/24 | 0/24 | 3/24 |
| VLA + local + Astra | 11/24 | 8/24 | 11/24 |
| VLA + Astra · minimal | 0/12 | 0/12 | 0/12 |

**Direct Astra + local** completed 5/24. **Local alone** completed 19/24. Both run without a VLA. Neither is a general robot benchmark. The local program knows the task structure and how to look for a blue destination in this scene.

| Setup | What provides the next motion? | What can intervene? |
| --- | --- | --- |
| VLA, original | The model proposes a batch of hand movements. Start with the first command. | Normal robot control translates actions to joints. |
| VLA, corrected | The same model. On later predictions, use elapsed time and hand movement to skip stale steps. | Normal robot control. |
| VLA + local | A VLA proposes motion. | Local code aligns, checks contact, retries, weighs and can steer the carry and release. |
| VLA + local + Astra | The VLA still proposes the arm motion. Astra can change language, pace and grip requests. | Local code decides when the grip and release conditions are met. |
| Direct Astra + local | Astra supplies timed hand positions and gripper states from measured positions and feedback. | The same local checks can reshape that path. |
| Local alone | A written rule aims at a camera-tracked object, requests closure nearby, then signals transport. | The same local controller completes the sequence. No learned policy or Astra. |
| VLA + Astra, minimal | The VLA with timing correction receives Astra’s wording, pace and finger requests. | Sensor readings are available. No local alignment, grip protection, carry or release routine. |

The local controller changed at least one arm command component on 87.3% of all steps in the assisted VLA + Astra trials. A change can be small. This measures how often the requested and executed vectors differ, not how much credit any component deserves.

## 3. Did Astra help?

Each row repeats the same scene, grip rule and VLA. Minimal pairs use the timing-corrected VLA as their comparator. “Only with” and “Only without” count attempts which passed on one side of the pair. All scores are clean by 20 seconds.

| Model and assistance | Pairs | Without Astra | With Astra | Only with | Only without | Reply applied |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO · local | 24 | 5 | 11 | 6 | 0 | 22 |
| π0.5-LIBERO · minimal | 12 | 0 | 0 | 0 | 0 | 12 |
| Versal-9B · local | 24 | 0 | 8 | 8 | 0 | 24 |
| Versal-9B · minimal | 12 | 0 | 0 | 0 | 0 | 12 |
| Versal-16B · local | 24 | 3 | 11 | 9 | 1 | 22 |
| Versal-16B · minimal | 12 | 0 | 0 | 0 | 0 | 12 |

With the local controller in place, the aggregate score changed from **8/72 to 30/72**. With minimal assistance it changed from **0/36 to 0/36**. See the [108 paired attempts](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/supervision.csv). Order was staggered across workers. Network timing, inference timing and the planner’s decisions can all change the result.

| Setup | Assigned | Received | Median first action by Astra | Decision before close¹ | Used weight frame |
| --- | ---: | ---: | ---: | ---: | ---: |
| Astra + VLA + local | 72 | 68 | 3.9 s | 44/68 | 0 |
| Astra + local | 24 | 19 | 4.8 s | 14/14 | 0 |
| Astra + VLA minimal | 36 | 36 | 4.45 s | 9/36 | 0 |

¹ The denominator requires both an applied decision and a first closing command. A tie counts as late. The weight column counts attempts with an applied command whose source observation already contained a wrist mass estimate. Wrist force changes were available separately. The data cannot show the model’s private reasoning.

Two separate GPT-6.3 Astra test agents used live console readings derived from the cameras and hand sensors. They received the goal, tracked position and speed, hand coordinates, finger gap, force change and progress. They had no score, true weight, simulator object coordinates or policy name in the observation. The consoles displayed sensor summaries. Camera images are archived with each applied decision for verification. This experiment does not test whether Astra can localize a bottle from raw pixels unaided.

The assisted supervisor could issue **PICK_PLACE**, a conditional request for pickup followed by opening at the destination. The motion software checks the conditions as the hand moves. The agent can choose a prepared instruction, pace and grip mode. It does not calculate every joint movement. In 68 of 72 local VLA trials the agent used this option. All 68 applied plans in this group used the same instruction and conditional grip option. The chosen pace multiplier was 1.00 in 33, 0.95 in 20, 0.90 in 13 and 0.85 in two. None received a second applied decision. A later action can therefore come from a single earlier authorization. A scripted version of this exact option at the same timing would help separate the value of Astra’s judgment from the value of the conditional grip logic.

Astra reviewed live camera-derived positions and hand feedback. The simulation ran while it responded. After early delays, a second reader forwarded the measurement at the front of a camera packet before the remaining images finished downloading. It provided the first command’s source frame in 82 trials. This changed network timing during the experiment. Every assigned attempt is counted, including those without a reply. The direct agent had 5 attempts with no applied plan. Overall, 123 of 132 assigned attempts received at least one decision. Median age of the source observation for the first applied command was 3.45 seconds. A planner that sent a command after weighing may still have been looking at an earlier observation.

[Applied commands and source timestamps](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/decisions.csv) · [Every assigned trial](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/astra.csv) · [Relay acknowledgments](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/requests.csv) · [Timing by role](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/timing.csv)

### Did supervision arrive sooner on the same scenes?

| Controller | Phase | Assigned | Received | Median first command | Applied commands |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct Astra | 5 | 12 | 12 | 4.175 s | 13 |
| Direct Astra | 6 | 12 | 9 | 4.6 s | 10 |
| VLA + local + Astra | 5 | 36 | 36 | 4.7 s | 114 |
| VLA + local + Astra | 6 | 36 | 32 | 3.875 s | 32 |

The median uses trials that received a reply. Earlier replies on the remaining attempts may coincide with more missing replies. The conditional mode reduces the need for repeated messages. The median fell from 4.70 to 3.88 seconds in the 36 matched supervised VLA attempts. In each phase exactly 21 received a decision before the first close. Four attempts missed a reply entirely in Phase 6. The [matched timing log](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/paired_astra.csv) counts every assignment.

Of 68 supervised VLA pairs with a local controller and an applied decision, 33 had different executed actions before the first decision arrived. In 8 pairs the seven command components agreed to within one millionth across their entire common time window. Different timing can change the hand motion independently of Astra. See [first command and object differences](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/motion_pairs.csv).

## 4. How did the hand estimate weight?

The software estimates weight. It measures the change in wrist force from the initial reading, takes a median over seven eligible samples when both fingers are engaged during the hold, and divides by gravity. The first estimate is scored. A retry can reset it. Motion speed can respond to that estimate even if no new Astra command arrives.

![Three fixed-grip trials viewed eight seconds after starting](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/weight.jpg)

At eight seconds, each hand is using π0.5 with Astra, local tracking and fixed grip. The labels show final outcomes and the first wrist estimates. Each recording holds its last frame after stopping. Watch the [20-second replay](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/weights.mp4). The bottle labels are visible only to viewers.

| Scene | Hidden load | Estimates / tracked | Median estimate | Clean | Strict |
| --- | ---: | ---: | ---: | ---: | ---: |
| B4 | 150 g | 12/16 | 168.3 g | 5 | 4 |
| B3 | 350 g | 12/16 | 360.6 g | 2 | 2 |
| B5 | 550 g | 10/16 | 558.4 g | 2 | 1 |

Each mass has 16 tracked attempts at the same shape, position and table motion. True mass is unavailable to the planner and controller. Settling can slightly change the first pixels across masses. We matched image hashes across controllers within each scene. An absent reading often means the hand failed to keep a grip long enough to measure anything.

The wrist produced 135 first estimates in 192 tracked attempts, with a median absolute error of 13.3 g. The estimate comes from controller code. We cannot tell from an accurate reading alone whether Astra used it. The new cups vary in shape, position, mass and color. Each contains 28 beads, so a zero-spill run only demonstrates retention under this particular approximation. [Weight estimates by scene](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/payload.csv).

## 5. Where did transfers break?

### The model asked to close. Did the hand close?

A model’s request can be overridden while the hand is still aiming. On the original 12 Versal-9B + local attempts without Astra, the model asked to close on every trial in both phases. In Phase 6 only one trial had an executed close. In the other 11 the controller recorded a close request while still aligning vertically. A brief request can end before the fingers are low enough. The logs establish the mismatch. Several things changed at once, so they cannot identify the faster decoder as the sole cause.

| Versal-9B on the same starts | Trials requesting close | Close issued | Lifted | Clean by 20 s |
| --- | ---: | ---: | ---: | ---: |
| Phase 5 + local | 12 | 8 | 8 | 4 |
| Phase 6 + local | 12 | 1 | 1 | 0 |
| Phase 5 + local + Astra | 12 | 12 | 12 | 6 |
| Phase 6 + local + Astra | 12 | 12 | 12 | 3 |

On these 12 supervised Phase 6 trials Astra authorized a conditional pickup in all 12. The sustained request let the controller keep trying to close. Nine of the 12 lifts still failed to end in a clean landing. The [gripper audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/closing.csv) distinguishes raw requests, supervised requests, executed commands, confirmed two-finger grasps and lifts.

### From lift to release

Local-controller attempts only. These milestones can overlap. A robot can lose its grip, retry and still succeed.

| Object and split | Attempts | Lift | Hold | Enter zone | Lost grip at least once | Clean | Strict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bottle · familiar | 48 | 33 | 22 | 5 | 31 | 1 | 0 |
| Bottle · unseen | 48 | 37 | 24 | 16 | 18 | 9 | 7 |
| Cup · familiar | 48 | 36 | 35 | 29 | 8 | 24 | 16 |
| Cup · unseen | 48 | 38 | 38 | 34 | 4 | 28 | 21 |

Of the 96 tracked bottle attempts, 49 lost grip at least once. For cups it was 12 of 96. In 4 tracked cup attempts at least one bead escaped. A failed pickup may lose no beads. Only 52 tracked cups finished cleanly. See [first missing milestones](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/diagnosis.csv) and [the event log](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/events.csv).

| Setting | Lift | Hold | Zone | Lost grip | Clean | Strict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed | 74/96 | 56/96 | 43/96 | 31/96 | 33/96 | 23/96 |
| Adaptive | 70/96 | 63/96 | 41/96 | 30/96 | 29/96 | 21/96 |

There are 96 fixed versus adaptive pairs. Adaptive gained 7 strict releases and lost 9 relative to fixed. The same grip setting can behave differently at different speeds. The order of the settings alternates. [All matched grip trials](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/grips.csv).

**A landing is different from a gentle set-down.** At 13.50 s in P063, π0.5 by itself commanded the gripper to open on the cherry cup. At the last recorded finger contact the base was 93.7 mm above table level. At the next reading it was 74.7 mm above the table. It landed upright with all the beads and passed by 20 s. The unassisted controller has no strict release monitor. Replay the new cherry cup with π0.5 and original timing at 13.5 seconds.

Across all Phase 6 clean transfers the median base height on the first finger-free reading after final contact was -1.6 mm for strict passes and 3.8 mm for the others. Heights near zero can be slightly negative as contacts settle. This [additional measurement](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/touchdown.csv) was calculated after the runs and never changed an official score.

## 6. What ran faster?

| VLA | P5 median | P6 median | P6 p95 | Batches used | Median observation age |
| --- | ---: | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 66.65 ms | 68.12 ms | 69.66 ms | 7181 | 100.0 ms |
| Versal-9B | 2009.8 ms | 329.73 ms | 341.359 ms | 4208 | 350.0 ms |
| Versal-16B | 1955.4 ms | 1941.64 ms | 1963.631 ms | 784 | 1950.0 ms |

Versal-9B used a CUDA graph for the action decoder, reducing median batch time by a factor of 6.1. In a single preflight check the largest position difference was 4.0 mm. Versal-16B could not capture its decoder graph. Its second option differed by 11.1 mm, above our 6 mm tolerance, so we kept its original path. π0.5 kept the same inference engine. The speed check compares just one initial prediction per Versal model with the same seed. It cannot guarantee equivalent trajectories. The batch timer includes communication with the inference process. “Observation age” counts 50 ms simulation steps from request to first use. Unused final batches are excluded. [Applied prediction batches](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/inference.csv) · [Optimization checks](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/backends.json).

Here are the same timing measures restricted to the original configuration mix. The first table uses all Phase 6 predictions. A fast model can deliver more predictions within a trial. Neither table measures time to complete a transfer.

| Model · original 36 per phase | P5 median | P6 median | P5 batches | P6 batches |
| --- | ---: | ---: | ---: | ---: |
| π0.5-LIBERO | 66.65 ms | 68.13 ms | 2890 | 3087 |
| Versal-9B | 2009.795 ms | 330.17 ms | 302 | 1947 |
| Versal-16B | 1955.4 ms | 1944.04 ms | 327 | 342 |

[Matched timing measures](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/paired_speed.csv).

## 7. What ran locally before the GPUs?

All 258 mechanical trials used the six original scenes in the simulator. They used scripted approach and placement requests. No VLA or planner was graded in this step.

| Stage | Change tested in Phase 6 | Why it matters |
| --- | --- | --- |
| 6A · Intercept | Correct the estimated intercept with recent motion for short items. Retain the earlier prediction on tall items. | The table moves while the hand approaches. |
| 6B · Grip geometry | For tall objects, infer neck length from depth and clamp the target to 26–27 mm below the top. Short items keep a grip at 60% of height. | The fingers must reach a surface they can hold. |
| 6C · Weigh | Use wrist-force samples during the two-second stationary hold. | Identical-looking bottles may carry different loads. |
| 6D · Carry | Slow the test lift for tall objects. Limit acceleration and speed according to estimated weight and movement in the fingers. Retain the earlier profile on light cups. | A correct estimate cannot restore a grip already lost. |

We screened 18 intercept, 24 geometry, 48 pace, 24 approach, 72 delay, 36 angle and 36 timing-window runs. In the delay screen each design had 36 attempts across 0, 0.9 and 2.1 seconds of imposed delay. The Phase 5 design scored 21 clean and 15 strict. The Phase 6 design scored 19 clean and 14 strict. We retained the candidate for the requested live comparison despite the weaker local result. This is a combined test. It cannot isolate the benefit of any one change.


### What if only the start time changes?

After the GPU benchmark started, we ran a separate local diagnostic on the original six scenes, with fixed and adaptive grip. The first five rows progressively change the mechanics under the same camera-based local policy. We recorded wrist readings throughout. The slower test lift and adaptive effort use one shared switch. The last row keeps the final code and delays the first motion by the median 4.8 seconds observed in the direct trials with replies. The support keeps moving. These attempts use simulated time on the Mac and no live AI.

| Local rule · 12 attempts each | Lift | Hold | Zone | Clean 12 s | Clean 20 s | Strict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier design | 12 | 12 | 6 | 2 | 7 | 5 |
| Add intercept | 12 | 12 | 6 | 2 | 7 | 4 |
| Add neck fit | 12 | 11 | 5 | 2 | 6 | 2 |
| Add slower test lift and effort rule | 12 | 11 | 6 | 2 | 5 | 2 |
| Add load-aware carry | 12 | 11 | 7 | 2 | 4 | 2 |
| Same full design, start 4.8 s late | 12 | 10 | 6 | 0 | 6 | 4 |

In this local check, 4 of 12 immediate starts and 6 of 12 delayed starts finished cleanly. Waiting changes the position and speed of the table at pickup. Here the longer delay improved the count by 20 seconds but missed the 12-second deadline every time. Delay alone cannot explain the live scores. This test has no Astra plans. The Mac’s immediate count differs from the GPU worker’s 7/12 with the same local rule. These use separate simulator installations and rendering paths, so compare only rows within this diagnostic. We did not isolate the source of that difference. It is separate from the 258 development attempts and 300 live trials. [All 72 diagnostic rows](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/delay_check.csv).

## 8. Scoring, cost and verification

**Primary** counts clean by 12 seconds. **Extended** allows 20 seconds. A lift requires a two-finger grasp followed by contact above 25 mm. For ten consecutive steps the object must be inside the destination, touching the table, less than 10° from upright and moving less than 1.5 mm per step, with open, clear fingers. A tilt above 45°, a fall more than 35 mm below table level or a lost bead disqualifies it. **Strict** also requires a recorded set-down and release sequence, three clearance readings and no further finger contact before the recording ends. A dash means the check was unavailable.

Three Hugging Face RTX PRO 6000 workers ran 100 attempts each. The estimated GPU charge is **$4.77** using start and finish times at $2.75 per hour. That excludes local work, subscriptions and taxes. The [time-based estimate](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/cost.json) is not an invoice.

[Source package](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/adapt) · [All result files](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/adapt/results) · [P worker](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/P.zip) · [N worker](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/N.zip) · [X worker](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/adapt/results/X.zip) · [Phase 5 audit](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/carry/README.md)

1. Use the Hugging Face repository root with its Python sources, the three worker archives and result tables, plus the Phase 5 trials, calls, latency and diagnosis CSVs. Each archive holds 100 trajectories and the observation packets for its applied decisions. The worker letter identifies a device, not necessarily the controller in a direct or local-only trial.
2. With Python, NumPy, SciPy and Pillow installed, run `python -m adapt.audit --verify`. This checks the manifest, trajectory shapes, paired first-camera hashes, control requests, exposure to planner inputs, scored endpoints and the exported core tables. It uses saved evidence without launching a GPU job.
3. To regenerate derived tables locally, run `python -m adapt.analyze`, `python -m adapt.diagnosis`, `python -m adapt.comparison`, `python -m adapt.touchdown` and `python -m adapt.story`. Release-height analysis and `python -m adapt.film` also read `carry/results/runs.zip`. Film generation and `python -m adapt.highlight` use FFmpeg with libx264.
4. Reproduction from source can vary with live decisions, real wall time, network conditions and numerical precision. The replay viewer contains all 420 recordings from both phases, sampled at four images per second. The original logs run at 20 Hz. The final frame repeats for videos that finish early.
