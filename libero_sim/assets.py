"""Fetch only the upstream LIBERO assets needed by the bowl task."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request
import time

root = Path(__file__).resolve().parent.parent / ".vendor" / "libero-lab" / "assets"
commit = "8f1084e3132a39270c3a13ebe37270a43ece2a01"
prefix = "libero/libero/assets/"
base = f"https://raw.githubusercontent.com/Lifelong-Robot-Learning/LIBERO/{commit}/{prefix}"
def fetch(item):
    path, size, sha = item
    target = root / path
    target.parent.mkdir(exist_ok=True, parents=True)
    def valid(data):
        return len(data) == size and hashlib.sha1(f"blob {size}\0".encode() + data).hexdigest() == sha
    if target.is_file() and valid(target.read_bytes()):
        return
    for i in range(3):
        try:
            url = f"https://api.github.com/repos/Lifelong-Robot-Learning/LIBERO/git/blobs/{sha}"
            req = urllib.request.Request(url, headers={"Accept":"application/vnd.github.raw+json"}) if i == 0 else base + path
            with urllib.request.urlopen(req, timeout=40) as response:
                data = response.read(size + 1)
            if not valid(data):
                raise ValueError(f"Unexpected content for {path}")
            target.write_bytes(data)
            return
        except OSError:
            if i == 2:
                print("Failed", path)
                raise
            time.sleep(1)

with concurrent.futures.ThreadPoolExecutor(6) as pool:
    files = json.loads(Path(__file__).with_name("assets.json").read_text())
    list(pool.map(fetch, files))
print("Verified", len(files), "files for the bowl task")
