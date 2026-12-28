from console import *
m=live()
trial,x,y,z,X,Y,*opt=map(float,sys.argv[1:])
if trial!=m['trial']:raise SystemExit("expired")
lift,approach,down,grasp,up,travel,lower,yaw=(opt+[100,13,11,8,42,56,11,0][len(opt):])
def point(n,a,b,c,g='close'):
    return [int(n),a,b,c,yaw,0,0,g]
send(m,[point(approach,x,y,z+90,'open'),point(down,x,y,z,'open'),point(grasp,x,y,z),point(up,x,y,z+lift),point(travel,X,Y,z+lift),point(lower,X,Y,z+10),point(60,X,Y,z+10,'open')])
print(m)
