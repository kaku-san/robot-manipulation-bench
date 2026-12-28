from console import *
t,s=map(int,sys.argv[1:3])
if len(sys.argv)>3:
 m=live()
 if m and m['trial']==t:
  send(m,dict(instruction=sys.argv[3],grip=sys.argv[4],pace=float(sys.argv[5])))
  print('sent',m['step'])
  s=m['step']
m=next_frame(t,s,3600)
k=m['track']
print(m['trial'],m['step'],m['goal'],m['applied'],m['xyz_mm'],m['force_change_N'],*[k.get(i) for i in 'phase xy_mm velocity_mm_s aim_z_mm pad_normal_N hold_seconds braking routing landing_xy_mm inside'.split()])
