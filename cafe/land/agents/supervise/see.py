from console import *
t=int(sys.argv[1])
m=live()
if not m or m['trial']!=t:raise SystemExit('expired')
if len(sys.argv)>2:
 send(m,dict(instruction=sys.argv[2],grip=sys.argv[3],pace=float(sys.argv[4])))
print(m['trial'],m['step'],m.get('track'),m.get('routing'),m.get('force'))
