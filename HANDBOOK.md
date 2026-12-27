# Eleven ways to investigate a missed grasp

[Follow the hand before it closes](benchmark/APPROACH.md). In the latest Versal trials, the slow approach was visible before the first grip command. The experiment connects model predictions, movement control, training labels and simulator feedback.

Start with the [bowl video](results/bowl.mp4). Follow the black bowl between the plate and the small dish. Watch the wrist camera in the individual runs to see when the fingers close. If the hand closes empty, at least three things could explain it. The camera might give a misleading view. The robot might reach the wrong place. Or it could close at the wrong moment.

The [coffee video](results/desk.mp4) uses a simpler MuJoCo scene where we can change one thing at a time. Its blue paddle has two motorized axes. The script can read the exact simulated positions. This gives us a way to isolate problems with the hardware, control and planning before adding a learned model.

## Follow the handbook

| Layer | What to change | What happened here |
|---|---|---|
| 1 · End effector | Make the paddle 44 mm wide instead of 24 mm, keeping its mass fixed. | It hit the cup on a route that worked for the narrow paddle. Two of three layouts passed. |
| 2 · Actuation | Limit each paddle motor to 0.30 N of force. | The same plan passed zero layouts. An instruction alone cannot supply more force. |
| 3 · Power | Give the system a measured energy budget. Track jobs per charge and heat over time. | Untested. These simulations have no battery or thermal model. Simulated force limits cannot tell us battery life. |
| 4 · Control | Send position targets every 200 ms instead of every 2 ms, keeping the physics rate fixed. | All three still passed. Compare final cube positions in the CSV to see changes hidden by pass/fail. |
| 5 · Motion planning | Push straight once lined up, even if the cup is in the way. | The cube reached the target three times. One run broke the cup rule. |
| 6 · Perception | Introduce a 4 cm position error. Separately, replace the wrist image with the same training image on each frame. | The simulated error cost all three desk trials. In the bowl recordings, the numeric model fell from 149 to 90 correct grip decisions out of 160 with the fixed wrist view. |
| 7 · Models | Compare an unmodified vision-language model, a text adapter and a direct numeric predictor. | They matched 70, 102 and 149 of 160 recorded grip commands. Only the numeric predictor outputs a complete movement in this experiment. |
| 8 · Data | Split whole demonstrations. Scramble the camera pairs against the labels. | The numeric predictor fell to 77/160. A rule given the fraction of the recording already elapsed got 144/160. Timing alone is a powerful shortcut. |
| 9 · Compute | Measure elapsed time for identical control steps on the same machine. | The [live logs](results/rollouts.json) include step counts and elapsed seconds. They include rendering, encoding video and simulator work. A separate inference timing test would be needed to pick a GPU. |
| 10 · Simulation | Change only the desk contact setting, lowering the sliding friction coefficient from 0.52 to 0.05. | All three pushes overshot. LIBERO uses its own separate physics environment. |
| 11 · Evaluation | Count target placement, forbidden contacts and peak cup motion separately. Then test the whole bowl task. | Matching a grip command and placing a bowl are different tests. Each needs its own score. |

[Inspect all 21 desk trials](results/layers.csv) · [Open the bowl results](results/bowl.json) · [Watch the comparison](results/bowl.mp4)

## What a fair model comparison looks like

Start with one scene, one camera arrangement, one controller, one action convention, the same initial states and the same timeout. Keep the score hidden from the model. Repeat each starting layout for each candidate. Log failed attempts as well as successful ones. Vary only the part you are investigating.

| Question | Example test | What to measure |
|---|---|---|
| Can a VLM see the right object? | Show the same tabletop and switch between the bowl near the plate and the bowl near the stove. | Correct object selected on held-out images. A policy that only names an object still needs an executor. |
| Can a VLA carry out the instruction? | In one compatible environment ask it to put the chosen bowl on the plate. | Successful placements, wrong objects, contacts, time and recovery attempts. |
| Does an external supervisor help? | Run the same executor with a fixed instruction and with a supervisor allowed to revise it after a failed grasp. Give both the same time budget. | Extra completed tasks, added latency, extra calls and changes to a previously correct choice. |
| Does a world model improve a decision? | Save one simulated state. Predict what happens for a straight push and a detour, then reset and execute both. | Predicted vs observed contact and final position. Compare against a simple straight-line collision check. |
| Does a world-action model help? | Run a model that learns future observations and actions. Compare it with a matched action-only version when available. | Whole-task outcomes and prediction errors separately. If training data, size or compute change too, the test cannot isolate the effect of future prediction. |

