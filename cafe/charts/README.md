# Moving café results by phase and model

[Overview PNG](phase-by-model.png) · [Detailed PNG](configurations.png) · [Results CSV](results.csv)

**Read across a row** to see how a setup performed as the controller changed. **Read down a column** to compare setups in one phase. Darker cells mean more successes. A dash marks a setup we did not run. A zero means we ran it and every attempt failed the landing check.

![Phases 1–8 compare clean landings on six repeated scenes. Phase 9 compares five local controllers on 100 new scenes. The frozen controller recorded 70 clean landings and 57 verified releases.](phase-by-model.png)

## What changed over time?

- **Phases 1–3** tested grip checks, a stationary hold and grip force. The hand could lift an item and still fail to deliver it. In Phase 3, 28 of 42 attempts with local tracking held the item level for two seconds. None landed it cleanly by 20 seconds.
- **Phases 4–5** added destination tracking and changed how the hand carried and released the object. With fixed grip on the original six starts, π0.5 with Astra went from 2 to 4 clean landings.
- **Phases 6–7** tested load feedback and how the timing of instructions affected the hand. Phase 7 also tested a preset instruction with the same delay as Astra. Across all three models, both grip settings and 12 starts, the script recorded 34 clean transfers in 72 attempts. Live supervision recorded 30.
- **Phase 8** froze the local controller and tuned the final action layer of each vision-language-action model (VLA). The overview uses six familiar scenes, which overlap with development. For a test on unfamiliar scenes, use the bottom of the detailed chart.
- **Phase 9** tested five local programs. The three rows with model names use examples from successful earlier runs, including local corrections. The frozen controller led on verified releases with 57/100. The best learned variant used π0.5 examples and scored 50/100. These scores describe the local programs.

## All control setups and the Phase 8 test

![Control setups by phase including timing, fixed and adaptive grip, Astra and scripted instructions. On six new Phase 8 scenes, tuned Versal-9B with Astra had four verified releases, compared with two without Astra.](configurations.png)

**How to read the Versal-9B result.** On the six new Phase 8 starts, the tuned model with Astra and the local controller alone both landed four objects cleanly. All four passed the release check with Astra. Three passed with the local controller alone. One attempt per scene is too little to establish a general advantage.

**What the rows mean.** Local control tracks the item, checks contact and can correct the hand. With a VLA, the model proposes movements. Adding Astra lets a planner send instructions during the attempt. A model can receive an instruction too late to change the grasp. Direct Astra uses the local controller without a VLA. The minimal Astra condition omits the added tracking controller. The control rows keep the original gripper interface. Adaptive grip varies force during the task.

**Scoring.** A clean landing requires a lifted item to settle upright at the destination without a drop, tip or spill. The cup contains 28 beads as a spill proxy. A verified release also requires the hand to open deliberately, withdraw and avoid further contact through the end of the recording. Phases 1–8 use the extended 20-second score, including phases that also reported a 12-second deadline. Phase 9 uses 20 seconds of simulation time on a Mac. The controller, training and timing changed across phases, so a change in a row cannot be attributed solely to the model.

## Check the numbers

The [CSV](results.csv) contains overlapping summaries. To avoid double counting, choose one object filter and one set of scenes for each setup.

| Column | How to use it |
|---|---|
| `phase`, `code`, `setup`, `grip` | Identify the run group. For the overview, choose local control with the phase default in 1–3, fixed grip in 4–8 and tuned model rows in 8. |
| `cohort` | `original6` is B0–B2 and C0–C2. `additional6` is B3–B5 and C3–C5. `new6` is the Phase 8 test on B6–B8 and C6–C8. Phase 9 uses `repeat18` and `new100`. The `all` rows combine the scenes in that phase. |
| `object` | Choose `both` for the charts, or filter to `bottle` or `cup`. |
| `attempts`, `lifted`, `clean20` | Counts of runs, lifts and clean landings. Divide by attempts to obtain rates. |
| `strict`, `strict_eligible` | Verified successes under the no-later-contact rule and the number scored. A blank means this field was unavailable. Earlier phases sometimes reported different release checks. |
| `reused_from_phase7` | Phase 8 reused 72 base-model results from Phase 7 on familiar scenes. Both the tuned overview and the six new Phase 8 scenes exclude those reused results. |

To rebuild, run these commands from the directory containing this page with Python 3.12 and Pillow installed. The scripts use the archived trial tables, including Phase 8’s combined matrix. They check the original scene fingerprints, group sizes, unique attempts and reused records. No models or simulations run.

```sh
python -B summarize.py  # CSV only, standard library
python -B build.py      # Both PNGs and CSV
```
