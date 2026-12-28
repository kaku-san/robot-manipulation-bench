# Teaching Versal-9B to put a bowl on a plate

[Follow-up experiment](SUPERVISION.md) — GPT-6.3 Astra reviewed camera images and supervised the fingers during a local replay. The report also covers two new training options.

**The bowl got closer to the plate in all three trials. The score stayed at 0/3.** Both versions of Versal ran out of time at 220 steps on each start. Kratik's published Inkling commands succeeded on the same three starts. We ran both Versal models on live simulator observations and replayed Kratik's saved commands. All nine replays matched their recorded outcomes and stopping steps.

[Watch the 39-second replay](../results/tuned-comparison.mp4) · [Original benchmark](README.md) · [Training record](../results/tuned-fit.json) · [New trials](../results/tuned-pilot.json) · [Saved commands](../results/tuned-actions.json) · [Replay measurements](../results/tuned-replay.json)

## What did the robot learn?

Each pair below shows **original → fine-tuned Versal-9B**. Rise measures how far the bowl went up from its starting height. Gap measures the horizontal distance between the bowl and plate centers. The highest point and the closest approach can occur at different times. LIBERO awards success only when its placement rule is satisfied.

| Trial | Highest rise | Smallest gap | Gap at timeout | Inkling replay |
|---|---:|---:|---:|---|
| 0 | 8.43 → 9.61 cm | 10.57 → 4.74 cm | 10.73 → 5.56 cm | Placed at step 76 |
| 1 | 0.32 → 8.90 cm | 12.56 → 8.60 cm | 13.59 → 8.78 cm | Placed at step 74 |
| 2 | 1.15 → 2.39 cm | 15.97 → 11.65 cm | 15.97 → 12.04 cm | Placed at step 78 |

**Pause at 11 seconds in the video.** In trial 0 the fine-tuned model on the right has brought the bowl much closer. At its closest point, step 201, the bowl was still 4.94 cm above its starting height. The hand was commanding the fingers to open, yet both finger links still touched the bowl. In trials 1 and 2, at the closest point, the bowl touched both the table and the plate. Touching an edge can leave the bowl off the plate. A contact reading alone cannot prove a secure grasp or explain why the hand missed.

**Why the training score improved.** We gave the model recorded scenes and measured its error on the movement prediction exercise described below. On four demonstrations set aside for validation, that error fell from 0.08677 to 0.05411, a 37.6% drop. In a live run every imperfect movement changes the next camera view. The robot has to handle that new view, carry the bowl to the right spot and leave it there. The three trial results measure that whole sequence.

## What it cost

