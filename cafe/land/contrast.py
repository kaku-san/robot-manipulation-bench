"""Compare paired runs at identical grip settings, with and without supervision."""
from .audit import OUT,SOURCE,SCHEDULE,load_npz,table
from moving.film import Clip,text,BG,GOLD,GREEN,DIM,INK
import io,zipfile,subprocess,argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def trace(a,b):
    r,d,q,t,x,u,p,w,m=a
    s,v,_,j,y,h,_,z,k=b
    n=min(len(t),len(j))
    assert r['law']==s['law'] and r['initial']==s['initial'] and r['code'][0]==s['code'][0]
    def first(mask):
        return next((int(i) for i in np.flatnonzero(mask)),None)
    i=first(np.any(u[:n]!=h[:n],axis=1))
    change=first(np.linalg.norm(t[:n,7:10]-j[:n,7:10],axis=1)>.01)
    diff=first(np.any(w[:n]!=z[:n],axis=1))
    def time(i):return None if i is None else i/20
    def check(row):return int(row['final']['clean'] and any(e['event']=='clearance_verified' for e in row['events']))
    return dict(policy=r['code'][0],scene=r['case'],law=r['law'],overlap_ticks=n,
       first_request_difference_s=time(diff),identical_applied_ticks=i if i is not None else n,
       first_action_difference_s=time(i),first_item_difference_s=time(change),
       solo_mode_at_difference=m[i] if i is not None else '',supervised_mode_at_difference=k[i] if i is not None else '',
       first_supervisor_open_s=next((time(a['used']) for a in v if a['command']['grip']=='OPEN'),None),
       solo_clean=int(r['final']['clean']),supervised_clean=int(s['final']['clean']),
       solo_verified_clean=check(r),supervised_verified_clean=check(s))
def compare(folder):
    pairs=[]
    with zipfile.ZipFile(folder/'runs.zip') as z:
        for c,s,law in SCHEDULE:
            if not c.endswith('2'):continue
            runs=[load_npz(io.BytesIO(z.read('runs/%02d.npz'%(SCHEDULE.index((c[0]+j,s,law))+1)))) for j in '23']
            pairs.append(trace(*runs))
    assert len(pairs)==36
    table(folder/'supervision.csv',pairs)

def movie(folder,source):
    # 20 seconds at native camera cadence plus a short hold on the final comparison.
    codes=[(c,'C2',law) for law in ('fixed','adaptive') for c in ('P2','P3')]
    files=[source/'runs'/('%02d.npz'%(SCHEDULE.index(key)+1)) for key in codes]
    cols=[Clip(f) for f in files]
    rows=[load_npz(f) for f in files]
    assert [(c.r['code'],c.r['case'],c.r['law']) for c in cols]==codes
    enc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1440x618',
        '-r','4','-i','-','-an','-vcodec','libx264','-threads','3','-preset','medium','-crf','21','-g','8','-pix_fmt','yuv420p','-movflags','+faststart',str(folder/'ivory-cup.mp4')],stdin=subprocess.PIPE)
    try:
        for k in range(88):
            sec=min(k/4,20)
            frame=Image.new('RGB',(1440,618),BG);d=ImageDraw.Draw(frame)
            text(d,26,38,'Who asked the hand to open?',34,INK,True)
            text(d,1412,39,f'MuJoCo   /   Ivory cup   /   {sec:05.2f} s',20,DIM,True,'rm')
            for j,label in enumerate(('Fixed grip','Adaptive grip')):
                left=26+702*j
                d.line((left,80,left+684,80),fill=GREEN,width=2)
                text(d,left,105,label,22,GREEN,True)
            for j,c in enumerate(cols):
                left=26+351*j
                r,dec,q,t,x,u,p,w,m=rows[j]
                text(d,left,141,'π0.5 + Astra' if j%2 else 'π0.5 solo',21,INK,True)
                frame.paste(c.image(min(79,k)).resize((332,332),Image.Resampling.LANCZOS),(left,162))
                tick=min(k*5,len(t))
                done=tick>=len(t)
                f=r['final']
                i=max(0,tick-1)
                events={e['event'] for e in r['events'] if e['step']<=tick}
                req=next((a for a in dec[::-1] if a['used']<tick),None)
                if done:
                    cleared='clearance_verified' in events
                    caption='Verified clean' if f['clean'] and cleared else 'Upright after slip' if f['clean'] else 'No placement'
                    desc=f"{f['elapsed']:.2f} s · {f['lost']} beads lost"
                else:
                    caption=('Fingers clear' if 'clearance_verified' in events else 'Grip lost' if 'lost_grip' in events else 'Opening' if 'release' in events else 'Lowering' if 'place_requested' in events else 'In landing zone' if r['landing'][i][6] else 'Braking' if m[i]=='slip_brake' else 'Carrying' if m[i]=='transport' else 'Holding still' if m[i]=='still' else 'Approach and lift')
                    desc='Requested '+('open' if w[i,6]<0 else 'close')+' · sent '+('open' if u[i,6]<0 else 'close') if tick else 'Start'
                    if j%2 and req:desc='Astra requested '+req['command']['grip'].lower()
                text(d,left,525,caption,21,(GREEN if 'clearance_verified' in events else GOLD if done else INK),True)
                text(d,left,556,desc,17,DIM)
            text(d,26,595,'Same moving start   /   All four runs include the local controller   /   Final frames held',16,DIM)
            d.rectangle((0,612,1439,617),fill='#35504f')
            d.rectangle((0,612,int(sec*1439/20),617),fill=GREEN)
            enc.stdin.write(frame.tobytes())
    finally:enc.stdin.close()
    assert enc.wait()==0
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--dest',type=Path,default=OUT)
    p.add_argument('--video',action='store_true')
    a=p.parse_args()
    if a.video:movie(a.dest,a.source)
    else:compare(a.dest)
