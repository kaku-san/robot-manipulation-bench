"""Preview or explicitly submit one bounded pilot. Never uploads the working tree."""
import argparse
from base64 import b64encode
import io
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
# Only source files, public package pins and the public asset manifest.
FILES = ["versal.py", "libero_sim/assets.json", "libero_sim/assets.py", "libero_sim/requirements.txt"]
FILES += ["benchmark/" + file for file in ("__init__.py", "geometry.py", "inkling.py", "bowl.py",
                                           "worker.py", "portable.py", "setup.py", "cloud.sh")]
FLAVOR = "rtx-pro-6000"
TRAINING = ["benchmark/" + file for file in ("adapter.py", "fit.py", "flow.py", "finetune_data.py",
                                               "weights_log.py")]


def payload(finetune=False):
    buf = io.BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        for f in FILES + (TRAINING if finetune else []):
            z.writestr(f, (ROOT / f).read_bytes())
    return b64encode(buf.getvalue()).decode("ascii")


def command(submit, finetune=False):
    hf = Path(sys.executable).with_name("hf")
    binary = str(hf) if hf.is_file() else shutil.which("hf")
    if not binary:
        raise RuntimeError("Run with the lab's .venv/bin/python")
    # Pass a small, explicit source bundle in the command, avoiding persistent
    # buckets, private repository tokens and extra storage purchases.
    bootstrap = ("import base64,io,os,sys,tempfile,zipfile;"
                 "os.chdir(tempfile.mkdtemp());"
                 "zipfile.ZipFile(io.BytesIO(base64.b64decode(sys.argv[1]))).extractall();"
                 "os.execl('/bin/bash','bash','benchmark/cloud.sh',*sys.argv[2:])")
    return [binary, "jobs", "run", *(["--detach"] if submit else ["--dry-run"]),
            "--flavor", FLAVOR, "--timeout", "105m" if finetune else "59m",
            "python:3.12-slim-bookworm", "python", "-c", bootstrap, payload(finetune),
            *(["finetune"] if finetune else [])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit", action="store_true", help="Starts a paid job on the authenticated account")
    parser.add_argument("--finetune", action="store_true", help="Train one adapter before evaluation")
    args = parser.parse_args()
    cmd = command(args.submit, args.finetune)
    print(f"RTX PRO 6000 | {105 if args.finetune else 59} minutes max | LIBERO starts 0, 1, 2 | "
          f"{len(FILES) + (len(TRAINING) if args.finetune else 0)} files", flush=True)
    if not args.submit:
        print("PREVIEW. No job or upload.", flush=True)
        cmd[cmd.index("-c") + 2] = "<source bundle>"
        print(" ".join(cmd))
        return
    prices = subprocess.check_output([cmd[0], "jobs", "hardware", "--format", "agent"], text=True)
    rate = [line.split("\t")[-1] for line in prices.splitlines() if line.startswith(FLAVOR + "\t")]
    if rate != ["$2.75"]:
        sys.exit("Hardware pricing changed or could not be verified. Nothing submitted.")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
