#!/bin/bash
set -eu -o pipefail
export DEBIAN_FRONTEND=noninteractive UV_NO_PROGRESS=1 HF_HUB_DISABLE_PROGRESS_BARS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LP_NUM_THREADS=2 NUMBA_DISABLE_JIT=1
export PYOPENGL_PLATFORM=osmesa MUJOCO_GL=osmesa HF_HUB_DOWNLOAD_TIMEOUT=240 HF_XET_NUM_CONCURRENT_RANGE_GETS=6
export UV_HTTP_TIMEOUT=240 UV_HTTP_RETRIES=4 TORCH_COMPILE_DISABLE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
apt-get -o Acquire::Retries=3 update -qq
apt-get -o Acquire::Retries=3 install -y -qq --no-install-recommends git gcc g++ libosmesa6 libgl1 libegl1 libglib2.0-0 libglfw3 libgomp1 ca-certificates curl >/dev/null
python -m pip install --quiet uv
# These are independent pinned packages. Do not give the job a Hub token.
if [[ "$ADAPT_LANE" == P ]]; then
    (bash standard/pi05_setup.sh && touch pi05.verified || touch pi05.failed) &
fi
python -u -m benchmark.setup --cuda
SIM=.vendor/benchmark-venv/bin/python
GPU=.vendor/port-venv/bin/python
"$GPU" -c 'import torch; assert torch.cuda.is_available() and torch.cuda.is_bf16_supported(); print(torch.cuda.get_device_name())'
if [[ "$ADAPT_LANE" == N ]]; then
    "$SIM" -Bu -m moving.download versal9b &
elif [[ "$ADAPT_LANE" == X ]]; then
    "$SIM" -Bu -m moving.download versal16b &
fi
# Prefer the GPU renderer when the container exposes it.
if MUJOCO_GL=egl PYOPENGL_PLATFORM=egl "$SIM" -Bu -c 'from moving.environment import spawn; e=spawn(0); assert e.view(e.initial_obs)["head"].std()>5; e.close()' >egl.log 2>&1
then export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
fi
echo "RENDERER $MUJOCO_GL"
exec "$SIM" -Bu -m eight.server
