"""Blind terminal for one or multiple authenticated live feeds. No task scores."""
from pathlib import Path
import time,json,sys
role=Path(__file__).resolve().parent.name
base=Path(__file__).resolve().parents[1]
def frame():
    for path in sorted(base.glob('**/'+role+'/live.json')):
        m=json.loads(path.read_bytes())
        if time.time()-m['local_received']<1.65:
            yield path.parent,m

def label(p,m):
    return m['key'][:8]
def overview(p,m):
    d=m['track']
    return [label(p,m),m['step'],m['applied'],int(m['assisted']),m['goal'].split('the ')[1].split(' and')[0],d['phase'],m['xyz_mm'],m['gap_mm'],d.get('xy_mm'),d.get('velocity_mm_s'),d['height_mm'],d.get('aim_z_mm'),d['destination_mm'],d.get('inside'),d.get('stationary_passed'),d.get('wrist_estimate_g'),m['force_change_N']]
def send(p,m,command):
    key=m['key']
    f=p/('draft-'+key)
    f.write_text(json.dumps(dict(trial=m['trial'],key=key,command=command),allow_nan=False))
    f.replace(p/('send-'+key+'.json'))
def show(timeout=160,after=None):
    stop=time.monotonic()+timeout
    while time.monotonic()<stop:
        if (base/role/'done').exists():print('finished');return
        rows=list(frame())
        if rows and (after is None or any((p,m['trial']) not in after for p,m in rows)):
            for p,m in rows:
                print(*overview(p,m))
                (base/role/label(p,m)).write_text(json.dumps([str(p.relative_to(base)),m]))
            return
        time.sleep(.06)
    print('waiting')
def issue(key,cmd):
    slot,m=json.loads((base/role/key).read_text());p=base/slot
    if not (p/'live.json').exists() or json.loads((p/'live.json').read_text())['trial']!=m['trial']:
        print('expired');return
    send(p,m,cmd)
    return (p,m['trial'])
if __name__=='__main__':
    show(int(sys.argv[1]) if len(sys.argv)>1 else 160)
