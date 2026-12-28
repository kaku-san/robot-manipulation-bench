"""Only pinned public data. Credentials stay outside the GPU job."""
from pathlib import Path
from hashlib import sha256
import json, time, sys
from huggingface_hub import hf_hub_download, snapshot_download

OWNER = "kakusanjain/robot-manipulation-bench"
BASE = "950418d9a91524e7e9338194746dbca4ae1b8b09"

def check(p,digest):
    h=sha256()
    with p.open("rb") as f:
        while b:=f.read(8<<20): h.update(b)
    if h.hexdigest()!=digest:raise ValueError("Checksum mismatch: "+p.name)

def assets():
    for name,d in (("skill-check/coefficients.npz","c8302c77a6d15dc989208209b22c786831d8c367527e9ca027d48ffb51dc1e7a"),
                   ("series/adapter.safetensors","30158e726b4a8df0c9f7b417e51609fdf79c8137795afd2546c2db69c543c207")):
        p=hf_hub_download(OWNER,name,revision=BASE,token=False,local_dir=".")
        check(Path(p),d)

def get(name):
    meta=json.loads(Path("moving",name+".json").read_text())
    d=Path("checkpoints",name)
    snapshot_download(meta["model"],revision=meta["revision"],local_dir=d,token=False,max_workers=4)
    for f,(n,h) in meta["files"].items():
        if (d/f).stat().st_size!=n:raise ValueError(f)
        check(d/f,h)

if __name__=="__main__":
    for name in sys.argv[1:]:
        for retry in range(3):
            try:
                if name=="assets":assets()
                else:get(name)
                Path(name+".verified").touch()
                print("VERIFIED",name,flush=True)
                break
            except Exception as e:
                print("FETCH_RETRY",name,type(e).__name__,str(e)[:220],flush=True)
                time.sleep(3)
        else:Path(name+".failed").touch()
