"""Make five-way replays from captured synthetic video frames.
Requires ffmpeg, Pillow and NumPy. Run after carry.audit, no inference needed.
"""
import argparse, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from moving.film import Clip,text,INK,BG,DIM,GREEN,GOLD,BLUE
from tracking.report import MODELS,SCENES
from .audit import SOURCE as DEFAULT,OUT
NAMES=['Original timing','Timing fix','Local controller','Local + Astra','Direct Astra + grip']

def badge(c,k):
    if 5*k>=len(c.t) or k==79:
        r=c.r['final']
        ev={v['event'] for v in c.r['events']}
        if r['clean'] and c.r['tracked'] and 'clearance_verified' not in ev:
            return ('Clean after slip' if ev & {'lost_grip','lost_lowering'} else 'Clean, unverified'),GOLD
        for event,label in [('clean','Clean delivery'),('placed','Placed with loss or tilt'),('dropped','Fell off the table'),
                          ('stable_lift','Held level, no delivery'),('lifted','Lift, no delivery'),('grasped','Contact, no lift')]:
            if r[event]:return label,GREEN if event=='clean' else GOLD
        return 'No two-finger contact',GOLD
    if not k:return 'Start',DIM
    i=k*5-1
    if c.t[i,13]:return f'{int(c.t[i,13])} beads lost',GOLD
    if c.t[i,12]>=1:return 'Settling on target',GREEN
    if c.r['tracked']:
        held,brake,cap,*_=c.r['motion'][i]
        if any(e['event']=='clearance_verified' and e['step']<=i+1 for e in c.r['events']):return 'Clearance logged',GREEN
        if brake:return 'Slip warning • brake',GOLD
        if cap==0:return f'Holding still {held/20:.1f} s',BLUE
        if cap:
            if c.r['landing'][i][6]:return 'Inside landing zone',GREEN
            if c.r['landing'][i][5]:return 'Tracking destination',BLUE
            return 'Awaiting travel',DIM
        events=[e for e in c.r['events'] if e['step']<=i+1]
        if events:
            state=events[-1]['event']
            if state=='verified':return ('Grip verified' if events[-1]['attempt']==1 else 'Retry verified'),GREEN
            if state=='two_pads':return 'Testing grip',BLUE
            if state in ('rescan','target_found'):return 'Looking again',GOLD
            if state in ('no_target','retry_limit'):return 'Recovery stopped',GOLD
            if state in ('lost_grip','probe_failed','lost_lowering','no_pinch'):return 'Reopening',GOLD
            if state=='close_requested':return ('Retrying' if events[-1]['attempt']>1 else 'Closing'),BLUE
            if state=='place_requested':return 'Lowering',BLUE
            if state=='release':return 'Releasing',BLUE
    if c.t[i,11]:return 'Lift recorded',BLUE
    if c.t[i,10]:return 'Two fingers touched',BLUE
    if c.r['first_command_s']==None or c.r['first_command_s']>k/4:return 'Waiting for a plan',DIM
    return ('Close command' if c.a[i,6]>0 else 'Open command'),DIM

def frame(m,s,cs,k):
    im=Image.new('RGB',(1360,432),BG)
    d=ImageDraw.Draw(im)
    text(d,12,25,MODELS[m]+'    /    '+SCENES[s],24,INK,True)
    text(d,1346,25,f'P5  /  {cs[-1].r["law"].upper()} GRIP  /  SIM     /     {s}      •      {k/4:05.2f} s',17,GREEN,True,'rm')
    d.line((8,48,1352,48),fill='#36544d')
    for j,c in enumerate(cs):
        x=8+j*272
        text(d,x+2,73,NAMES[j],19,INK,True)
        im.paste(c.image(k),(x,96))
        state,col=badge(c,k)
        text(d,x+2,378,state,18,col,True)
        i=min(k*5,len(c.t))-1
        n=int(c.t[i,14])
        agent=('Astra pending' if not n else f'Astra inputs {n}') if j>=3 else 'No Astra'
        if j>=3 and not n and (k==79 or 5*k>=len(c.t)):agent='No Astra input'
        msg='Matched start' if i<0 else f'Base {c.t[i,9]:.0f} mm   /   {agent}'
        text(d,x+2,402,msg,15,DIM)
    d.rectangle((0,426,1359,431),fill='#35504f')
    d.rectangle((0,426,int((k+1)/80*1359),431),fill=GREEN)
    return im

def make(model,root,dest,law):
    codes=[model+str(j) for j in range(4)]+['A']
    clips={}
    for f in sorted((root/'runs').glob('*.npz')):
        c=Clip(f)
        if c.r['code'] in codes and c.r['law'] in ('control',law):clips[(c.r['code'],c.r['case'])]=c
    assert len(clips)==30
    movie=dest/(model+'-'+law+'.mp4')
    enc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1360x432',
        '-r','4','-i','-','-an','-vcodec','libx264','-threads','4','-preset','medium','-crf','26','-g','16',
        '-keyint_min','4','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
    try:
        for s in SCENES:
            cols=[clips[m,s] for m in codes]
            for k in range(80):
                im=frame(model,s,cols,k)
                if model=='P' and law=='adaptive' and s=='C1' and k==39:im.save(dest/'cover.jpg',quality=93)
                enc.stdin.write(im.tobytes())
    finally:enc.stdin.close()
    assert enc.wait()==0
    print(movie,movie.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=DEFAULT)
    p.add_argument('--dest',type=Path,default=OUT)
    p.add_argument('--models',default='PNX')
    opt=p.parse_args()
    opt.dest.mkdir(exist_ok=True,parents=True)
    for m in opt.models:
        for law in ('fixed','adaptive'):make(m,opt.source,opt.dest,law)
