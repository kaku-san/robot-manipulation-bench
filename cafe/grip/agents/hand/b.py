from console import *
m=live();r,p,_=frame(m);print(m);print(np.nanpercentile(p[(r[:,:,2]*1.0>r[:,:,0]*1.6)&(r[:,:,2]*1.0>r[:,:,1]*1.15)], [10,50,90],0))
