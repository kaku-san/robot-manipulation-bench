"""Make matched videos from the native 4 fps JPEG frames without regenerating motion."""
from pathlib import Path
from functools import lru_cache
import io,sys,json,subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .report import ROOT,ITEMS,ORDER,DEST,NAMES

ATLAS=DEST/'views'
GROUPS={'four':('ABCDK','Original four + specialized routine'),
        'solo':('CLEGI','VLAs running alone'),
        'supervised':('DMFHJ','VLAs with Astra supervision')}
SHORT=dict(zip('ABCDE'+'FGHIJKLM',['Fixed depth','Astra direct','π0.5','π0.5 + Astra','Versal-9B','9B + Astra','Tuned 9B','Tuned 9B + Astra','Versal-16B','16B + Astra','Learned routine','Versal-4B','4B + Astra']))
BG='#102927';INK='#f8f6ed';DIM='#bbd3ce';GREEN='#9fe8c1';GOLD='#ffc38d';BLUE='#abcff8'
@lru_cache(None)
def font(size,bold):
    for name in ('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf','DejaVuSans'+('-Bold' if bold else '')+'.ttf'):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default(size=size)
def text(d,x,y,word,size=21,color=INK,bold=False,anchor='lm'):
    d.text((x,y),word,font=font(size,bold),fill=color,anchor=anchor)

class Clip:
    def __init__(self,path):
        with np.load(path,allow_pickle=False) as a:
            self.r=json.loads(a['report'].item())
            self.t=a['trace'];self.a=a['actions']
            self.edges=a['edges']
            self.jpeg=a['jpeg'].tobytes()
    def image(self,n):
        k=min(n,len(self.edges)-2)
        return Image.open(io.BytesIO(self.jpeg[self.edges[k]:self.edges[k+1]])).convert("RGB")
    def label(self,n):
        r=self.r;s=r["final"]
        if n*5>=s["steps"]:
            if s['clean']:return "Clean transfer",GREEN
            if r['refusal']:return "No detection",GOLD
            if s['placed']:
                if s['lost']:return f"Placed · {s['lost']} lost",GOLD
                return "Placed · tipped",GOLD
            if s['dropped']:return "Dropped",GOLD
            if s['lost']:return f"{s['lost']} beads lost",GOLD
            if s['lifted']:return "Lifted · no delivery",GOLD
            if s['grasped']:return "Touched · no lift",GOLD
            return "No two-finger grasp",GOLD
        if not n:return "Start",DIM
        j=n*5-1
        if self.t[j,13]:return str(int(self.t[j,13]))+" beads lost",GOLD
        if self.t[j,12]>0:return f"Settling · {int(self.t[j,12])}/10",BLUE
        if r['refusal']:return "No detection",GOLD
        if r['first_command_s'] is None or n*.25<r['first_command_s']:return "Waiting for command",DIM
        if self.t[j,11]:return "Lift recorded",BLUE
        if self.t[j,10]:return "Both fingers touched",BLUE
        return ("Closing" if self.a[j,6]>0 else "Open fingers"),DIM

def collect():
    clips={}
    for path in sorted((ROOT/'runs').glob("*.npz")):
        c=Clip(path)
        clips[c.r['code']+c.r['case']]=c
    return clips

def encode(path,frames,w,h):
    args=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','4','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-threads','4','-crf','18','-g','8','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
        for im in frames:
            assert im.size==(w,h)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('ffmpeg failed')
    print(path.name,path.stat().st_size)

