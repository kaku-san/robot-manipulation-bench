# Credits and provenance

This is an independent simulation study by [kaku-san](https://github.com/kaku-san/robot-manipulation-bench). Cite the repository revision, phase, backend, scene set and metric. The study's results belong to these particular systems. They are neither vendor scores nor official LIBERO leaderboard entries.

## What this project contributed

The café task, moving support, scene splits, bead proxy, control and sensing interfaces, timing and release checks, per-stage scoring, local rules, demonstration fits and evaluation recordings were assembled for this project. Phase 10 adds a rim-relative target, fresh paired height checks, pose logging, an open-cup fluid playback study and a video archive with hashes. Code and report preparation used OpenAI Codex. All benchmark footage is rendered simulation or a labeled plot of simulated particles.

## Models, examples and prior experiments

| Source | Contribution |
|---|---|
| Kratik Lodha, [Inkling–MuJoCo methodology](https://huggingface.co/kratikl/Inkling-MuJoCo/blob/main/METHODOLOGY.md) and [published evaluation files](https://huggingface.co/datasets/kratikl/Inkling-MuJoCo/tree/26348aa682bbb4405d0c9ea7b0a214d162774ceb/evaluation/official) | Inspiration for the early bowl work and action replays. Those trajectories do not count toward the café scores. |
| [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO) and [Physical Intelligence's LIBERO conversion](https://huggingface.co/datasets/physical-intelligence/libero) | Earlier task definitions, scoring and bowl demonstrations. |
| Physical Intelligence, [OpenPI at the archived revision](https://github.com/Physical-Intelligence/openpi/tree/215abfb217dbac7d5f1273282331b9b1866c0479) | π0.5-LIBERO and the earlier inference and adaptation workflow. No π1 result was measured. |
| LatentVerseTech, [Versal](https://github.com/LatentVerseTech/Versal), [9B](https://huggingface.co/LatentVerseTech/versal9b) and [16B](https://huggingface.co/LatentVerseTech/versal16b) | Earlier live VLA policies. Credit © 2026 LatentVerseTech. See [upstream license](https://github.com/LatentVerseTech/Versal/blob/44f5aa877339f0c2ee2d52819af3cdaae50f8e04/LICENSE) and [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for the earlier Versal work. |
| OpenAI, [earlier supervision records](https://github.com/kaku-san/robot-manipulation-bench/blob/main/HISTORY.md) | The experiment archive identifies GPT-6.3 Astra as the direct or supervisory agent in earlier conditions. No live Astra decisions were requested in Phases 9 or 10. |
| Rakeshdharan56, [Pick Robosuite](https://huggingface.co/datasets/Rakeshdharan56/pick_robosuite) | 96 bottle training examples used in the small Phase 9 rules. See the dataset's Apache 2.0 terms. |
| [LIBERO-Dynamic](https://github.com/renshaojie233/LIBERO-Dynamic) and [rsj2003's dynamic trajectories](https://huggingface.co/datasets/rsj2003/libero-dynamic-strict-nonbenchmark-1800) | 71 bottle and 134 mug training examples. [Source revisions and hashes](../nine/sources.csv) · [Episode decisions](../nine/results/episodes.csv). |
| [Phase 8 archive](../eight/README.md) | 23 selected successful system runs, some with supervision. [Teacher manifest](../nine/results/teachers.csv) · [Derived settings](../nine/results/weights.json). |

## Simulation, computation and media

- [ARISE robosuite](https://github.com/ARISE-Initiative/robosuite) supplied the simulated Franka Panda, gripper, environment and operational-space control. [MuJoCo](https://github.com/google-deepmind/mujoco) supplied CPU simulation, reset and camera rendering. The LitchiCore runs use MuJoCo 4.1.0 and EGL for the recorded views.
- [Litchi-AI, LitchiCore](https://github.com/Litchi-AI/LitchiCore/tree/52175204082ba8277c6255a8994bf5ca43c74218) provided [LitchiSim’s host interface](https://github.com/Litchi-AI/LitchiCore/blob/52175204082ba8277c6255a8994bf5ca43c74218/LitchiSim/src/litchisim/engine/backend/host_mjcf.py), [SPH kernels](https://github.com/Litchi-AI/LitchiCore/blob/52175204082ba8277c6255a8994bf5ca43c74218/LitchiSim/src/litchisim/engine/backend/sph.py) and the [bottle-flip reference](https://github.com/Litchi-AI/LitchiCore/blob/52175204082ba8277c6255a8994bf5ca43c74218/LitchiSim/demos/household/bottle_flip/water.py). [Apache 2.0 license](https://github.com/Litchi-AI/LitchiCore/blob/52175204082ba8277c6255a8994bf5ca43c74218/LICENSE). The fluid worker extracts four unchanged functions at build time. This project's open boundary, escape test and recorded trajectory input replace the sealed, two-way bottle setup.
- [Newton](https://github.com/newton-physics/newton), [MuJoCo Warp](https://github.com/google-deepmind/mujoco_warp) and [NVIDIA Warp](https://github.com/NVIDIA/warp) supplied GPU physics. [Hugging Face Jobs](https://huggingface.co/docs/hub/jobs) provided NVIDIA T4 compute. The Hub hosts the public research archive. GitHub hosts the code and the [field guide](https://github.com/kaku-san/robot-manipulation-bench-guide).
- The project uses [Python](https://www.python.org/), [uv](https://docs.astral.sh/uv/), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/), [OpenCV](https://opencv.org/), [PyTorch](https://pytorch.org/), [PyArrow](https://arrow.apache.org/), [Pillow](https://python-pillow.org/), [FFmpeg](https://ffmpeg.org/) and [x264](https://www.videolan.org/developers/x264.html). See the [pinned local environment](../nine/requirements.txt), [GPU bootstrap](worker.sh) and [earlier methods](../nine/METHODS.md).
- Pranay Thangeda's [assembly demonstration](https://x.com/pthangeda_/status/2136898112086016357) informed the earlier discussion about simulation and contact. This project uses its own café, camera and gripper setup.

Each upstream release retains its own terms. No third-party base weights or raw training collection are included with this phase. The published footage contains synthetic scenes only.
