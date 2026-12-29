import console as c,io,contextlib,time,sys,pickle
from pathlib import Path
state=Path('opstate')
seen,keys=pickle.loads(state.read_bytes()) if state.exists() else (set(),[])
if len(sys.argv)>1:
    s=' '.join(sys.argv[1:])
    for i,item in enumerate(s.strip().split()):
        if item=='-':continue
        code=item[0]
        grip={'p':'PICK_PLACE','f':'FOLLOW','o':'OPEN','l':'LATCH','c':'CLOSE'}[code]
        pace=float(item[1:] or 100)/100
        prompt={'o':'Open gripper and reach down to center fingers on the moving object.','l':'Lift the grasped object upright and carry to the blue table.','c':'Close around the object, lift upright and move to the blue table.'}.get(code,'Pick up the moving object, lift and hold upright for two seconds, then carry it upright to the stationary blue table and release gently.')
        result=c.issue(keys[i],dict(instruction=prompt,pace=pace,grip=grip))
        if code=='p' and result:seen.add(result)
    time.sleep(.12)
while True:
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):c.show(700,seen)
    lines=buf.getvalue().splitlines()
    if lines==['finished']:print('finished');break
    if lines==['waiting']:print('waiting',flush=True);continue
    keys=[]
    for line in lines:
        k,_,row=line.partition(' ')
        keys.append(k)
        print(len(keys),row,flush=True)
    state.write_bytes(pickle.dumps((seen,keys)))
    break
