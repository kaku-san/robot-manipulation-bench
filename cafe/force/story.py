"""Three observed views from direct Astra, extracted from the recorded video stream."""
from argparse import ArgumentParser
from PIL import Image, ImageDraw
from moving.film import Clip, text, INK, GOLD, GREEN, BG
from .compare import SOURCE, OUT
from pathlib import Path

def build(source,dest):
    c=Clip(source/'runs/05.npz')
    assert (c.r['case'],c.r['code'])==('C1','A')
    frames=[(12.,'Holding the cup',GREEN),(17.5,'Opening blocked',INK),(19.75,'Still in the fingers',GOLD)]
    strip=Image.new('RGB',(834,320),BG)
    draw=ImageDraw.Draw(strip)
    for i,(seconds,title,color) in enumerate(frames):
        frame=int(seconds*4)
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