The [Hugging Face job](https://huggingface.co/jobs/kakusanjain/6b2ff8dcb24e6835cb6cf50a) used one RTX PRO 6000 for 19 min 17 s of reported running time. **The credit balance fell by $0.96** for setup, training, validation and the three trials together. The earlier baseline cost $0.41, bringing the two jobs to $1.37. Replaying recorded movements locally uses no paid GPU time.

Training and validation took 10 min 49 s, with 536 optimizer updates and a peak allocation of about 50 GiB. Pass eight produced the selected adapter. The three evaluations took 84.58, 66.17 and 65.65 seconds of wall time. Across 84 requests, the median response took 2.03 seconds, including communication. The simulator waited while the model worked. The video plays at 20 simulated steps per second.

## What to test next

Keep the saved adapter fixed and compare four versus eight moves per camera update. Record when the fingers touch the bowl, when they open and whether the bowl is safely on the plate at that point. More frequent feedback costs more model calls and could help or interrupt a grasp. This is an untested hypothesis. Reserve fresh starts for checking whether any improvement holds up.

## What changed

The original model chose hand targets from images and a sentence. Now we show it what a demonstrator actually commanded from those views. A small set of new weights can adjust the predicted movements. The original weights, simulator, scoring rule and three starting scenes stay fixed.

| | Kratik's Inkling-MuJoCo | Our Versal-9B experiment |
|---|---|---|
| Starting model | Inkling 2 Mini | Released Versal-9B |
| What learns | Rank-16 LoRA adapter on the model that writes actions as text | Rank-16 LoRA updates in the last four action layers and final movement projection |
| Examples | 1,604 training demonstrations across 40 tasks | The 41 bowl demonstrations in that same training split |
| What is predicted | Eight movements written as numbers | 50 hand targets, with position, orientation and finger opening |
| When the model looks again | Published C1 run combines predictions from overlapping calls every two steps | Every eight simulator steps, identical to our original Versal run |
| How we check it | Replay the author's saved commands and compare the stopping step | Run the model on new camera views at each update, save its commands and independently replay them |

The direct comparison is **original versus adapted Versal**. Inkling is a useful reference. The training scope, robot inputs, model and way of generating movements differ. None of these systems uses Astra or an external planner for this experiment.

## One training example

1. Take the initial scene, the current scene and the camera on the wrist. Include the goal and the current hand pose. The simulator calibration supplies the geometry of the two cameras.
2. A demonstration gives the controller seven numbers per step. Six move or rotate the hand relative to its current pose. The seventh opens or closes the fingers. The [conversion code](finetune_data.py) reconstructs the desired hand pose and expresses it in the coordinate systems Versal expects. The adapter uses the pretrained action statistics.
3. Use up to 50 successive targets. Ignore the absent left arm and positions beyond the end of that demonstration. Take a new training example every eight recorded steps. Each target sequence still contains consecutive movements.
4. Versal normally turns noise into movement predictions. During training we mix a known movement with noise and measure how well the model predicts the direction between them. This is called **flow matching**. The [training code](flow.py) uses the same image and language processing as the inference engine.
5. Update only the 344,672 numbers in the [adapter](adapter.py). The two small matrices added to each of five projections learn a correction. The full base model stays fixed. The adapter needs that base model to run.

## How the test stays separate

The [published split](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/blob/26348aa682bbb4405d0c9ea7b0a214d162774ceb/splits/episodes.csv) assigns 4,109 frame pairs to training and 378 to validation for this instruction. We sampled 531 training windows from 41 demonstrations and 49 validation windows from four other demonstrations. We never use the published evaluation commands for gradient updates. We use them for a separate simulator check and reference replay.

The [training loop](fit.py) allows up to eight passes, combines eight examples per update and occasionally drops the text instruction during training. It checks the same validation windows and noise samples each pass, selecting the trained checkpoint with the lowest validation error. Training can stop early after two checks without improvement or to preserve evaluation time. The worker reloads the saved adapter in a separate process before testing. A lower training or validation loss alone does not establish better placement.

The three official scenes were already used for the original pilot. They let us compare the two settings on the same problem. They cannot establish generalization. The other 47 official starts are available for a later test after the configuration is fixed. The source data labels its recordings at 10 Hz. We preserve their command order and keep the pilot's 20 Hz simulator control rate. This leaves timing as one possible source of error.

## Code and references

- [Kratik's methodology](https://huggingface.co/kratikl/Inkling-MuJoCo/blob/main/METHODOLOGY.md) describes his free Tinker variant, text targets, LoRA and C1. That training charge does not carry over to rented GPUs.
- [Physical Intelligence LIBERO data](https://huggingface.co/datasets/physical-intelligence/libero/tree/a4336d589d589045d1c56423ffdf3b88a0e19b1f) provides the images, robot measurements and actions.
- [LatentVerse's post-training guide](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md#5-custom-dataset-preparation--post-training) describes the vendor's approach. This single-GPU adapter and LIBERO conversion are our own implementation.
- [Hugging Face Jobs pricing](https://huggingface.co/docs/hub/en/jobs-pricing) lists the per-minute billing rules. We chose one RTX PRO 6000 at $2.75/hour and a 105-minute timeout. Setup, model loading, training, validation and all three trials share one allocation.

For a free preview run ` .venv/bin/python -m benchmark.pilot --finetune ` in the lab directory. Adding `--submit` starts a new paid job. No new job is needed to replay the existing results. The training job returns the small adapter through its logs, so anyone with job log access can recover it. The raw logs and trained weights stay outside Git.

## Repeat the checks

From the lab root, with the [original benchmark environment](README.md#repeat-the-free-checks) installed, the following commands work without a rented GPU. The first line needs the original job log. Skip it if you already have the three result files in Git.

```sh
.venv/bin/python -m benchmark.collect_tuned runs/versal/finetune-cloud.log
.vendor/benchmark-venv/bin/python -m benchmark.replay --tuned --movie
```

The collector requires a matching checksum for the adapter extracted from the log, the chosen training checkpoint, the model worker and the final report. It verifies every action block and pairs each result by its official trial number. The replay uses all nine saved sequences of movements, with no model running. FFmpeg is required for the movie. The distance displayed is horizontal center-to-center distance, independent of bowl height.

### Load this adapter for a new evaluation

Keep `runs/versal/trained/adapter.safetensors` alongside the local lab. To recreate the file on another machine, recover it from the job log first. The weights alone cannot run a robot. Use the same base checkpoint, code revision and calibrated worker. For example, on a separately provisioned NVIDIA host after the base environment and model download, run the following with a fresh label.

```sh
.vendor/benchmark-venv/bin/python -m benchmark.bowl versal9b \
  --worker-python .vendor/port-venv/bin/python --device cuda:0 \
  --adapter runs/versal/trained/adapter.safetensors \
  --trials 0 1 2 --label tuned-check
```

This command runs live inference. A paid host bills for that time. The [training source](https://github.com/kaku-san/robot-manipulation-bench/tree/121d6e517c5d226c88df2df3e26d7dd23daa3e9a/benchmark) pins the single-GPU job configuration. See [LatentVerse's terms](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/LICENSE) for the upstream release.
