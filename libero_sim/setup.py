"""Make a local simulator overlay for Python 3.12 while reusing the training packages."""
import importlib.metadata
import site
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
work = root / ".vendor" / "libero-lab"
python = work / ".venv" / "bin" / "python"
if Path(sys.prefix).resolve() != (root / ".venv").resolve() or sys.version_info[:2] != (3, 12):
    sys.exit("Run uv sync --locked --extra train with Python 3.12, then .venv/bin/python libero_sim/setup.py")
for package in ("transformers", "torch", "h5py", "peft"):
    importlib.metadata.version(package)
work.mkdir(exist_ok=True, parents=True)
if not python.is_file():
    subprocess.run(["uv", "venv", "--python", sys.executable, str(work / ".venv")], check=True)
# The simulator uses an older MuJoCo. Install just the differences in a separate
# environment, then add the training environment at the end of its search path.
pins = []
for line in (here / "requirements.txt").read_text().splitlines():
    if "==" not in line:
        continue
    name, version = line.split("==")
    try:
        if importlib.metadata.version(name) == version:
            continue
    except importlib.metadata.PackageNotFoundError:
        pass
    pins.append(line)
subprocess.run(["uv", "pip", "install", "--python", str(python), "--no-deps", *pins], check=True)
overlay = work / ".venv" / "lib" / "python3.12" / "site-packages"
(overlay / "base.pth").write_text(site.getsitepackages()[0] + "\n")
subprocess.run([sys.executable, str(here / "assets.py")], check=True)
subprocess.run([str(python), "-c", "import torch, mujoco, h5py; assert mujoco.__version__ == '3.3.7'"], check=True)
print("Ready. Run .vendor/libero-lab/.venv/bin/python libero_sim/rollout.py </dev/null")
