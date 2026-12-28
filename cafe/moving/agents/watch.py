from console import *
t,s=map(int,sys.argv[1:3])
if len(sys.argv)>3:
 m=live()
 if m and m['trial']==t:
  send(m,json.loads(sys.argv[3]))
  if s!=999:s=m['step']
m=next_frame(t,s,1800)
print(json.dumps(m))
