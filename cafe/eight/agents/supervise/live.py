"""Operator shorthand only. No decision without explicit live input."""
import console as c,time,sys,json
from pathlib import Path
base=c.base; here=base/'supervise'
state=here/'operator.json'
seen,keys=json.loads(state.read_text()) if state.exists() else ([],[])
def save():state.write_text(json.dumps([seen,keys]))
def name(p,m):
    return p.relative_to(base).as_posix()+str(m['trial'])
if len(sys.argv)>1:
    for (key,sid),item in zip(keys,sys.argv[1:]):
        if item=='-':continue
        grip={'p':'PICK_PLACE','f':'FOLLOW','o':'OPEN','l':'LATCH','c':'CLOSE'}[item[0]]
        pace=float(item[1:] or 100)/100
        prompt={'o':'Open gripper and reach down to center fingers on the moving object.','l':'Lift the grasped object upright and carry to the blue table.','c':'Close around the object, lift upright and move to the blue table.'}.get(item[0],'Pick up the moving object, lift and hold upright for two seconds, then carry it upright to the stationary blue table and release gently.')
        if c.issue(key,dict(instruction=prompt,pace=pace,grip=grip)):seen.append(sid)
    keys=[];save()
while True:
    if (here/'done').exists() or all((base/k/'supervise'/'done').exists()for k in 'PNX'):
        print('finished');break
    keys=[]
    for p,m in c.frame():
        ident=name(p,m)
        new=ident not in seen
        if not new and (ident+'-load' in seen or m['track'].get('wrist_estimate_g') is None):continue
        if not new:ident+='-load'
        key=c.label(p,m)
        (here/key).write_text(json.dumps([str(p.relative_to(base)),m]))
        keys.append([key,ident])
        print(len(keys),'start' if new else 'load',*c.overview(p,m)[1:])
    if keys:save();break
    time.sleep(.07)
