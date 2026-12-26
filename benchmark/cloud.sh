#!/bin/bash
# Runs inside one ephemeral Linux GPU job. No personal accounts mounted.
set -eu -o pipefail
START=$(date +%s)
export DEBIAN_FRONTEND=noninteractive
export HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=4
export PYOPENGL_PLATFORM=osmesa
export MUJOCO_GL=osmesa
export UV_NO_PROGRESS=1
export UV_HTTP_TIMEOUT=240
export UV_HTTP_RETRIES=4
export HF_HUB_DOWNLOAD_TIMEOUT=240
export TORCH_COMPILE_DISABLE=1
export PILOT_TRACE=1
export PYTHONUNBUFFERED=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
apt-get -o Acquire::Retries=3 update -qq
apt-get -o Acquire::Retries=3 install -y -qq --no-install-recommends git gcc g++ libosmesa6 libgl1 libglib2.0-0 libglfw3 libgomp1 ca-certificates
python -m pip install --quiet uv
python -u -m benchmark.setup --cuda
SIM=.vendor/benchmark-venv/bin/python
GPU=.vendor/port-venv/bin/python
"$GPU" -c 'import torch; assert torch.cuda.is_available() and torch.cuda.is_bf16_supported(); print(torch.cuda.get_device_name())'
if [[ ${1:-} == finetune || ${1:-} == paired ]]; then
    uv pip install --python "$SIM" pyarrow==25.0.0
    "$SIM" -m benchmark.finetune_data prepare
fi
echo "Downloading and verifying the official Versal-9B checkpoint"
"$SIM" -u -m benchmark.worker download
echo "Checkpoint verified. Starting Versal-9B inference"
if [[ ${1:-} == paired ]]; then
    export HF_HUB_OFFLINE=1
    "$SIM" -u -m benchmark.paired "$START"
elif [[ ${1:-} == finetune ]]; then
    export HF_HUB_OFFLINE=1
    "$GPU" -m benchmark.fit --deadline "$((START + 85 * 60))"
    "$GPU" -c 'from benchmark.weights_log import emit; emit("runs/versal/trained/adapter.safetensors")'
    "$SIM" -u -m benchmark.bowl versal9b --trials 0 1 2 --label tuned --worker-python "$GPU" --device cuda:0 --adapter runs/versal/trained/adapter.safetensors
else
    "$SIM" -u -m benchmark.bowl versal9b --trials 0 1 2 --label pilot --worker-python "$GPU" --device cuda:0
fi
