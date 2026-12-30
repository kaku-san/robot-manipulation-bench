"""Public data only. No authentication, model inference or paid endpoints."""

import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
import httpx

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".cache"
DYN = "rsj2003/libero-dynamic-strict-nonbenchmark-1800"
REV = "f9948de07267dfea9c59f9644cb8e0329574e51c"
PICK = "Rakeshdharan56/pick_robosuite"
PICK_REV = "a7223397c0d0105d9e0c682491584cb8eb0a5820"
PICK_FILE = "data/chunk-000/file-000.parquet"
SUITES = ("libero_10", "libero_goal")
LOCK = HERE / "sources.csv"


def sources(cache=CACHE):
    yield "pick", PICK, PICK_REV, PICK_FILE
    for suite in SUITES:
        prefix = f"pi05_raw/{suite}/"
        meta = prefix + "meta/episodes.jsonl"
        yield suite, DYN, REV, meta
        for line in (cache / meta).read_text().splitlines():
            r = json.loads(line)
            if any(word in r["tasks"][0] for word in ("wine bottle", "mug")):
                yield (
                    suite,
                    DYN,
                    REV,
                    prefix + "data/chunk-000/episode_%06d.parquet" % r["episode_index"],
                )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(cache=CACHE):
    with LOCK.open() as f:
        lock = {r["path"]: r for r in csv.DictReader(f)}
    count = 0
    for suite, repo, rev, path in sources(cache):
        r = lock[path]
        if (
            repo != r["repo"]
            or rev != r["revision"]
            or sha(cache / path) != r["sha256"]
        ):
            raise ValueError(f"Wrong version or file contents for {path}")
        count += 1
    if count != len(lock) or count != 228:
        raise RuntimeError("Incomplete release")
    return count


def fetch():
    with httpx.Client(follow_redirects=True, timeout=90) as client:

        def download(args):
            suite, repo, rev, path = args
            dest = CACHE / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                for attempt in range(5):
                    try:
                        response = client.get(
                            f"https://huggingface.co/datasets/{repo}/resolve/{rev}/{path}"
                        )
                        response.raise_for_status()
                        if (
                            path.endswith(".parquet")
                            and response.content[-4:] != b"PAR1"
                        ):
                            raise ValueError("Invalid parquet")
                        tmp = dest.with_suffix(".partial")
                        tmp.write_bytes(response.content)
                        tmp.replace(dest)
                        break
                    except (httpx.HTTPError, ValueError):
                        if attempt == 4:
                            raise RuntimeError(f"Failed to download {path}") from None
                        time.sleep(2**attempt)
            return dict(repo=repo, revision=rev, path=path, sha256=sha(dest))

        # Stage manifests before the generator enumerates the task records.
        for suite in SUITES:
            download((suite, DYN, REV, f"pi05_raw/{suite}/meta/episodes.jsonl"))
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = []
            for i, row in enumerate(pool.map(download, list(sources())), 1):
                rows.append(row)
                if i % 25 == 0:
                    print("Downloaded or cached", i, flush=True)
    if not LOCK.exists():
        with LOCK.open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return verify()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--offline", action="store_true")
    print("Files checked", verify() if p.parse_args().offline else fetch())
