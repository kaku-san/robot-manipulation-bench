# Can Astra help Versal put the bowl on the plate?

This page covers the first test with recorded arm movements. The [follow-up with live Versal and Astra](LIVE.md) also allowed the arm to respond to new camera views.

**The gripper improved with a simple rule. Moving and lowering the bowl still needs work.** We gave GPT-6.3 Astra five chances to change how the fingers behaved. On these three starts its choices produced exactly the same 660 commands as a rule that keeps the fingers closed after the first close request. Neither approach placed the bowl.

## What Astra could change

[Versal’s original benchmark](TUNING.md) recorded seven numbers at each step. Six controlled where the hand moved and how it turned. The seventh controlled the fingers. For this test the six arm commands stayed fixed. The simulator recalculated contact and motion after every finger decision. Changing the fingers can change where the bowl goes even when the arm commands stay the same.

1. The simulator paused after steps 48, 88, 128, 168 and 208. A separate GPT-6.3 Astra session received a sheet showing all three trials, with the scene and wrist cameras eight steps apart, the finger opening and the last gripper command. It had no access to the scores, object coordinates, future actions or reference examples in the review input.
2. We relayed Astra’s JSON decisions through the [console](supervise.py). It could follow Versal, hold once Versal requested a grasp, close now or open now. Its phase description was logged. The simulator applied each decision until the next review or timeout. The simulation waited for the reviewer, so these are offline results.
3. LIBERO alone scored each attempt. An independent local replay of the saved decisions reproduced the exact camera images, commands, distances and outcomes. A separate run of the simple rule produced identical commands. No new rented GPU or OpenAI API call was used.

This tests visual supervision of the gripper during a replay. The [live test](LIVE.md) measured a system that could change its arm movements, too.

## Results on the same three starts

The numbers show the **smallest horizontal distance in centimeters between the bowl and plate centers**. The bowl may still be in the air. Only the last column measures task completion.

| System | Trial 0 | Trial 1 | Trial 2 | Placed |
|---|---:|---:|---:|---:|
| Kratik's published Inkling commands | 0.62 | 1.34 | 2.45 | 3/3 |
| Fine-tuned Versal commands | 4.74 | 8.60 | 11.65 | 0/3 |
| Same arm commands, hold after first close | 3.86 | 5.11 | 9.63 | 0/3 |
| Same arm commands, Astra supervising fingers | 3.86 | 5.11 | 9.63 | 0/3 |

Astra chose to wait for Versal’s first close request in all three scenes. It then chose to keep the fingers closed at the four remaining reviews. The fingers started closing on steps 66, 66 and 54 respectively. Compared with the original fine-tuned recordings, supervision changed 333 of 660 finger commands. The rule made the same changes. In trial 2, peak bowl rise went from 2.39 to 8.13 cm, but the bowl still ended 9.76 cm away horizontally.

[Reference measurements](../results/tuned-replay.json) · [Astra decisions](../results/supervision/decisions.json) · [Astra results](../results/supervision/astra-console.json) · [Rule results](../results/supervision/latch.json) · [Commands](../results/supervision/commands.json) · [Review instructions](../results/supervision/instructions.txt)

## What the supervisor saw

The three rows correspond to trials 0, 1 and 2. The left pair shows the earlier scene and wrist views. The right pair shows the current views. Near the end, the bowl still needs to travel toward the plate. Telling the fingers to close again cannot direct the arm there.

![Three simulated trials just before the final review](../results/supervision/review-208.png)

Earlier reviews at [step 48](../results/supervision/review-48.png), [88](../results/supervision/review-88.png), [128](../results/supervision/review-128.png) and [168](../results/supervision/review-168.png).

## Training ideas from this replay

### 1. Show Versal more moments from the same demonstrations

Our first run used 41 training demonstrations. Each example started at frame 0, 8, 16 and so on, with up to 50 successive movement targets per example. The model therefore saw many more targets than starting views. It saw the same **531 starting views** on every pass. It could miss a key view just before the fingers closed.

