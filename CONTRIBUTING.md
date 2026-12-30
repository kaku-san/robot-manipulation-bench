# Extending the benchmark

This repository preserves a completed simulated café experiment. Keep the reference scenes, controllers, training split, public hashes and results immutable. Add a new study for a different robot.

## A new robot in six steps

1. **Specify the body.** Record the exact robot description, finger geometry, joint limits, camera calibration, control rate, frame conventions and actuator units. Add a neutral-pose test before training.
2. **Define observations and actions.** Keep object truth and scoring private to the evaluator. Confirm that a positive finger command actually closes the new gripper. Check one hand translation and one rotation in isolation.
3. **Demonstrate feasibility.** Use a scripted check with physical contacts to verify reach, stable grasp, safe support and release. Keep privileged checks out of learned-policy scores.
4. **Freeze the task.** Register a seed, disjoint training and evaluation cases, timing policy, exclusions, resource budget and a primary score. Specify the contact rule for this tool. The two-finger condition used here will need replacing for suction or dexterous hands.
5. **Change one thing.** Preserve the original controller as the comparator. Use identical fixtures and allow the same sensor feedback. Record per-trial outcomes, source revisions, action hashes and latency.
6. **Publish enough to check.** Include failures, matched gains and losses, sample counts, limitations and a local audit. State which models actually executed and which supplied recordings. Keep downloads, keys, tokens and private checkpoints out of Git.

## What transfers

The [audit design](cafe/nine/audit.py), [training ledger](cafe/nine/results/episodes.csv) and [paired report](cafe/nine/results/paired.csv) illustrate a reusable process. Panda-specific commands, object geometry, centimeter thresholds and grip effort are specific to this experiment. Recalibrate those for any new robot. This simulation does not qualify a controller for hardware operation.

Run `make -C cafe/nine check` before submitting changes. Put new authoring code and outputs in separate versioned directories. Avoid commands that start remote compute as part of testing.
