# Why the hand missed

The moving experiment has [78 recorded attempts](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/979eb8e58c7b3f5efbbb2ae59145788e75b86d04/moving/results). This analysis covers all 60 VLA attempts and the six direct Astra attempts. The other 12 used fixed or specialized routines. The original benchmark is unchanged.

## Read the evidence

- **original.csv** comes directly from the recorded traces at 20 control steps per second. A positive seventh command requests closing. Distances are horizontal, from the center of the hand to the center of the object base. Both the last sample before the first close request and the first sample after it are included. The object can tip and its base can move. This distance cannot measure force, grasp quality or contact on its own.
- **handoffs.csv** gives one paired diagnostic per Versal trial. We took the second plan, which replaces the first. At capture and application, the hand had moved a median 191 mm in three dimensions. The first move of the replacement plan pointed toward the earlier hand position. After half a second all 48 were closer to that old hand position. In 43 the horizontal distance to the item increased by more than 10 mm. Our control loop always started a new sequence at its first sample, even if it took 40 control ticks to arrive.
- **replay.csv** separates the unmodified local replay from a simulated delay in finger closure. Empty fields mean a condition never occurred. Step numbers start at one. These simulations play back recorded arm commands, so there is no fresh policy response after we change the situation. Each run stops at the end of its original recording or on a terminal event. Six direct Astra replays are extra checks outside the 60 pairs.

A through M are benchmark controller IDs. B is direct Astra. C and D are π0.5, E and F are stock 9B, G and H are tuned 9B, I and J are 16B, and L and M are 4B. Each pair lists the solo VLA first. The suffix B0 to B2 identifies bottles. C0 to C2 identifies cups. Only 27 of the 30 supervisor assignments received a command.

## What the tests change

The short hold test in handoff.py looks only at hand movement, age of the prediction and the first direction command. When the prediction is at least 10 control steps old, the hand has moved more than 50 mm and the command points within 60 degrees of the old hand direction, we set arm motion and wrist rotation commands to zero for 10 steps. The finger commands run on schedule. This triggered on all 48 first replacements. It reduced the median horizontal gap at the end of that window from 131 to 64 mm relative to the paired local baseline. The hold improved the gap in 43 and worsened it in five. That is a short alignment test. It does not establish a transfer success rate. No proposal is made to repeatedly hold the arm and starve the robot of commands.

The finger test in probe.py delays new closing requests until the gripper center is within 30 mm horizontally and between the base and the original upright top height. It reads privileged simulator state. Once the condition is met, the recorded close continues until the next opening. Only 24 runs reached a close command under the rule. This condition produced zero placements, as did its local control. It is one diagnostic threshold, not a recommended operating setting.

The contact replays can diverge across machines. On the short test, all 48 unmodified gaps at the comparison time were within 3 mm of their original values. In long replays, 58/60 unmodified VLA attempts deviated by over 1 mm on at least one coordinate at some point. Local unmodified VLA replays counted 17 lifts, while the original logs counted 21. Use the original data for benchmark scores. Both rules were chosen after looking at these trials, so evaluate them again on unseen starts.

## The 16B input correction

The pinned [Versal instructions](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md#L68-L71) specify a fixed reference image for each subtask. The 16B [loader](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/inference/loader.py#L54-L60) reads `current_image_vae` and [defaults to the current view](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/inference/loader.py#L760-L763) if absent. The old wrapper sent the initial view in `vit_0` for every variant. The corrected wrapper uses the proper reference field for 16B and leaves 4B and 9B unchanged. This matters once the camera frames differ. The regression test captures the arguments at the model boundary. The old 16B test failed and the corrected version passed. No corrected model was executed.

## Reproduce

The scripts use the café directory of the local lab or [the published experiment snapshot](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/979eb8e58c7b3f5efbbb2ae59145788e75b86d04). Use Python 3.12 with the simulator dependencies in benchmark/setup.py, including MuJoCo 3.3.2 and robosuite 1.4.0. Run from the directory containing cafe.py, with these files in moving/diagnosis. The supplied CSVs let audit.py run without new physics simulation. The first two commands regenerate the replay CSVs locally. They do not use a network or an inference service.

```sh
PYTHONPATH=. python -B moving/diagnosis/probe.py
PYTHONPATH=. python -B moving/diagnosis/handoff.py
PYTHONPATH=. python -B moving/diagnosis/audit.py
```

The current worker already has the 16B correction. Run `python -B -m unittest moving.test_reference` from the directory containing cafe.py. For the original scores use the archived run linked above. The new [tracking study](../../tracking/README.md) starts a separate comparison with the correction in every 16B condition.