def atlas(clips,code):
    for n in range(80):
        im=Image.new("RGB",(768,512))
        for j,case in enumerate(ITEMS):
            im.paste(clips[code+case].image(n),(j%3*256,j//3*256))
        yield im

def grid(clips,group,part,n):
    codes,title=GROUPS[group]
    im=Image.new('RGB',(1660,1116),BG)
    dr=ImageDraw.Draw(im)
    cat="Bottles" if part==0 else "Cups"
    text(dr,28,41,cat+'   /   '+title,33,INK,True)
    text(dr,1630,39,f"{min(20,.25*n):05.2f} s    /    20 s",28,INK,True,'rm')
    dr.rounded_rectangle((29,77,1631,83),3,fill='#395653')
    if n:dr.rounded_rectangle((29,77,29+round(min(1,n/80)*1602),83),3,fill=GREEN)
    dr.rectangle((988,70,992,90),fill=GOLD)
    text(dr,990,105,"12 s score",16,GOLD,True,"mm")
    for c,code in enumerate(codes):
        x=145+c*300
        text(dr,x+142,141,SHORT[code],25,INK,True,'mm')
        for row,case in enumerate(list(ITEMS)[part*3:part*3+3]):
            y=170+row*297
            clip=clips[code+case]
            if not c:
                text(dr,24,y+83,case,19,DIM,True)
                text(dr,24,y+116,ITEMS[case].split()[0],23,INK,True)
                text(dr,24,y+148,('bottle' if not part else 'cup'),18,DIM)
            frame=clip.image(n).crop((0,8,256,234)).resize((284,251),Image.Resampling.LANCZOS)
            im.paste(frame,(x,y))
            msg,color=clip.label(n)
            text(dr,x+142,y+271,msg,21,color,True,'mm')
    text(dr,27,1083,"Moving tabletop     /     20 control steps per second     /     4 recorded frames per second",19,DIM)
    text(dr,1630,1083,"Finished trials hold the last recorded frame.",19,DIM,False,'rm')
    return im


def paired_frame(clips,case,n):
    im=Image.new('RGB',(970,1580),BG)
    dr=ImageDraw.Draw(im)
    text(dr,30,37,ITEMS[case],34,INK,True)
    text(dr,940,37,f"{min(20,.25*n):05.2f} s    /    20 s",28,INK,True,'rm')
    dr.rounded_rectangle((31,75,939,81),3,fill='#395653')
    if n:dr.rounded_rectangle((31,75,31+round(min(1,n/80)*908),81),3,fill=GREEN)
    dr.rectangle((574,67,578,87),fill=GOLD)
    text(dr,576,103,"12 s",16,GOLD,True,'mm')
    text(dr,30,124,'Controller',21,DIM,True)
    text(dr,393,124,'VLA alone',27,INK,True,'mm')
    text(dr,755,124,'VLA + Astra',27,GREEN,True,'mm')
    for row,(a,b,title,ver) in enumerate([('C','D','π0.5','LIBERO'),('L','M','Versal-4B','Stock'),('E','F','Versal-9B','Stock'),('G','H','Versal-9B','Tuned'),('I','J','Versal-16B','Stock')]):
        y=154+row*273
        text(dr,28,y+87,title,28,INK,True)
        text(dr,29,y+122,ver,23,DIM)
        for col,code in enumerate((a,b)):
            c=clips[code+case]
            x=222+col*362
            frame=c.image(n).crop((0,14,256,234)).resize((272,234),Image.Resampling.LANCZOS)
            im.paste(frame,(x+35,y))
            msg,color=c.label(n)
            text(dr,x+171,y+251,msg,21,color,True,'mm')
    text(dr,30,1544,"Same moving start   /   4 recorded frames per second   /   Final frames held",21,DIM)
    return im

def main():
    clips=collect()
    ATLAS.mkdir(exist_ok=True,parents=True)
    for code in ORDER:
        if not all(code+case in clips for case in ITEMS):continue
        path=ATLAS/(code+".mp4")
        if not path.exists() or "--refresh" in sys.argv:encode(path,atlas(clips,code),768,512)
    for group,(codes,title) in GROUPS.items():
        if not all(code+case in clips for code in codes for case in ITEMS):continue
        path=DEST/(group+'.mp4')
        if path.exists() and "--refresh" not in sys.argv:continue
        grid(clips,group,1,36).save(DEST/(group+'.jpg'),quality=93)
        encode(path,(grid(clips,group,part,n) for part in range(2) for n in range(84)),1660,1116)
    if all(code+case in clips for code in 'CDEFGHIJLM' for case in ITEMS):
        path=DEST/'pairs.mp4'
        if not path.exists() or '--refresh' in sys.argv:
            paired_frame(clips,'C0',36).save(DEST/'pairs.jpg',quality=91)
            encode(path,(paired_frame(clips,case,n) for case in ITEMS for n in range(84)),970,1580)
if __name__=='__main__':main()
