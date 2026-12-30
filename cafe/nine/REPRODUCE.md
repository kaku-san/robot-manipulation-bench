# Reproduce the moving café study

## Check the published numbers in seconds

In the GitHub checkout change into `cafe/nine`. In the Hugging Face project the same directory is `nine`. The audit needs the surrounding repository. Downloading only the CSV files is enough for inspection, but cannot verify the source hashes.

```bash
make check
```

This uses the Python 3.12 standard library. It checks 73 frozen inputs, the data split, teacher lineage, the five controller rows per scene, matched camera and state digests, release flags, reported totals and paired differences. It also runs tests that deliberately damage copies of records to check the failure paths. It does not rerun physics or require credentials.

Without Make, run the following from the directory containing `cafe.py`.

```bash
python3 -m nine.audit
python3 -m unittest discover -s nine/tests -v
```

## Rerun the simulation without downloading demonstrations

Use a computer with a working OpenGL context. We used an Apple Silicon Mac with 16 GB of unified memory and Python 3.12.12. Rendering uses offscreen MuJoCo cameras. Four processes worked here. Two are the default to keep peak memory low. Most headless CI runners need an appropriate graphics backend. Never patch out the camera to force a passing run.

From the directory containing this file, install [uv](https://docs.astral.sh/uv/), then run the following.

```bash
make setup
make smoke
make run WORKERS=2
```

Setup downloads Python packages. The trained skill parameters are included. Smoke runs the first reference scene with each primary controller. The full run schedules 118 fixtures × 5 controllers. It saves one record per trial under `.runs/`, can resume the same setup, and checks input digests before reusing records. For a new independent run, choose another path relative to the directory containing `cafe.py`, for example `make run RAW=nine/.runs/second`. Rebuilt CSVs go to `.reproduction/results` so the published records stay intact. Keep the Python sources and frozen input bytes unchanged to reproduce the recorded release.

The reference harness uses 20 Hz **simulated time**. Rendering speed can change elapsed wall time. Slight changes in depth images or contact physics can change releases, especially on the cups. Compare matched configurations on the same machine. Inspect `phase8.csv` for the differences from the historical GPU run.

## Refit from the public data

```bash
make fetch
make fit
```

The explicit fetch step reads the pinned Pick Robosuite state/action shard and two LIBERO-Dynamic indexes plus 225 individual records. Approximately 13 MiB are cached under `.cache/`. No images, base model weights, tokens or remote inference calls are required. Fit uses the derived [teacher features](teacher_features.json) included here. To check the cache without network access, run `nine/.venv/bin/python -m nine.fetch --offline` from the parent directory.

For an independent check of those features, obtain the [Phase 8 archives](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/d1aba5f4bd902826b3aff039ee91786510a17c58/eight/results). Put `P.zip`, `N.zip` and `X.zip` under `eight/results/` alongside their existing matrix and hashes. From the directory containing `cafe.py`, run the following.

```bash
nine/.venv/bin/python -m nine.fit --archives
python3 -m nine.audit
```

The fitter checks each consumed archive record against Phase 8 and requires the extracted values to agree with the bundled teacher data. Training regenerates the weights, episode ledger, teacher list and timing diagnostic. Use a separate checkout if you plan to change the procedure.

## Recreate the short film

With FFmpeg and libx264 installed, `make replay` from this directory reruns B19, C10 and C54 with both main controllers. A mismatch in the action stream, initial state or outcome stops the export. The comparison uses 10 camera frames per simulated second. Shorter attempts hold on the last available camera image while the longer attempt finishes. These cases were chosen after scoring to show a gain, a loss and a shared failure.

## File map

| File | Purpose |
|---|---|
| [fixtures.py](fixtures.py) | Generate the 100 scenes and load the 18 reference fixtures |
| [fetch.py](fetch.py) · [sources.csv](sources.csv) | Retrieve only public robot commands and recorded states, pinned to commits |
| [fit.py](fit.py) · [weights.json](results/weights.json) | Estimate three skills by object group and blend teacher examples |
| [skills.py](skills.py) | Apply those decisions within the inherited controller |
| [run.py](run.py) · [students.py](students.py) | Execute the frozen local baseline and the four variants |
| [audit.py](audit.py) · [tests](tests/) | Recompute the comparison and reject inconsistent records |
| [replay.py](replay.py) | Render matched trials and verify action hashes |
| [results](results/) | Published data, summary tables, per-scene records and film |
