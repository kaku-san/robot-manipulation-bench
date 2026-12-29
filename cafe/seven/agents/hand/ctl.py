from console import *
seen=set()
def act(k,*points):
    cmd=[[t,x,y,z,0,0,0,'open' if g=='o' else 'close'] for t,x,y,z,g in points]
    seen.add(issue(k,cmd))
def fresh():
    show(600,seen)
