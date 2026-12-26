#!/bin/bash
# Runs inside one ephemeral Linux GPU job. No personal accounts mounted.
set -eu -o pipefail
export DEBIAN_FRONTEND=noninteractive
export HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=4
export PYOPENGL_PLATFORM=osmesa
export MUJOCO_GL=osmesa
export UV_NO_PROGRESS=1
export UV_HTTP_TIMEOUT=240
export PIP_DISABLE_PIP_VERSION_CHECK=1
apt-get update -qq
apt-get install -y -qq --no-install-recommends git libosmesa6 libgl1 libglib2.0-0 libglfw3 libgomp1 ca-certificates
python -m pip install --quiet uv
python -u -m benchmark.setup --cuda
SIM=.vendor/benchmark-venv/bin/python
GPU=.vendor/port-venv/bin/python
"$GPU" -c 'import torch; assert torch.cuda.is_available() and torch.cuda.is_bf16_supported(); print(torch.cuda.get_device_name())'
"$SIM" -u -m benchmark.worker download
"$SIM" -u -m benchmark.bowl versal9b --trials 0 1 2 --label pilot --worker-python "$GPU" --device cuda:0
