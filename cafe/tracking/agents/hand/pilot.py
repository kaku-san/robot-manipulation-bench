from console import *
from PIL import Image

def observe(n=-1,s=-1):
    m=next_frame(n,s,600)
    print(m)
    rgb,xyz,w=frame(m)
    Image.fromarray(rgb).save('look.png')
    r,g,b=rgb[...,:3].astype(float).transpose(2,0,1)
    p=xyz[(b>r*1.35)&(b>g*1.1)&(b>55)&(abs(xyz[...,2])<10)]
    if len(p): print('blue',len(p),np.round(np.percentile(p,[5,50,95],axis=0)))
    return m

def go(t,X,Y,h=None,base=2,delay=24):
    m=live()
    if m['trial']!=t: return print('expired',m)
    a=m['track']
    x,y=a['xy_mm']
    u,v=a.get('velocity_mm_s') or (0,0)
    x+=.55*u;y+=.55*v
    x=max(-490,min(490,x));y=max(-490,min(490,y))
    H=a['height_mm']
    if h is None:h=round(H*.55)
    high=h+45
    cmd=[]
    def add(d,i,j,k,c=1):cmd.append([d,round(i),round(j),round(k),0,0,0,'close' if c else 'open'])
    add(16,x,y,H+45,0)
    add(10,x,y,h,0)
    add(delay,x,y,h)
    add(10,x,y,high)
    add(5,x,y,high)
    D=np.hypot(X-x,Y-y)
    for f,d in zip([.08,.32,.68,.92,1],[.15,.22,.26,.22,.15]):
        add(max(4,round(d*D/10)),x+f*(X-x),y+f*(Y-y),high)
    add(6,X,Y,high)
    add(13,X,Y,h+15)
    add(6,X,Y,h+base)
    add(7,X,Y,h+base,0)
    add(12,X,Y,high+30,0)
    send(m,cmd)
    print('sent',m['step'],x,y,h,X,Y,sum(i[0] for i in cmd))
if __name__=='__main__':
    if sys.argv[1]=='g':go(*map(int,sys.argv[2:]))
    else:observe(*map(int,sys.argv[1:]))
