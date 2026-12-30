"""Build an annotated side-by-side viewing copy of actual simulator frames."""
import csv, sys, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'charts'))
from build import face, GREEN, INK, PAPER, MUTED
from litchi.plan import ARMS

def txt(d,x,y,s,sz=20,color=INK,bold=False):
    d.text((x,y),s,font=face(sz//2,'bold' if bold else 'sans'),fill=color,anchor='lm')

def encode(dest,width,height):
    return subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s',f'{width}x{height}','-r','10','-i','pipe:0','-an','-c:v','libx264','-preset','fast',
             '-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)

def decode(f):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(f),
                    '-pix_fmt','rgb24','-f','rawvideo','pipe:1']),dtype='uint8').reshape(-1,256,256,3)

def draw_frame(rows,title,subtitle,labels,note,t,arrays):
    im=Image.new('RGB',(1440,720),PAPER)
    d=ImageDraw.Draw(im)
    txt(d,40,38,'LITCHICORE    /    MOVING CAFÉ                                    SIMULATION  •  10 FPS',18,GREEN,True)
    txt(d,40,93,title,40,INK,True)
    txt(d,40,140,subtitle,24,MUTED)
    n=len(rows)
    size=400 if n==2 else 260
    start=40 if n==5 else 295
    spacing=275 if n==5 else 450
    top=222 if n==2 else 263
    for j,(row,label,frames) in enumerate(zip(rows,labels,arrays)):
        x=start+spacing*j
        done=t>=len(frames)-1
        txt(d,x,top-28,label,22,INK,True)
        img=Image.fromarray(frames[min(t,len(frames)-1)])
        im.paste(img.resize((size,size),Image.Resampling.LANCZOS),(x,top))
        if done:
            summary=('Verified' if int(row['strict']) else 'Clean only' if int(row['clean20']) else 'No lift' if not int(row['lift']) else 'Failed transfer')
            txt(d,x,top+size+25,summary+'   /   End',20,GREEN if int(row['strict']) else '#9c401c',True)
        else:
            txt(d,x,top+size+25,f'{t/10:04.1f} s',20,MUTED)
    txt(d,40,687,note,21,INK)
    return im

def movie(rows,target,poster):
    clips = [
        ('C09  /  A 95 mm cup','Same local controller. The updated hand aims closer to the rim.',
        ['Phase 9  ·  replay','Phase 10  ·  scored run'],['replay-019-local','trial-019-local'],
        'Each view holds its last frame when the attempt ends. The cup contains 28 movable beads.'),
        ('B09  /  Five clean landings, one verified release','Watch the withdrawal. The score checks whether the hand opens deliberately and stays clear.',
        ['Local','Public skills','+ π0.5 examples','+ 9B examples','+ 16B examples'],['trial-018-'+a for a in ARMS],
        'The model names identify demonstration sources. All five controllers run locally on the simulation worker.'),
        ('C09  /  All five controllers finish','The same height rule applies to all five. This single scene illustrates the change.',
        ['Local','Public skills','+ π0.5 examples','+ 9B examples','+ 16B examples'],['trial-019-'+a for a in ARMS],
        'A verified result requires a clean landing and a controlled release without another touch.')]
    enc=encode(target,1440,720)
    for title,subtitle,labels,keys,note in clips:
        data=[rows[k] for k in keys]
        arrays=[decode(R/'videos'/r['video']) for r in data]
        for t in range(max(map(len,arrays))+15):
            im=draw_frame(data,title,subtitle,labels,note,t,arrays)
            if len(keys)==2 and t==68:im.save(poster,quality=90)
            enc.stdin.write(im.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
if __name__=='__main__':
    rows={Path(r['video']).stem:r for f in ['trials','replays'] for r in csv.DictReader((R/'results'/(f+'.csv')).open())}
    movie(rows,R/'comparison.mp4',R/'cover.jpg')
