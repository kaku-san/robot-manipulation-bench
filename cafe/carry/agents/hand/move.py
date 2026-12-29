from console import *
t,*points=sys.argv[1:]
m=live()
assert m["trial"]==int(t)
cmd=[]
for p in points:
 n,x,y,z,g,*angles=p.split(',')
 cmd.append([int(n),float(x),float(y),float(z),*(list(map(float,angles))+[0]*3)[:3],{'o':'open','c':'close'}[g]])
send(m,cmd)
print(m)
