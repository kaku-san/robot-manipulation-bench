# Run here with make check, or from a checkout with make -C cafe/nine check.
PYTHON ?= python3
SIM ?= nine/.venv/bin/python
WORKERS ?= 2
RAW ?= nine/.runs
export NUMBA_DISABLE_JIT := 1
export OMP_NUM_THREADS := 1
export OPENBLAS_NUM_THREADS := 1
export VECLIB_MAXIMUM_THREADS := 1
export PYTHONDONTWRITEBYTECODE := 1
.PHONY: check setup fetch fit smoke run replay
check:
	cd .. && $(PYTHON) -m nine.audit
	cd .. && $(PYTHON) -m unittest discover -s nine/tests -v

setup:
	uv venv --python 3.12 .venv
	uv pip install --python .venv/bin/python -r requirements.txt
	uv pip install --python .venv/bin/python --no-deps robosuite==1.4.0

fetch:
	cd .. && $(SIM) -m nine.fetch

fit:
	cd .. && $(SIM) -m nine.fit
	cd .. && $(SIM) -m nine.audit

smoke:
	cd .. && $(SIM) -m nine.run --arm local --workers 1 --output nine/.reproduction/quickcheck --limit 1
	cd .. && $(SIM) -m nine.students --arms skills --workers 1 --output nine/.reproduction/quickcheck --limit 1

run:
	cd .. && $(SIM) -m nine.run --arm local --output $(RAW) --workers $(WORKERS)
	cd .. && $(SIM) -m nine.students --output $(RAW) --workers $(WORKERS)
	cd .. && $(SIM) -m nine.audit --build $(RAW) --out nine/.reproduction/results

replay:
	cd .. && $(SIM) -m nine.replay --output nine/.reproduction/replays
