"""Build a clean paired-test environment. No weights, uploads or paid work."""
from pathlib import Path
import argparse
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "benchmark"
P = ROOT / ".vendor/benchmark-venv/bin/python"
M = ROOT / ".vendor/port-venv/bin/python"


def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kwargs)


def install(target, *args):
    run("uv", "pip", "install", "--python", target, *args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuda", action="store_true")
    args = parser.parse_args()
    if args.cuda != sys.platform.startswith("linux"):
        parser.error("Pass --cuda on the Linux GPU host. Omit it on the Mac.")
    for path in (P, M):
        if not path.is_file():
            run("uv", "venv", "--python", "3.12", path.parent.parent)
    # Simulator and worker use isolated interpreters so GPU package upgrades
    # won't silently change the simulator. Pin the three benchmark dependencies.
    if args.cuda:
        install(P, "--index", "https://download.pytorch.org/whl/cpu", "torch==2.10.0+cpu")
    else:
        install(P, "torch==2.10.0")
    install(P, "huggingface-hub==1.33.0", "h5py>=3.11", "tqdm", "pydantic", "requests")
    pins = (ROOT / "libero_sim/requirements.txt").read_text().splitlines()
    deps = [s for s in pins if "==" in s and not s.startswith(("mujoco==", "hf-libero=="))]
    install(P, "--no-deps", *deps, "mujoco==3.3.2", "hf-libero==0.1.5")
    # Fetch only the Versal model code. No VersalScope or Isaac Sim needed.
    run(P, "-c", "import versal; versal.REPOS.pop('VersalScope', None); versal.fetch()")
    run(P, "libero_sim/assets.py")
    run(P, "-m", "benchmark.inkling")
    if args.cuda:
        install(M, "--index", "https://download.pytorch.org/whl/cu130",
                "torch==2.11.0+cu130", "torchvision==0.26.0+cu130")
    else:
        install(M, "torch==2.10.0", "torchvision==0.25.0")
    install(M, "transformers==4.57.1", "huggingface-hub==0.36.0", "accelerate==1.13.0",
            "einops==0.8.1", "scipy>=1.13", "numpy>=2,<3", "opencv-python-headless>=4.11",
            "sentencepiece>=0.2", "pillow>=11", "pyyaml", "safetensors>=0.5")
    run(M, "-B", "-m", "benchmark.portable")
    run(P, "-m", "benchmark.worker", "metadata", "--checkpoint", "runs/versal/metadata")
    label = "check-" + str(os.getpid())
    run(P, "-m", "benchmark.bowl", "replay", "--trials", "0", "--snapshot", "--label", label, input=b"n\n")
    snapshot = ROOT / "runs/versal/inkling_trace_replay" / label
    import json
    if json.loads((snapshot / "report.json").read_text())["matched"] != 1:
        raise RuntimeError("Simulator replay did not match. Stop before running a model.")
    run(M, "-m", "benchmark.worker", "probe", "--device", "cpu" if args.cuda else "mps",
        "--input", snapshot / "input-0.npz", "--checkpoint", "runs/versal/metadata",
        env={**os.environ, "PYTORCH_ENABLE_MPS_FALLBACK": "1"})


if __name__ == "__main__":
    main()
