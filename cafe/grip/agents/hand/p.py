from console import *
i,x,y,z,a,b,h,t,d,c,l,r,w,s,u,yaw=map(float,sys.argv[1:])
m=live()
assert m['trial']==i
def pt(n,x,y,z,state='close'):
    return [int(n),x,y,z,yaw,0,0,state]
cmd=[pt(t,x,y,h,'open'),pt(d,x,y,z,'open'),pt(c,x,y,z),pt(l,x,y,h),pt(r,a,b,h),pt(w,a,b,z),pt(s,a,b,z,'open'),pt(u,a,b,h,'open')]
send(m,cmd)
print(m)
