"""Make a matched filmstrip and MP4 from recorded camera data at the same elapsed time."""
from pathlib import Path
from .audit import SCHEDULE, SOURCE, OUT, SCENES, MODELS
from moving.film import Clip, text, BG, GREEN, DIM, INK, GOLD, BLUE, encode
from PIL import Image, ImageDraw
import numpy as np

def load(code,scene):
    stacks=[]
    for law in ('fixed','adaptive'):
        n=SCHEDULE.index((code,scene,law))+1
        for phase in ('land','carry'):
            p=SOURCE.parent/phase/'runs'/f'{n:02}.npz'
            clip=Clip(p)
            with np.load(p,allow_pickle=False) as z:
                clip.modes=z['mode'];clip.aux=z['aux']
            assert (clip.r['code'],clip.r['case'],clip.r['law'])==(code,scene,law)
            stacks.append(clip)
    assert len(set(c.r['initial'] for c in stacks))==1
    return stacks

def title(code):
    if code=='A':return 'Direct Astra + local'
    return MODELS[code[0]]+' + local'+(' + Astra' if code[1]=='3' else '')

def label(c,j):
    final=c.r['final']
    pos=min(len(c.t),j*5)
    clear=next((v['step'] for v in c.r['events'] if v['event']=='clearance_verified'),None)
    if pos>=len(c.t) or j>=79:
        if final['clean']:
            if clear is None:return 'Clean · unverified',GOLD
            if c.aux[clear:,1].any():return 'Clean · touched again',GOLD
            return 'Clean · no retouch',GREEN
        if final['tipped']:return 'Tipped',GOLD
        if final['lost']:return 'Beads lost',GOLD
        return 'No clean transfer',GOLD
    if pos==0:return 'Start',DIM
    if c.t[pos-1,13]:return 'Beads lost',GOLD
    if clear and pos>=clear:return 'Clearance logged',BLUE
    m=c.modes[pos-1]
    return dict(transport='In transit',lower='Lowering',slip_brake='Slip warning',
       release='Opening',still='Stationary check',safe_stop='Stopped',
       test_lift='Checking lift',idle='Awaiting command').get(m,m.replace('_',' ').capitalize()),INK

def frame(cs,j):
    code=cs[0].r['code']
    im=Image.new('RGB',(1152,456),BG)
    d=ImageDraw.Draw(im)
    text(d,20,29,SCENES[cs[0].r['case']]+'    /    '+title(code),24,INK,True)
    text(d,1132,29,f'{j/4:.2f} s   /   20 s',21,GREEN,True,'rm')
    for k,c in enumerate(cs):
        x=16+284*k
        color=GREEN if k%2 else DIM
        text(d,x,71,'Phase '+str(4+k%2)+'   /   '+c.r['law']+' grip',18,color,True)
        im.paste(c.image(j),(x,92))
        msg,col=label(c,j)
        text(d,x,375,msg,19,col,True)
        i=min(len(c.t),j*5)-1
        note='Same initial image' if i<0 else f'{round(c.t[i,9])} mm high   ·   {round(c.aux[i,0])}° tilt'
        text(d,x,406,note,16,DIM)
    d.rectangle((0,450,round(1151*j/80),455),fill=GREEN)
    return im

def main():
    scenes=[('A','B1'),('P3','C0')]
    records=[load(c,s) for c,s in scenes]
    frame(records[0],70).save(OUT/'story.jpg',quality=95)
    encode(OUT/'two-transfers.mp4',(frame(cs,j) for cs in records for j in range(80)),1152,456)

if __name__=='__main__':main()