The [Versal-9B pilot](benchmark/README.md) tested the VLA question on three official starts. The [live supervision test](benchmark/LIVE.md) used GPT-6.3 Astra on those same starts. The simulator computes the physical outcome and LIBERO checks the goal. Claude and a learned world model remain untested here.

### Reading the first Versal trial

Pause the [paired replay](results/versal-vs-inkling.mp4) at 8.5 seconds. The robot on the right has raised the correct bowl by 8.43 cm, yet the plate is still far away. Trace those movements through the stack.

1. **Cameras and model, layers 6–7.** Versal receives the goal, camera views and hand state. It predicts 50 future hand targets. Our code follows the first eight before asking again.
2. **Control and hardware, layers 4 and 1.** The adapter turns each target into a small position change, a rotation and a command to open or close the fingers. The simulated arm tries to follow it. A close command cannot tell you whether a bowl is between the fingers.
3. **Simulation and scoring, layers 10–11.** MuJoCo updates the bowl's position. LIBERO checks whether it is on the plate. On this start, Versal never brought the two centers closer than 10.57 cm horizontally. The partial lift earned no placement.
4. **Training data, layer 8.** Kratik trained Inkling on LIBERO demonstrations. Our first Versal test used the released model. Then we changed only the weights of a small add-on and repeated the same three starts.

### Did learning from demonstrations solve the task?

Watch the [three-way replay](results/tuned-comparison.mp4) around 11 seconds. The trained version on the right brought the bowl within 4.74 cm of the plate center horizontally, compared with 10.57 cm in the middle. The bowl was still above the table. At timeout the simulator still recorded both fingers touching it, even though the model had told the gripper to open.

That sequence connects three layers. Layer 7 chose a movement. Layer 10 determined what the objects actually did. Layer 11 checked the final placement. The [fine-tuning experiment](benchmark/TUNING.md) reduced prediction error by 37.6% on four separate demonstrations, but the robot still completed zero of three placements. When judging a robot, ask which of those outcomes a reported score measures.

### What did a live supervisor change?

[Pause the replay around 12 seconds](results/paired/comparison.mp4). On the right, Astra has asked the robot to carry the bowl over the plate and keep its fingers closed. Versal chooses the hand movements. The controller moves the joints. The bowl rises 11.29 cm, yet its center remains 11.52 cm away from the plate center horizontally. The instruction makes sense and the grasp holds, but the placement still fails. [Read all five decisions and the matched results](benchmark/LIVE.md).

## Existing simulation tasks worth trying

The [VersalScope task catalog](https://github.com/LatentVerseTech/VersalScope/tree/f2fa3c882910900fd9763fee6685ed770fddd55a/suites/versalscope) already has the following tasks. Use `python versal.py tasks --task NAME` to inspect the exact ARX instructions and trial IDs after setup.

| Scene | Beginner challenge | Why it is useful |
|---|---|---|
| `press_by_number` | Tap one specific button once. | Compare identification with contact and release. Count unwanted presses. |
| `organize_table` | Slide a keyboard onto its marking without lifting it. | A correct final position can still break the rule about how to move it. |
| `play_tic_tac_toe` | Put the leftmost O in the center square. | Score selecting the piece separately from placing it. |
| `make_toast` | Return a bread slice upright to the empty end slot. | A good grasp still needs the correct orientation. |
| `sweep_blocks` | Guide a pink cube into a dustpan with a broom. | Test an indirect action. The hand must move the tool, which then moves the cube. |

For a first cross-model test I would pick the button. It is easy to see whether the wrong button was selected, the press missed or the gripper pressed twice. Use the same saved scene and change only the requested button. Keep a separate test for recovery after an error.
