from pilot import *
t=int(sys.argv[1]);s=-1
while 1:
 m=next_frame(t,s,600)
 if m['trial']!=t:observe(t,400);break
 s=m['step'];a=m['track']
 print(s,a['phase'],a['xy_mm'],np.round(m['xyz_mm']),round(m['gap_mm']),m['fingers'])
