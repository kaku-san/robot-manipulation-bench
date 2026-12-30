# Reproducing Phase 10

## What changed

A camera and depth tracker estimate object height and location. On an estimated height of at most 110 mm, the earlier [shoulder setting](../carry/guard.py) put the center of the finger pads at 60% of that height above the table. The [new rule](film.py) uses the higher of the earlier target and the estimated rim minus 23 mm. For a 95 mm estimate that moves the target from 57 to 72 mm. The same 4 mm alignment check still controls whether the fingers may close. The bottle neck rule stays in place. Both rules use measured geometry. The controller receives no object ID, true pose, mass or outcome.

The new target was chosen after investigating [Phase 9 failures](../litchi/results/README.md) and checking six cups on a CPU. The 100-scene set is a **retest**. It contains development examples. A separate set of 20 fresh cups tests the same frozen change against the prior controller. The extra cases use seed 10102026 and the first 20 generated cup positions outside the old set. Both controllers start from the same state and RGB-D observation. We did not select these positions by outcome.

## Controllers and measurements

- **Local** uses the hand-designed tracker, feedback and grip rules. **Public skills** adds timing and speed rules fitted from public demonstrations. Three variants mix in archived examples from systems using π0.5, Versal-9B or Versal-16B. The [training details](../nine/METHODS.md) and [weights](../nine/results/weights.json) are unchanged. All five receive the Phase 10 geometry update. No model was retrained here.
- Each test runs one simulated Panda arm with either a capped bottle or an open cup containing 28 movable beads. The first table oscillates ±55 mm. The second stays fixed. Every controller gets 50 bottles and 50 cups. Eighteen earlier starts are repeated as diagnostics and excluded from that total.
- The episode ends after ten consecutive stable placement ticks, a drop or 400 control ticks (20 simulated seconds). Clean means stable placement on the destination, upright within 10°, with no drop, tip beyond 45° or bead loss. Verified also requires deliberate placement and release, confirmed clearance, and no further finger contact through the recording. A failed grasp counts even if nothing spills.
- The environment settles under CPU MuJoCo. During evaluation, LitchiSim advances Newton's SolverMuJoCo on NVIDIA T4 hardware using MuJoCo Warp. The GPU contact solver uses Newton iterations. The worker uses 500 physics ticks, 20 action updates and 10 camera readings per simulated second. This measures simulated task success. Wall time includes GPU setup and video encoding.
- Each MP4 contains the actual RGB observations plus a final image. Frames play at 10 fps. A held end frame in the comparison film means that trial finished. The accompanying NPZ stores an array named pose sampled at 100 Hz with time, x, y, z in metres and quaternion w, x, y, z. These object poses are for evaluation and fluid playback only.
- In the fresh cup test, the logger records tool height and estimated target before each action. A high step means a fine-alignment step with signed vertical error above 4 mm. Other alignment conditions can also block a close. The first wall tick is a finger contact with a cup wall. A rim tick is one within the top 4 mm of the wall, measured in cup coordinates. Blank means no such contact was observed. These events use the 500 Hz clock. [Step traces](results/height-traces.csv) use the 20 Hz action clock.
- The two GPU runs can differ even for unchanged settings. Release differences on bottles therefore serve as a repeatability check. Every matched scene was counted, including solver warnings. Results are descriptive and dependent across controllers. We do not pool their outcomes as independent samples.

## Reproduce on Linux

Use an isolated NVIDIA container with Python 3.12, a writable empty /records mount, the benchmark directory as the working directory, and LitchiCore revision [5217520](https://github.com/Litchi-AI/LitchiCore/tree/52175204082ba8277c6255a8994bf5ca43c74218). Set PYTHONPATH to its LitchiSim/src directory. The [worker](worker.sh) installs dependencies in the container, adapts the installed robosuite bindings and selects EGL when available. See [baseline environment](../litchi/README.md). Keep output directories separate from any previous study.

```sh
# Single worker equivalent of the four lanes. Blocks cover both items and all five arms.
bash ten/worker.sh batch scored $(seq 0 58)
# In a separate prepared worker, substitute ten.holdout for ten.runner on the final line.
python -Bu -m ten.holdout
```

The four original lanes start with block 0, 1, 2 or 3 and advance by four. The first four blocks also record the previous local policy on eight starts. Replays have their own filenames and never replace archived results. The fresh checks write prior and revised files. Both the main and independent workers save each trial before advancing. To repeat on a new backend, keep the source, cases and score fixed and report any differences in initial camera or state hashes.

## Audit without GPU credits

From the directory containing cafe.py with Python 3.12, NumPy, SciPy, Pillow and FFmpeg on PATH, use the following commands. The first checks all raw arm videos, motion tracks, initial conditions and release sequences. The remaining commands rebuild the graph, video catalog and viewing copy.

```sh
python -B -m ten.audit
python -B -m ten.overview
python -B -m ten.watch
python -B -m ten.catalog
```

For a new run, collect worker records using [collect.py](collect.py) with `python -B -m ten.collect /path/to/exported-records` in a disposable checkout. This replaces the local result tables. Keep the original Phase 9 GPU table in place. [Water](water/README.md) describes the separate fluids experiment and rejected controls. All methods are specific to this simulated environment.
