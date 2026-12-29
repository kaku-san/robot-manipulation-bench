"""Create labeled, synchronized replays from saved simulator JPEGs. Each tile
freezes after its final recorded frame. No trajectory interpolation or synthetic movement.
"""
from .audit import *
from seven.film import unpack
from PIL import Image,ImageDraw,ImageFont
import subprocess,os
D=224; S=254
INK='#172822';TEAL='#16634f';PALE='#eef3ec';GRAY='#405951'
def font(size,bold=False):
    names=['/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',
           'DejaVuSans'+('-Bold' if bold else '')+'.ttf']
    for n in names:
        try:return ImageFont.truetype(n,size)
        except OSError:pass
    return ImageFont.load_default()
def atlas(path,scene,tiles):
    w,h=5*D,3*S
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}',
        '-framerate','4','-i','-','-an','-c:v','libx264','-threads','4','-preset','veryfast','-profile:v','high','-crf','23','-g','8',
        '-movflags','+faststart','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)
    canvas=Image.new('RGB',(w,h),INK);pen=ImageDraw.Draw(canvas)
    title=font(24,True);body=font(15);small=font(13,True)
    def label(y,s,face=body,tone=PALE):pen.text((14,y),s,fill=tone,font=face)
    label(18,'PHASE 08     /     '+scene,small,'#a4d9c3')
    label(50,'Bottle' if scene[0]=='B' else 'Coffee cup',title)
    label(88,'New scene' if scene in NAMES[12:] else 'Repeat scene')
    label(130,'All use the same grip',body)
    label(151,'and tracking controller.',body)
    label(2*S+20,'Read across',title)
    label(2*S+59,'Base   /   Base + Astra')
    label(2*S+83,'Tuned   /   Tuned + Astra')
    label(2*S+130,'Each view stops at the')
    label(2*S+151,'last recorded frame.')
    label(2*S+200,'4 frames per second',small,'#a4d9c3')
    faces={'P':'π0.5','N':'9B','X':'16B'}
    for c,frames,slot,src in tiles:
        x,y=slot[0]*D,slot[1]*S
        text='Local only' if c=='L' else faces[c[0]]+'   '+('Tuned' if c[1]=='T' else 'Base')+(' + Astra' if c[2]=='3'else '')
        pen.rectangle([x,y,x+D-1,y+29],fill=TEAL if c=='L'or c[1]=='T' else GRAY)
        pen.text((x+8,y+7),text,fill='white',font=small)
        pen.text((x+D-29,y+7),src,fill='#dbf3e7',font=small)
    for frame in range(80):
        pen.rectangle([0,185,D-1,245],fill=INK)
        label(195,'%05.2f s'%(frame/4),title,'#a4d9c3')
        for c,series,(col,row),src in tiles:
            if frame>=len(series):continue
            with Image.open(io.BytesIO(series[frame])) as pic:
                canvas.paste(pic.resize((D,D),Image.Resampling.LANCZOS),(col*D,row*S+30))
        p.stdin.write(canvas.tobytes())
    p.stdin.close()
    assert p.wait()==0
def make(scene,records,dest,streams):
    tiles=[];book={}
    for c in ORDER:
        v=next(v for v in records if v['scene']==scene and v['condition']==c)
        src=v['source'];key=v['run']
        raw=streams[src,key[0]].read(f'runs/{int(key[1:]):02}.npz')
        r,images,meta,cmd=unpack(io.BytesIO(raw))
        assert r['case']==scene and r['initial']==v['initial']
        pos=(0,1) if c=='L' else (1+2*int(c[1]=='T')+int(c[2]=='3'),'PNX'.index(c[0]))
        tiles.append((c,images,pos,src))
        book[c]=dict(x=pos[0]*D,y=pos[1]*S+30,frames=len(images),states=meta,decisions=[
          [q['used'],q['command']['grip'],q['command']['pace']] for q in cmd])
    path=dest/(scene+'.mp4')
    atlas(path,scene,tiles)
    print(scene,path.stat().st_size,flush=True)
    return book
def run():
    records=a.read(OUT/'matrix.csv')
    book={}
    with contextlib.ExitStack() as stack:
        streams={(phase,k):stack.enter_context(zipfile.ZipFile(d/(k+'.zip'))) for phase,d in [('P7',SEVEN),('P8',OUT)]for k in GROUPS}
        for scene in NAMES:book[scene]=make(scene,records,OUT,streams)
    a.save(OUT/'player.json',dict(tile=D,fps=4,scenes=book))
if __name__=='__main__':run()
