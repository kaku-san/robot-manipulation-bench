#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive UV_NO_PROGRESS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 LP_NUM_THREADS=1 NUMBA_DISABLE_JIT=1
export MUJOCO_GL=osmesa PYOPENGL_PLATFORM=osmesa PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 UV_HTTP_TIMEOUT=120
nvidia-smi --query-gpu=name,driver_version --format=csv
apt-get -o Acquire::Retries=2 update -qq
apt-get install -y -qq --no-install-recommends libosmesa6 libgl1 libegl1 libglib2.0-0 libglfw3 libgomp1 ca-certificates ffmpeg >/dev/null
python -m pip install --quiet uv
grep -Ev '^(mujoco|pyarrow|httpx)==' nine/requirements.txt >/tmp/requirements
uv pip install --system -q -r /tmp/requirements 'newton[sim]==1.9.0' warp-lang==1.20.1 mujoco-warp==4.1.0 mujoco==4.1.0
uv pip install --system -q --no-deps robosuite==1.4.0
python litchi/compat.py
if MUJOCO_GL=egl PYOPENGL_PLATFORM=egl python -c 'from nine.run import spawn,rgbd; e=spawn(18); assert rgbd(e)[0].std()>5; e.close()' >/tmp/egl.log 2>&1
then export MUJOCO_GL=egl PYOPENGL_PLATFORM=egl
fi
echo "Renderer: $MUJOCO_GL"
python -Bu -m ten.runner "$@"
