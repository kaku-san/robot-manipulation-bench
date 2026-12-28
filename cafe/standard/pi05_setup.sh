#!/bin/bash
# Run from the private job directory. The worker never needs account credentials.
set -eu -o pipefail
export UV_HTTP_TIMEOUT=240 UV_HTTP_RETRIES=4 UV_NO_PROGRESS=1
export GIT_LFS_SKIP_SMUDGE=1 GIT_TERMINAL_PROMPT=0
rev=215abfb217dbac7d5f1273282331b9b1866c0479
src=.vendor/openpi
py=.vendor/pi05-venv/bin/python
if [[ ! -d "$src/.git" ]]; then
    git init -q "$src"
    git -C "$src" fetch --depth=1 https://github.com/Physical-Intelligence/openpi.git "$rev"
    git -C "$src" checkout -q --detach "$rev"
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
if [[ ! -x "$py" ]]; then
    uv venv --python 3.12 .vendor/pi05-venv
fi
# The upstream module imports torch even for the JAX policy. Keep CUDA in JAX.
uv pip install --python "$py" --index https://download.pytorch.org/whl/cpu 'torch==2.7.1+cpu'
uv pip install --python "$py" -r standard/pi05_requirements.txt \
    --overrides <(printf 'ml-dtypes==0.4.1\ntensorstore==0.1.74\n')
"$py" -u -m standard.pi05 --prepare
