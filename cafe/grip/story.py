"""Three observed views from direct Astra, extracted from the recorded video stream."""
from argparse import ArgumentParser
from PIL import Image, ImageDraw
from moving.film import Clip, text, INK, GOLD, GREEN, BG
from .compare import SOURCE, OUT
from pathlib import Path

def build(source,dest):
    c=Clip(source/'runs/03.npz')
    assert (c.r['case'],c.r['code'])==('B2','A')
    frames=[('retry_started','Second retry',INK),('verified','Passed the grip check',GREEN),('lost_grip','Grip lost',GOLD)]
    strip=Image.new('RGB',(834,320),BG)
    draw=ImageDraw.Draw(strip)
    for i,(event,title,color) in enumerate(frames):
        tick=next(e['step']-1 for e in c.r['events'] if e['event']==event and e['attempt']==3)
        frame=int(tick/5+.5)
        x=12+i*277
        strip.paste(c.image(frame),(x,10))
        text(draw,x,285,title,17,color,True)
        text(draw,x,304,f'Camera at {frame/4:.2f} s',13,'#b5cbc4')
    strip.save(dest/'story.jpg',quality=93)

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--source',type=Path,default=SOURCE)
    p.add_argument('--dest',type=Path,default=OUT)
    args=p.parse_args()
    build(args.source,args.dest)
