# How did Public Skills get 75 out of 100?

Imagine trying to pick up a cup on a moving table. Your fingers are in the right place, but your hand is still sliding past the cup. Do you close now or wait a fraction of a second?

**Public Skills** is our name for a controller that uses recorded robot movements to help answer that question. We wrote the sequence of steps for the arm. We used 301 public demonstrations to set 24 numbers that adjust how the arm moves through those steps. No large model ran during the test.

## What we programmed and what came from examples

| Job | What we programmed | What we estimated from demonstrations |
|---|---|---|
| Find the object | Use the depth camera to track position and movement. Use the estimated height to choose the bottle or cup rule. | Nothing. The task has one item and two known types. |
| Choose where to grip | Aim below the estimated cup rim or around the bottle neck. Check alignment before closing. | Nothing. We chose the grip geometry. |
| Close the fingers | If the hand still moves too fast relative to the object, wait up to three control steps, or 150 milliseconds. Check contact and retry if needed. | A limit on relative movement for each object type. |
| Carry the object | Keep the object upright, steer toward the destination and limit acceleration. | Ten relative speed settings along the trip for each object type. |
| Set it down | Check the destination and wait until the hand is moving slowly enough sideways to begin lowering. | A limit on sideways movement for each object type. |
| Let go and withdraw | Control finger opening, move away and check for another touch. | Nothing. The learned lowering threshold does not open the gripper. |

We hardcoded the task and the rules. The code still had to calculate where to reach from the current camera view and adjust to the moving table. It received neither the exact starting coordinates from the simulator nor a saved route for each trial.

## What training meant here

We read hand positions and gripper commands from [Pick Robosuite](https://huggingface.co/datasets/Rakeshdharan56/pick_robosuite) (96 bottles) and [LIBERO-Dynamic](https://huggingface.co/datasets/rsj2003/libero-dynamic-strict-nonbenchmark-1800) (71 bottles and 134 mugs). We measured horizontal motion around closing and opening, and how speed changed along the carry. We took the median for each source and gave the two bottle sources equal weight. We did not train a neural network.

**One closing threshold + ten speed settings + one lowering threshold = 12 numbers per object type.** Two types give 24 fitted numbers. The tracking, grip, recovery and control code still does most of the work.

For example, if the hand moves 6 mm sideways relative to the cup in 100 milliseconds, that exceeds the fitted cup threshold of 5.36 mm. The controller can wait another 50 milliseconds before closing. During placement, a separate 3.38 mm threshold helps decide when to lower the cup. We chose the time windows and wrote the waiting rules.

[Training code](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/nine/fit.py) · [All 24 settings](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/nine/results/weights.json) · [How the arm uses them](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/nine/skills.py) · [Data sources and credits](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/CREDITS.md)

## Where the 75 came from

In the Phase 10 LitchiCore simulation, Public Skills lifted all 100 objects. **95 landed cleanly.** Of those, 15 had no recorded release command and 5 were touched again after the hand had cleared them. That left **75 verified transfers** across 39 of 50 bottles and 36 of 50 cups. We used moving beads to represent the contents of a cup. The separate fluid test did not affect this score.

[![Both bottles landed upright in this earlier demonstration. Only the right-hand trial had a verified release.](https://raw.githubusercontent.com/kaku-san/robot-manipulation-bench-guide/main/media/nine/preview.jpg)](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/nine.md)

*An earlier Phase 9 example illustrates the scoring rule. Both bottles landed upright. Only the right-hand attempt passed the release check.*

The programmed controller alone scored **72/100** on the same Phase 10 starts. The three additional successes are a small observed difference. Each setup ran once per scene. The comparison cannot tell us whether the fitted settings would win consistently.

## What made the bigger difference?

The old grip aimed at 60% of cup height. For a 95 mm cup, that meant 57 mm above the table. The revised rule aimed 23 mm below the rim, or 72 mm above the table. That 15 mm change gave the palm more room above the cup. The hand still had to get within 4 mm of its target before closing. We chose this rule and applied it to all five controllers.

[![At 6.8 seconds the old hand is still above the source table, while the revised hand has taken the cup across to the blue table.](https://raw.githubusercontent.com/kaku-san/robot-manipulation-bench-guide/main/media/ten/cover.jpg)](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/comparison.mp4)

*An example from the main set. The left side is a new replay of the previous rule. The right side is a scored Phase 10 recording.*

In a **separate test on 20 fresh cup positions**, the programmed controller alone improved from **5 to 18 verified transfers** after the grip change. That test isolates a different question from the 72 versus 75 comparison.

Earlier phases tested Astra and vision-language-action models (VLAs) on the robot. In Phases 9 and 10 the task was fixed, so our own code could decide each step. Public Skills used no archived Astra or VLA runs for its fit. The three other learned variants added examples from earlier systems. None of these scores measures a robot interpreting a new request or handling arbitrary objects.

[See the 100-scene comparison](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/README.md) · [Watch every attempt](https://github.com/kaku-san/robot-manipulation-bench-guide/blob/main/lessons/ten-videos.md) · [Check the 20 fresh positions](https://github.com/kaku-san/robot-manipulation-bench/blob/main/cafe/ten/results/holdout.csv)
