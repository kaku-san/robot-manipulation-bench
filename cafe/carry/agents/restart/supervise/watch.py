from console import *
a,b,c=map(int,sys.argv[1:])
m=next_frame(a,99999,3600) if not b else live()
if not m:quit()
if b and a==m['trial']:
 i,g,p={
 1:('Center the open fingers around the cup, descend, close firmly and lift slightly. Hold still for two seconds.','FOLLOW',.85),
 2:('Carry the cup upright smoothly over the center of the blue table. Keep the grip secure.','LATCH',.85),
 3:('Move the upright cup to the middle of the blue table, lower gently and release once safely supported.','OPEN',.8),
 4:('Close fingers firmly around the cup and lift slightly, pause to stabilize, then carry upright to the blue table.','CLOSE',.8),
 5:('Grasp the cup securely, lift, hold steady, then transport upright to the center of the blue table and place gently.','FOLLOW',1.0),
 6:('Recenter open gripper over the cup and descend to grasp.','OPEN',.8),
 }[b] if b<7 else ('','',0)
 if i:send(m,dict(instruction=i.replace('cup','capped bottle') if 'bottle' in m['goal'] else i,grip=g,pace=p))
if c:time.sleep(c/10);m=live()
if m:
 t=m["track"];print(m["trial"],m["step"],m["goal"].split(" and")[0],m["xyz_mm"],*[t.get(k) for k in "phase xy_mm velocity_mm_s pad_normal_N hold_seconds braking landing_xy_mm routing inside".split()])
