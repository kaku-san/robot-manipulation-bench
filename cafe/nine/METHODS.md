# Methods · Moving café

## The question

Does learning **when to close, how fast to carry and when to begin lowering** from other people's demonstrations improve verified transfers over the frozen Phase 8 local controller?

The primary comparison is the public-data variant against the local controller on the 100 new fixtures. The three archived-teacher mixtures are exploratory. All five use the same simulator, camera, wrist force, finger feedback, local tracking and scoring. The test covers single-object transfers on a virtual Franka Panda. Each trial contains one bottle or one open cup.

## 9A · Separate the training recordings from the exam

| Data | Available in this study | Used for fitting | Role |
|---|---:|---:|---|
| [Pick Robosuite](https://huggingface.co/datasets/Rakeshdharan56/pick_robosuite), bottle | 128 | 96 | Scripted single-arm transfers, training layouts 0 through 5 |
| [LIBERO-Dynamic](https://huggingface.co/datasets/rsj2003/libero-dynamic-strict-nonbenchmark-1800), wine bottle | 90 | 71 | Two tasks from the Goal suite |
| LIBERO-Dynamic, mug | 135 | 134 | Three multi-step tasks from the Long suite |
| [Phase 8](../eight/README.md) archive | 23 selected | 4, 12 or 7 per student | Successful assisted and unassisted transfers from the twelve earlier fixtures |

The 301 public examples come from existing Panda demonstrations. We used the state and action columns, so no video decoding or image-model training was needed. We selected the published non-benchmark split and its `pi05_raw` convention. The same recordings in the other action convention would be duplicates. We used only the first continuous closed-gripper segment. A sign change marks a command, not proof of a grasp.

Nineteen recordings did not reopen the fingers within the episode. One failed the duration or displacement gate. The [episode log](results/episodes.csv) retains each exclusion. For multi-object source tasks we identify the first segment by task text, so it can include movements for other items. The [data manifest](sources.csv) pins both public revisions and all 228 file hashes. The [bottle index](index.csv) records the original train and validation layouts. No samples from the 100 new scenes entered any fit.

A separate timing exercise used the 32 held-out Pick episodes from layouts 6 and 7. Entering a region around the fixed tray predicted the recorded open command within 25 ms on average, compared with 550 ms for a timer. This average is computed from 50 ms samples. It cannot establish successful delivery. We left those fixed tray coordinates out of the live controller.

## 9B · Train small movement skills

Imagine the hand carrying a mug. A fast crossing is useful near the middle. Near the destination we care about whether the fingers are still moving sideways. Each recording provides three measurements.

1. Measure sideways hand travel during the two steps before the first close command.
2. Divide the horizontal trip into ten portions. For each, estimate hand speed relative to that recording's 90th percentile. Use the recorded hand position, in millimeters, to calculate progress toward release.
3. Measure sideways hand travel during the last two steps before opening.

The [fit](fit.py) takes robust medians per source and gives both bottle sources equal weight. These 12 numbers per object make an inspectable policy. Medians are fitted statistics. A researcher supplied the features, gates, clipping, velocity limits and feedback loop. This experiment performs imitation from demonstrations without a reward optimizer.

The other variants blend in [archived movements](results/teachers.csv) of the *whole* Phase 8 system, including local corrections. For each object, a teacher with n examples receives weight n/(n+4). The rest comes from the public profile. We used only verified, tuned Phase 8 runs on the original twelve fixtures, with and without Astra. This intentionally favors successful examples. The small and unequal samples cannot rank the underlying models.

| Short name | Source of extra movements | Bottles | Cups |
|---|---|---:|---:|
| student_pi | π0.5-LIBERO system | 0 | 4 |
| student_9b | Versal-9B system | 2 | 10 |
| student_16b | Versal-16B system | 0 | 7 |

The π0.5 and 16B students inherit the public bottle rule exactly. Their bottle trials are rerun as a consistency check. Those repeats provide no additional independent evidence. [Teacher features](teacher_features.json) allow offline refitting after the small public download. The optional archive check reconstructs them from the original files.

## 9C · Connect the skills

The [learned controller](skills.py) extends the same [Phase 7 guard](../seven/guard.py) used for local control in Phase 8. It can delay closure by at most three ticks when the hand is still moving relative to the target. It shapes the travel speed using a learned curve and a bounded acceleration ramp. It delays starting the lowering sequence until sideways motion is sufficiently small. It retains the existing checks for contact, settling, slip and withdrawal. Grip effort stays fixed. A measured height above 110 mm selects the bottle profile.

The policy receives a depth camera refresh every second tick, measured hand pose, finger opening, fingertip contact signals and wrist forces. The evaluator knows object position, true mass and score. None are exposed to the policy. Each control tick lasts 50 ms of simulated time and advances 25 physics steps. The simulator moves the supporting table using friction. The object moves through contact.

## 9D · Compare the same scenes

[Fixture generation](fixtures.py) uses seed 9182507. The 100 new fixtures use unique start coordinates separate from the old ones, 50 per object and 25 per initial direction within each object. They vary dimensions, tint, start, mass, movement direction and period. Sinusoidal travel is ±55 mm with periods of 7.6, 8.4 or 9.2 seconds. These are new parameter combinations in the existing simulator family. The destination stays fixed. Cups contain 28 movable beads totaling 112 g. A bead spill is a proxy for loss of contents. It does not reproduce fluid sloshing.

All five arms use the same 400-tick maximum, stopping earlier at ten stable ticks or a drop. The original GPU run also had a real-time cutoff. The Mac uses simulated time so a busy computer cannot shorten one controller's trial. Check [the original and local repeats](results/phase8.csv) before comparing historical scores. The 18 old scenes are diagnostics. Twelve contributed candidate teacher runs. The other six were previously evaluated. The main score uses the 100 fresh scenes only.

- **Lift** requires both fingers to have touched and a rise above 25 mm with finger contact.
- **Clean landing** requires ten consecutive released ticks at the destination, upright within 10°, on the table and moving under 1.5 mm per tick. Any spill, drop or tip beyond 45° fails the run.
- **Verified release** also requires the deliberate place, release and clearance sequence, with no finger contact after the clearance tick through the recorded end. Contact after recording stops is unknown.

[The audit](audit.py) checks all five arms per fixture, input hashes, matched starting states and camera views, event order, scoring flags and training exclusions. It reports Wilson 95% intervals and two-sided exact paired tests on discordant results. The only primary contrast is public skills versus local on fresh verified releases. Other comparisons are descriptive and unadjusted. Each controller attempts a given scene once. This is a custom simulation study, separate from any official LIBERO leaderboard.

## 9E · What the hardware permitted

The Mac had 16 GB unified memory. The fit and all five controllers run locally. The [Phase 8 archive](../eight/README.md) is the source of prior VLA behavior. The original π0.5, Versal-9B and Versal-16B weights stayed unchanged. No live Astra request, remote model inference or hosted training job ran in Phase 9.

The [published dynamic π0.5 checkpoint](https://huggingface.co/rsj2003/libero-dynamic-paper-models) is a useful external reference. The [OpenPI setup](https://github.com/Physical-Intelligence/openpi) specifies NVIDIA GPUs and over 22.5 GB for LoRA training. [Versal](https://github.com/LatentVerseTech/Versal) reports around 20 GB and 40 GB for reference 9B and 16B inference. We have no fresh direct scores for those networks on this Mac. No public score has been substituted.

## Reuse and attribution

The [Pick Robosuite release](https://huggingface.co/datasets/Rakeshdharan56/pick_robosuite) credits Rakeshdharan56 and lists Apache 2.0. [LIBERO-Dynamic](https://github.com/renshaojie233/LIBERO-Dynamic) supplies the dynamic episodes. Consult each original release for its terms. The repository publishes episode references, derived statistics, simulation code and results. It excludes raw third-party recordings and base model weights.
