from console import *
from PIL import Image
m=live()
a,p,w=frame(m)
print(m)
Image.fromarray(a).save('front.png')
Image.fromarray(w).save('wrist.png')
x,y=m['track']['xy_mm']
q=p[np.hypot(p[:,:,0]-x,p[:,:,1]-y)<50]
if q.size: print(np.percentile(q[:,2],[10,50,90,99,100]))
