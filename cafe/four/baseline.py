"""Condition A alone. Fixed recipe from the earlier six runs, applied to a new scene using depth."""
import numpy as np
from scipy.optimize import least_squares
def fixed(rgb,p,kind):
    # Search all of the source table, rather than the earlier narrow pixel box.
    tiled=p[(p[:,:,1]<-45)&(p[:,:,2]>6)&(p[:,:,2]<250)&(abs(p[:,:,0])<328)&(p[:,:,1]>-345)]
    top=np.percentile(tiled[:,2],98)
    xy=tiled[(tiled[:,2]<top*.66)&(tiled[:,2]>top*.15),:2]
    guess=[*np.median(xy,axis=0),np.ptp(xy[:,1])/2]
    fit=least_squares(lambda v:np.linalg.norm(xy-v[:2],axis=1)-v[2],guess,loss='soft_l1')
    x,y=map(round,fit.x[:2])
    z=135 if kind=='bottle' else 50
    D=182
    def pt(n,b,c,f):return [n,x,b,c,0,0,0,f]
    approach=[pt(28,y,204,'open'),pt(4,y,194,'open')] if kind=='bottle' else [pt(26,y,176,'open'),pt(6,y,139,'open')]
    return approach+[pt(24,y,z,'open'),pt(12,y,z,'open'),pt(10,y,z,'close'),
       pt(26,y,z+78,'close'),pt(4,y,z+78,'close'),pt(9,y+22,z+78,'close'),
       pt(35,round(y+(D-y)*.62),z+78,'close'),pt(19,D-18,z+78,'close'),
       pt(7,D,z+78,'close'),pt(18,D,z+25,'close'),pt(9,D,z+1,'close'),
       pt(4,D,z+1,'close'),pt(15,D,z+1,'open'),pt(16,D,230 if kind=='bottle' else 150,'open')]
