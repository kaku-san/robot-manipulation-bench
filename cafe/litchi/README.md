# Phase 9 on LitchiCore

Can the five frozen café controllers still transfer an object when the physics backend changes? This is a replication of the Phase 9 evaluation. We keep the previous fits, benchmark scenes and scoring. No inference calls to the three large models or Astra are part of this experiment.

## What runs where

- The original [Phase 9 program](../nine/run.py) constructs each scene in robosuite, resets it and settles it for 16 control steps using CPU MuJoCo. The scoring clock starts after settling.
- [The adapter](runner.py) replaces the moving table's step method for the scored interval. It sets the same carriage motion, calls LitchiSim kinematics, computes the arm and finger commands and calls LitchiSim's Newton GPU step at 500 Hz. The policy acts at 20 Hz and receives a new rendered RGB and depth observation at 10 Hz.
- The [LitchiCore host interface](https://github.com/Litchi-AI/LitchiCore/blob/52175204082ba8277c6255a8994bf5ca43c74218/LitchiSim/src/litchisim/engine/backend/host_mjcf.py) runs Newton's SolverMuJoCo via MuJoCo Warp. The experiment uses its rigid contact backend. The cup contains the original 28 beads. Neither liquid slosh nor changes to bottle contents are measured.
- The archived Mac study used MuJoCo 3.3.2 and projected Gauss–Seidel contacts. The GPU backend uses MuJoCo 4.1.0 and its Newton contact solver because Warp rejects projected Gauss–Seidel. The platform, renderer and numerical operations can also affect the outcome. A difference in success rate cannot be credited to one change in isolation.
- All 100 test scenes have previously been used in Phase 9. Each of the five controllers gets all 50 bottles and 50 cups. The other 18 scenes are repeat checks. The two GPU development scenes use the first bottle and cup of the test set. Pilot attempts are excluded, and the scored runs repeat them under the same controller rules as the other scenes.

## Protocol

Use [the original trained parameters](../nine/results/weights.json). The frozen controller is called local. The public skills controller uses demonstrations. The three student controllers mix in examples from earlier complete systems, including local corrections. Some variants use identical bottle parameters because they have no additional bottle examples. Separate GPU executions may differ at the numerical level.

A clean transfer counts if the item is released and settles upright in the destination by 20 simulated seconds, without tipping, falling below the table or losing beads. A verified transfer also requires a deliberate release, withdrawal and no further hand contact through the recording. The [comparison](compare.py) matches runs by scene and controller. It reports gains and losses on the same scenes, validates the event sequence and checks that all controllers on the GPU start each scene with identical camera and state fingerprints. We make no assumption of identical pixels or initial floating-point states between Mac and GPU.

## Reproduce

In a clean, disposable Linux GPU environment, use the benchmark source directory containing cafe.py. Use Python 3.12 and check out LitchiCore at 52175204082ba8277c6255a8994bf5ca43c74218. Put its LitchiSim/src directory on PYTHONPATH. Mount a fresh writable output directory at /records. The worker installs packages inside its container and patches only the installed robosuite binding for the newer MuJoCo API. The original benchmark files stay unchanged.

Run the probe with `bash litchi/worker.sh probe`. The scored workers each use `bash litchi/worker.sh batch scored` followed by block numbers in [the plan](plan.py). Four workers take block numbers starting at 0, 1, 2 and 3 respectively in increments of four, up to and including 58. Each block contains two scenes and all five controllers. Use a fresh output path for a new study. Save the original per-trial records even if a block fails a check.

For offline analysis, put the complete scored block files in a separate directory with names 00.json to 58.json, removing the scored- prefix. Run `python -m litchi.compare BLOCK_DIRECTORY OUTPUT_DIRECTORY` from the benchmark source directory. The script can also audit interim complete blocks. Only a full set gives the 590-attempt result.