The new [rotating schedule](finetune_data.py) shifts the starting view by one frame each pass. Over eight passes it covers **all 4,109 training frame positions** in 4,248 examples, with the same 536 optimizer updates if all passes finish. It wraps within the shorter block at the end of each demonstration. Validation stays on 49 fixed windows from four other demonstrations. Recomputing visual features can increase GPU time even at equal update counts.

### 2. Separate finger errors from the rest of the movement

Our [training loss](flow.py) normally averages 19 active numbers per time step. One controls the fingers. An optional training weight of three gives mistakes on that number three times the weight of each other number. It penalizes both opening and closing errors. It never tells the hand to stay closed. The [live test](LIVE.md) used this weighting and rotating starts together. Their separate effects remain unknown.

### 3. Teach recovery with real corrections

Collect examples from new development scenes where Versal misses the rim, loses its grip or stops short. Have a human demonstrator or a validated controller take over from that state. Keep only verified corrections that bring the bowl onto the plate. Mix those with the original demonstrations. A supervisor can flag the moment to review. It cannot supply a reliable training trajectory simply by naming a mistake.

[LatentVerse’s adaptation experiment](https://latentversetech.com/blog/versal.html#adaptation) used human corrections with Versal-4B on four physical YAM tasks. Their [published summary](https://github.com/LatentVerseTech/Versal#highlights) reports 91.3% with ten demonstrations and forty corrections per task. Their robot, model and tasks differ from ours.

### 4. Give the supervisor a decision that matters

Astra could ask Versal to retry a missed grasp, carry the bowl over the plate or lower it. Those instructions should be tested separately because our adapter learned a single full-task instruction. For future phase training, pair each instruction with its start image and stop the training targets at the phase boundary. The upstream [inference guide](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/docs/USAGE.md#L152) and [training configuration](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/configs/datasets/posttrain_versal_vla.yaml#L174-L200) explain the convention. The optional live mode refreshes the start image when the phase changes.

[LatentVerse's agent experiment](https://latentversetech.com/blog/versal.html#agentic-eval) compared Astra alone with Astra plus Versal. For our question, the control must be Versal alone. Compare that with a simple grip rule, then with Astra. Keep the same weights, starts, camera frequency and step limit. Select settings using complete placements on development starts. Record retries and inference time separately. Keep a fresh group of starts for a final test. Our three familiar starts are useful for debugging.

## Reproduction

From the repository root in the prepared [simulator environment](README.md#repeat-the-free-checks), use a fresh label for every run. The following two checks use local graphics and saved commands only.

```sh
SIM=.vendor/benchmark-venv/bin/python
"$SIM" -m benchmark.supervise --decisions results/supervision/decisions.json --label replay-astra
"$SIM" -m benchmark.supervise --baseline LATCH --label replay-rule
```

The [training code](fit.py) exposes `--rotate-starts` and `--gripper-weight 3` for independent experiments on a provisioned GPU. Defaults preserve the prior pilot. Use a fresh output directory and a new deadline. The existing paid pilot launcher remains unchanged.

For live simulation on a provisioned CUDA host, the example below uses manual review. It requires the base checkpoint, trained adapter and the two Python environments. It waits for one decision per active row at each review. A GPU host can charge while waiting. The original checkpoint remains on the Mac under `runs/versal/trained/adapter.safetensors` and is excluded from Git.

```sh
"$SIM" -m benchmark.supervise --policy live --console --phase-cues --chunk 4 \
  --worker-python .vendor/port-venv/bin/python \
  --adapter runs/versal/trained/adapter.safetensors --label live-review
```

To compare pure gripper supervision, omit `--phase-cues`. For controls use `--baseline FOLLOW` or `--baseline LATCH` in place of `--console`. A four-step update changes the control frequency relative to the original eight-step pilot. Use the same value for each new comparison.

[Direct Astra reviews](astra_api.py) are opt-in via `--api` instead of `--console`. This sends a prompt and simulated camera sheet to the [OpenAI Responses API](https://developers.openai.com/api/docs/models/gpt-6.3-astra) up to five times per run and requires separate API access and billing. Set the key through the environment only. The API client was tested against mock responses. No live paid API request was made. The recorded console review used one continuing Astra session. Direct API requests are independent, so decisions can differ. The local script cannot start a GPU job or connect to a physical robot.
