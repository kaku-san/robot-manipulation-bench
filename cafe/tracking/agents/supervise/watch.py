from console import *
t=0
root.joinpath("ready").touch()
while True:
 m=next_frame(t,10000000,2400)
 t=m['trial']
 print(m)
 while True:
  s=input()
  if s=='n':break
  m=live()
  if not m or m['trial']!=t: break
  if s:
   g,p,i=s.split(' ',2)
   send(m,dict(instruction=i,grip=dict(c='CLOSE',o='OPEN',l='LATCH',f='FOLLOW')[g],pace=float(p)))
  print(m['step'],m.get('track'))
