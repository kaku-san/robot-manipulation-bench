# Robot manipulation benchmark

We started with a bowl that the robot could not pick up. We finished by testing whether a moving bottle or cup could land upright and stay undisturbed when the hand withdrew.

## Phase 10 · Closing results

[Watch the 48-second film](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/comparison.mp4) · [Every recording](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/VIDEOS.md) · [Full findings](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/README.md) · [Data](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/ten/results) · [Credits](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/CREDITS.md)

**Across the same 100 LitchiCore scenes, the local controller went from 53 to 72 verified transfers.** Its cup score went from 13 to 33 out of 50. Its bottle score went from 40 to 39 out of 50 with the bottle rule unchanged. On **20 fresh cup positions** the local controller improved from **5 to 18 verified transfers**.

[![Results from Phase 1 through 10](cafe/ten/results/phase-by-model.png)](cafe/ten/results/phase-by-model.png)

| Local policy | P9 verified | P10 verified | Bottles / 50 | Cups / 50 | P10 clean | Gained | Lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local | 53 | **72** | 39 | 33 | 93 | 24 | 5 |
| Public skills | 48 | **75** | 39 | 36 | 95 | 31 | 4 |
| Public + π0.5 examples | 48 | **70** | 37 | 33 | 94 | 28 | 6 |
| Public + Versal-9B examples | 49 | **70** | 31 | 39 | 95 | 27 | 6 |
| Public + Versal-16B examples | 49 | **74** | 36 | 38 | 96 | 30 | 5 |

Both phases used LitchiCore for this comparison. Each row covers 100 starts. A clean landing counts once the item settles upright with no tip, drop or bead loss. A verified transfer also requires a deliberate release, withdrawal and no further finger contact. Gained and lost count the starts that changed verdict. The five controllers share the same hand and sensing code. Model names identify archived training examples. **No live Astra or large VLA ran in Phase 9 or 10.**

## What did Public Skills learn?

We programmed the robot to track the object, choose a grip point, lift, carry, set down and withdraw. **Public Skills** adds 24 numbers fitted from 301 public demonstrations. They help the hand decide when to wait before closing, how fast to carry and when to start lowering. The robot still works out where to reach from the camera.

The programmed controller verified **72/100** transfers. With those learned settings it verified **75/100** on the same starts. A separate test changed only the programmed cup grip and went from **5/20 to 18/20**. [See what we trained, what we hardcoded and why 95 clean landings counted as 75 verified transfers](cafe/ten/PUBLIC_SKILLS.md).

