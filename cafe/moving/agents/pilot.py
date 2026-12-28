from console import *
def see(n=0,s=999):
 m=next_frame(n,s,900)
 print(m)
 analyze(m)
def analyze(m):
 r,d,w=frame(m)
 print(d.shape)
 x,y,z=d.astype(float).transpose(2,0,1)
 mask=(abs(x)<505)&(abs(y)<505)&(z>7)&(z<170)
 pts=d[mask]
 if not len(pts):return
 k=np.floor(pts[:,:2].astype(float)/30).astype(int)
 un,c=np.unique(k,axis=0,return_counts=True)
 good={tuple(a):b for a,b in zip(un,c) if b>=3}
 groups=[]
 while good:
  a,b=good.popitem()
  g=[a]
  for i,j in g:
   for l in range(i-1,i+2):
    for h in range(j-1,j+2):
     if (l,h) in good:
      b+=good.pop((l,h));g.append((l,h))
  groups.append((b,g))
 for b,g in sorted(groups,reverse=True)[:8]:
  if b<8:break
  a=np.array(g)
  f=((k>=a.min(0))&(k<=a.max(0))).all(1)
  v=pts[f].astype(float)
  q=np.percentile(v,[1,99],axis=0)
  print(b,q.astype(int).tolist(),q.mean(0).round(1),r[mask][f].mean(0).astype(int))
def go(cmd):
 m=live()
 print(m['trial'],m['step'])
 send(m,cmd)
if __name__=='__main__':see(*map(int,sys.argv[1:]))
def pick(x,y,z,u,v,a=0,t=17,h=145,b=0,d=0):
 cmd=[]
 def pt(t,x,y,z,c='open',a=a):cmd.append([t,float(x),float(y),float(z),a,0,0,c])
 pt(t,x,y,h)
 pt(9,x,y,z)
 pt(10,x,y,z,'close')
 pt(12,x,y,h,'close')
 pt(31,u,v,h,'close',a+b)
 pt(11,u,v,z+d+4,'close',a+b)
 pt(8,u,v,z+d+4,'open',a+b)
 pt(12,u,v,h,'open',a+b)
 go(cmd)
def track():
 m=live()
 for i in range(4):
  r,d,w=frame(m)
  x,y,z=d.astype(float).transpose(2,0,1)
  v=d[(x>-300)&(y<-80)&(z>10)&(z<160)]
  if len(v):print(m['seconds'],np.percentile(v,[1,99],axis=0).astype(int))
  if i<3:m=next_frame(m['trial'],m['step'])
