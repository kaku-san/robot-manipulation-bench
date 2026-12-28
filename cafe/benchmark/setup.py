"""Prepare two isolated Python 3.12 environments and the pinned Versal source."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / ".vendor/benchmark-venv/bin/python"
GPU = ROOT / ".vendor/port-venv/bin/python"
SOURCE_REVISION = "44f5aa877339f0c2ee2d52819af3cdaae50f8e04"


def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kwargs)


def install(target, *args):
    run("uv", "pip", "install", "--python", target, *args)


def fetch_versal():
    src = ROOT / ".vendor/Versal"
    if not src.exists():
        src.mkdir(parents=True)
        def git(*args):
            run("git", "-C", src, *args, env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
        git("init", "-q")
        git("remote", "add", "origin", "https://github.com/LatentVerseTech/Versal.git")
        git("fetch", "--depth", "1", "origin", SOURCE_REVISION)
        git("checkout", "--detach", SOURCE_REVISION)
    head = subprocess.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True)
    if head.strip() != SOURCE_REVISION:
        raise RuntimeError("Wrong Versal revision. The existing checkout was left untouched.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cuda", action="store_true")
    args = parser.parse_args()
    if args.cuda != sys.platform.startswith("linux"):
        parser.error("Use --cuda on Linux GPU workers. Omit it on a Mac.")
    for path in (SIM, GPU):
        if not path.is_file():
            run("uv", "venv", "--python", "3.12", path.parent.parent)
    # robosuite requests desktop OpenCV by default. Use the headless build.
    install(SIM, "huggingface-hub==1.33.0", "mujoco==3.3.2", "numpy==2.5.5",
            "opencv-python-headless==5.1.0.95", "scipy==1.18.1", "numba==0.68.1",
            "pillow==13.0.0", "termcolor==3.4.0", "pyopengl==4.0.0",
            "h5py>=3.11", "tqdm", "requests", "pyyaml")
    install(SIM, "--no-deps", "robosuite==1.4.0")
    run(SIM, "-B", "-c", "import robosuite, mujoco, benchmark.geometry")
    fetch_versal()
    if args.cuda:
        install(GPU, "--index", "https://download.pytorch.org/whl/cu130",
                "torch==2.11.0+cu130", "torchvision==0.26.0+cu130")
    else:
        install(GPU, "torch==2.10.0", "torchvision==0.25.0")
    install(GPU, "transformers==4.57.1", "huggingface-hub==0.36.0", "accelerate==1.13.0",
            "einops==0.8.1", "scipy>=1.13", "numpy>=2,<3", "opencv-python-headless>=4.11",
            "sentencepiece>=0.2", "pillow>=11", "pyyaml", "safetensors>=0.5")
    run(GPU, "-B", "-m", "benchmark.portable")


if __name__ == "__main__":
    main()
