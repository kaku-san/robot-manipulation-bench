# Teaching Versal-9B to put a bowl on a plate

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

The [published split](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/blob/26348aa682bbb4405d0c9ea7b0a214d162774ceb/splits/episodes.csv) assigns 4,109 frame pairs to training and 378 to validation for this instruction. We use 531 training windows and 49 validation windows from four separate demonstrations. We never use the published evaluation commands for gradient updates. We use them for a separate simulator check and reference replay.

The [training loop](fit.py) allows up to eight passes, combines eight examples per update and occasionally drops the text instruction during training. It checks the same validation windows and noise samples each pass, selecting the trained checkpoint with the lowest validation error. Training can stop early after two checks without improvement or to preserve evaluation time. The worker reloads the saved adapter in a separate process before testing. A lower training or validation loss alone does not establish better placement.

The three official scenes were already used for the original pilot. They let us compare the two settings on the same problem. They cannot establish generalization. The other 47 official starts are available for a later test after the configuration is fixed. The source data labels its recordings at 10 Hz. We preserve their command order and keep the pilot's 20 Hz simulator control rate. This leaves timing as one possible source of error.

## Code and references

- [Kratik's methodology](https://huggingface.co/kratikl/Inkling-MuJoCo/blob/main/METHODOLOGY.md) describes his free Tinker variant, text targets, LoRA and C1. That training charge does not carry over to rented GPUs.
- [Physical Intelligence LIBERO data](https://huggingface.co/datasets/physical-intelligence/libero/tree/a4336d589d589045d1c56423ffdf3b88a0e19b1f) provides the images, robot measurements and actions.
- [LatentVerse's post-training guide](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md#5-custom-dataset-preparation--post-training) describes the vendor's approach. This single-GPU adapter and LIBERO conversion are our own implementation.
- [Hugging Face Jobs pricing](https://huggingface.co/docs/hub/en/jobs-pricing) lists the per-minute billing rules. We chose one RTX PRO 6000 at $2.75/hour and a 105-minute timeout. Setup, model loading, training, validation and all three trials share one allocation.

For a free preview run ` .venv/bin/python -m benchmark.pilot --finetune ` in the lab directory. Adding `--submit` starts a new paid job. No new job is needed to replay the existing results. The training job returns the small adapter through its logs, so anyone with job log access can recover it. The raw logs and trained weights stay outside Git.
