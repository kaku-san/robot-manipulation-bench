# Can the contents leave the cup?

[Watch C10 at 112 mL](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/water/water-trial-020-local-regular.mp4) · [Watch the same path with a high fill](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/water/water-trial-020-local-high.mp4) · [All recordings](../VIDEOS.md#water) · [Data](../results/water.csv)

The arm carried a cup of 28 beads during scoring. Afterward we took the measured position and rotation of the cup and moved a virtual open container along that same path. LitchiCore's smoothed particle hydrodynamics (SPH) kernels calculate how particles of water push each other as the walls move. The right-hand plot is a side projection of those particles centered on the cup. The left-hand image is the original arm recording. The fluid cannot change the recorded motion, grip or sensor readings.

## What happened

The initial settings leaked before a stationary test began. We discarded them. We halved the time step, increased the viscosity coefficient and matched the particle count to the requested fill volume instead of rounding to whole layers. At 112 mL the stationary control lost 0 of 1,750 particles. The deliberate 110° pour lost 1,740 of 1,750. These controls check direction and basic stability. They do not calibrate the amount spilled against real coffee.

| Cup | Phase 10, 112 mL | High fill | Stationary loss at high fill | Phase 9 replay loss at high fill | Phase 10 loss at high fill |
|---|---:|---:|---:|---:|---:|
| C09 | 0 | 257.68 mL | 0 | 0 | 0 |
| C10 | 0 | 246.10 mL | 0 | 0 | 2 particles |
| C11 | 0 | 252.48 mL | 1 before motion | Excluded | Excluded |
| C12 | 0 | 214.66 mL | 0 | 1 particle | 1 particle |

None of the eight recorded paths lost fluid at 112 mL. Some earlier paths never picked up the cup, so zero loss alone says little. At nominal 90% fill, the C10 difference amounts to about 0.13 mL in the numerical model. The counts are too small to infer a meaningful physical difference. We excluded **all three high-fill C11 comparisons** because of the pre-motion loss in the still check and the original moving check. The rejected runs remain watchable. The worker initially stopped on this failure. We kept the same equations and saved the remaining runs with invalid cases flagged in the analysis.

## Reproduction

Start with the [pinned LitchiCore checkout](../CREDITS.md), the NPZ files from [poses](../poses) at the root of an empty /records mount and a disposable Python 3.12 GPU environment. In a scratch directory run kernels.py with the checkout path. It prepares a small importable subset of the original kernels and copies their license. Copy water.py and the benchmark's nine/results/fixtures.csv into that directory. Install NumPy 2.2.6, SciPy 1.15.3 and warp-lang 1.20.1.

```sh
python -Bu water.py
python -Bu water.py rest
```

The first command makes two controls and 16 path-and-fill combinations. The second makes four matched stationary checks. The simulation uses 4 mm nominal particle spacing, 50 microsecond integration, density 998 kg/m³ and a 400 ms settling interval. The coefficient 0.2 is a numerical viscosity setting. The interior approximates the 16-panel cup as a cylinder inset 4 mm from its nominal radius with a base 6 mm above the foot. The moving wall interpolates the measured 100 Hz poses. A particle counts as escaped the first time its center crosses the radial boundary at or above the rim. It is then removed from the flow. The files store cup-relative particle positions rounded to millimetres, with −999 for lost particles, and cumulative escape counts. The plotted view rounds positions but the scoring uses the simulation values.

After collecting the results, run `python -B -m ten.water.audit` and `python -B -m ten.water.view` from the benchmark directory. The audit retains the C11 exclusion from this experiment. The CPU rendering step uses SciPy, NumPy, Pillow and FFmpeg. This is a sensitivity check on recorded paths. A physical spill benchmark would require calibrated fluid properties, two-way forces, varied fills, repeated seeds and a reference experiment.
