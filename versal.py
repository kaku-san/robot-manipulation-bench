"""Read the real VersalScope trial catalog, check model sizes, or stage upstream sources."""
import argparse
import json
import os
import subprocess
from pathlib import Path

VENDOR = Path(__file__).resolve().parent / ".vendor"
REPOS = {
    "VersalScope": "f2fa3c882910900fd9763fee6685ed770fddd55a",
    "Versal": "44f5aa877339f0c2ee2d52819af3cdaae50f8e04",
}
EXAMPLES = ["organize_table", "press_by_number", "play_tic_tac_toe", "make_toast", "sweep_blocks"]


def fetch():
    VENDOR.mkdir(exist_ok=True)
    for name, sha in REPOS.items():
        path = VENDOR / name
        if not path.exists():
            def git(*args):
                subprocess.run(["git", "-C", str(path), *args], check=True,
                               env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
            path.mkdir()
            git("init", "-q")
            git("remote", "add", "origin", f"https://github.com/LatentVerseTech/{name}.git")
            git("fetch", "--depth", "1", "origin", sha)
            git("checkout", "--detach", sha)
        head = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True)
        if head.strip() != sha:
            raise SystemExit(f"Expected {name} commit {sha}. Existing checkout left unchanged.")
        print(name, sha, "OK")


def catalog(task):
    manifest = VENDOR / "VersalScope/suites/versalscope/selection.json"
    if not manifest.is_file():
        raise SystemExit("Run python versal.py fetch first.")
    jobs = json.loads(manifest.read_text())["jobs"]
    print(f"{len(jobs)} simulator trials in the official catalog. No rollout or inference.")
    jobs = [j for j in jobs if j["group"] == "pd-gravity"]
    tasks = sorted({j["task"] for j in jobs})
    if task and task not in tasks:
        raise SystemExit("Choose a task from " + ", ".join(tasks))
    for name in ([task] if task else EXAMPLES):
        print(f"\n{name} · ARX X5")
        selected = [j for j in jobs if j["task"] == name]
        for job in selected if task else selected[:1]:
            print(f"  {job['id']}\n  {job['case']['caption']}")


def hub():
    from huggingface_hub import HfApi
    api = HfApi(token=False)
    print("Anonymous Hugging Face metadata. File size is different from inference memory.")
    for size in (4, 9, 16):
        info = api.model_info(f"LatentVerseTech/versal{size}b", files_metadata=True)
        files = [file for file in info.siblings if file.rfilename.endswith(".safetensors")]
        print(f"{info.id}  {sum(f.size for f in files)/1e9:.2f} GB safetensors  "
              f"gated={info.gated}  commit={info.sha[:12]}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["fetch", "tasks", "hub"])
    p.add_argument("--task", help="Show every ARX trial for one scene, e.g. organize_table")
    args = p.parse_args()
    {"fetch": fetch, "tasks": lambda: catalog(args.task), "hub": hub}[args.command]()