**What to keep.** Use the measured rim height for these cups. Check release separately from pickup. The 23 mm offset depends on this gripper. The water test followed recorded paths and cannot establish real spill safety. [Read the phase-by-phase lessons](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/README.md#what-we-learned-through-phase-10) · [Download all phase scores](https://huggingface.co/kakusanjain/robot-manipulation-bench/resolve/main/ten/results/phases.csv) · [Liquid controls](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/water/README.md)

## Earlier results by phase and model

[![Clean landings on the same six starts in Phases 1–8 and verified releases on 100 new Phase 9 scenes](cafe/charts/phase-by-model.png)](cafe/charts/README.md)

[All configurations and the Phase 8 test](cafe/charts/README.md) · [Full-size graph](cafe/charts/phase-by-model.png) · [Download the numbers](cafe/charts/results.csv)

## Phase 9 · Original Mac results

**Keep the frozen controller for this task.** The Phase 8 local controller completed **57 of 100** new moving-object transfers with a verified release. Learning from 301 public demonstrations gave **47 of 100**. The strongest learned variant, **Public + π0.5 examples**, completed **50 of 100**.

| Local controller | Bottles / 50 | Cups / 50 | Lifted / 100 | Clean / 100 | Verified / 100 |
|---|---:|---:|---:|---:|---:|
| Frozen Phase 8 controller | 19 | 38 | 100 | 70 | **57** |
| Public skills | 14 | 33 | 100 | 66 | **47** |
| Public + π0.5 examples | 14 | 36 | 100 | 67 | **50** |
| Public + Versal-9B examples | 10 | 36 | 100 | 68 | **46** |
| Public + Versal-16B examples | 14 | 35 | 100 | 66 | **49** |

Every Phase 9 row is a small local program with camera feedback. Model names identify whose past demonstrations were used. The three large VLAs and GPT Astra did not run during these trials. No VLA weights were updated.

A **clean landing** means the item settled upright on the destination table without a drop, tip or lost contents. A **verified release** also requires the hand to open deliberately, clear the item and stay clear through the recording. The cup contains 28 movable beads to approximate spills.

The same 100 scenes were attempted once per controller. A separate 18-scene repeat brings the total to 590 scored simulations. All Phase 9 fits and trials ran on a 16 GB Mac with **$0 in cloud compute**. The results describe simulation only.

[![Matched simulation views showing a controlled release and an unverified landing](cafe/nine/results/preview.jpg)](cafe/nine/results/replay.mp4)

## Verify the results

In a checkout of this repository with Python 3.12 and Make, run the following. No GPU, API key or dataset download is needed to check the recorded results.

```bash
make -C cafe/nine check
```

To run the simulated arm, use a machine with a graphics context and [uv](https://docs.astral.sh/uv/). Setup downloads dependencies. The included skills let you skip training.

```bash
make -C cafe/nine setup
make -C cafe/nine smoke
make -C cafe/nine run WORKERS=2
```

[Reproduction instructions](cafe/nine/REPRODUCE.md) · [Training and scoring protocol](cafe/nine/METHODS.md) · [Data dictionary](cafe/nine/results/README.md) · [Input hashes](cafe/nine/results/freeze.json)

## Where to find things

| Need | Start here |
|---|---|
| Moving-table implementation | [Fixtures](cafe/nine/fixtures.py) · [Trial runner](cafe/nine/run.py) · [Scoring audit](cafe/nine/audit.py) |
| Training | [Pinned data](cafe/nine/sources.csv) · [Fitter](cafe/nine/fit.py) · [Learned profiles](cafe/nine/results/weights.json) |
| Measurements | [All trials](cafe/nine/results/trials.csv) · [Summary](cafe/nine/results/summary.csv) · [Matched gains and losses](cafe/nine/results/paired.csv) |
| Learning material | [Public field guide](https://github.com/kaku-san/robot-manipulation-bench-guide) · [First bowl experiment](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/bowl-lab.md) |
| Earlier work | [Café source map](cafe/README.md) · [Bowl handbook](HANDBOOK.md) · [Historical setup](HISTORY.md#run-it-yourself) |
| Another robot | [Reuse the experiment design](CONTRIBUTING.md) · [Citation](CITATION.cff) |

## Read the project from start to finish

| Stage | What we tried | What it taught us |
|---|---|---|
| Bowl and stationary café | Copy recorded demonstrations, then try new positions | Familiar scenes can make a narrow skill look general. |
| Moving objects | Let the table keep moving while a model decides | Timely corrections matter. Tracking increased two-finger contact from 4/18 to 18/18. |
| Phases 1–4 | Retry failed attempts, check the lift, detect slips and test grip force | A grip can fail during the pause or while crossing the gap. |
| Phases 5–6 | Measure release and vary hidden weight | A robot can land an object cleanly and still knock it afterward. |
| Phase 7 | Compare live instructions with a preset command | The script completed 34/72 clean transfers, versus 30/72 with Astra. |
| Phase 8 | Adjust the final movement layer of three VLAs | Versal-9B lifted more objects after training, yet verified transfers stayed at 2/6 without Astra on new starts. |
| Phase 9 | Learn local skills from public data and past runs | Judge the entire transfer on matched unseen starts. |

[Phase 8 model results](cafe/eight/README.md) · [Phase 9 results and limitations](cafe/nine/README.md) · [Full experiment history](HISTORY.md)

## Data and scope

[Pick Robosuite](https://huggingface.co/datasets/Rakeshdharan56/pick_robosuite) and [LIBERO-Dynamic](https://huggingface.co/datasets/rsj2003/libero-dynamic-strict-nonbenchmark-1800) provided public demonstrations. This is a custom café simulation with its own rules. Scores are not official LIBERO results. See the [research archive](https://huggingface.co/kakusanjain/robot-manipulation-bench) for recordings and earlier model comparisons.
