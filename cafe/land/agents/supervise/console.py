"""Local sensor and command interface. The observer sees no model labels or task scores."""
import json,os,time,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent

def live():
    f=root/"live.json"
    if f.is_file():return json.loads(f.read_bytes())

def frame(meta):
    with np.load(root/(meta["key"]+".npz"),allow_pickle=False) as v:
        return v["rgb"],v["xyz"],v["wrist"]

def send(meta,command):
    key=meta["key"]
    tmp=root/("tmp-"+key)
    tmp.write_text(json.dumps(dict(key=key,trial=meta["trial"],command=command),allow_nan=False))
    tmp.replace(root/("send-"+key+".json"))

def next_frame(after=0,step=-1,timeout=200):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if (root/"done").exists():raise SystemExit("finished")
        m=live()
        if m and (m["trial"]>after or (m["trial"]==after and m["step"]>step)) and time.time()-m["local_received"]<1.6:return m
        time.sleep(.03)
    raise SystemExit("no fresh frame yet")
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=='send':
        data=json.loads(sys.argv[3])
        m=live()
        if not m or m['trial']!=int(sys.argv[2]):raise SystemExit('trial expired')
        send(m,data)
        print(m['trial'],m['step'])
    else:
        m=next_frame(*map(int,sys.argv[1:]))
        print(json.dumps(m))
