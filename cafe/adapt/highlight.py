"""Side-by-side replay of actual 4 fps recordings. Source frames never interpolated."""
from .audit import OUT,LIVE,read
from .story import weighted
from .film import unpack
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import zipfile,subprocess,sys,io

@lru_cache(None)
def font(n,b=False):
    name='Arial Bold' if b else 'Arial'
    suffix='-Bold' if b else ''
    for p in [f'/System/Library/Fonts/Supplemental/{name}.ttf',f'/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf']:
        if Path(p).is_file():return ImageFont.truetype(p,n)
    return ImageFont.load_default(size=n)
def make(dst):
    rows=weighted(dst,read(dst/'trials.csv'))
    sources=[]
    for r in rows:
        key=r['run']
        path=f'runs/{int(key[1:]):02}.npz'
        if dst==LIVE:src=dst/key[0]/path
        else:
            with zipfile.ZipFile(dst/(key[0]+'.zip')) as archive:
                src=io.BytesIO(archive.read(path))
        report,frames,stats,decisions=unpack(src)
        assert report['case']==r['scene'] and report['law']=='fixed' and report['code']=='P3'
        sources.append((frames,stats,decisions))
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720',
        '-framerate','4','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','19','-g','16',
        '-movflags','+faststart','-pix_fmt','yuv420p',str(dst/'weights.mp4')],stdin=subprocess.PIPE)
    modes={'off':'Model control','outside':'Approach','idle':'Waiting','follow':'Following','lower':'Lowering',
           'release':'Opening','withdraw':'Withdrawing','transport':'Carrying','still':'Holding','slip_brake':'Braking',
           'confirm':'Checking grip','align_z':'Aligning','test_lift':'Test lift','safe_stop':'Stopped','rescan':'Rescanning',
           'center':'Centering','fine_align':'Aligning'}
    ink='#162921';teal='#12654f';gray='#42564e';rust='#983a23'
    for n in range(80):
        frame=Image.new('RGB',(1280,720),'#faf9f5')
        d=ImageDraw.Draw(frame)
        def txt(x,y,s,sz,b=False,c=ink):
            d.text((x,y),s,fill=c,font=font(sz,b))
        txt(30,17,'ROBOT MANIPULATION BENCH     /     PHASE 6     /     UNSEEN BOTTLES',17,True,teal)
        txt(30,43,'Same bottle shape, three hidden weights',35,True)
        txt(30,89,'π0.5-LIBERO  +  Astra  +  local controller     /     Fixed grip     /     Recorded simulation at 4 frames per second',20,False,gray)
        txt(1120,48,f'{n/4:05.2f} s',28,True,teal)
        for i,(r,(images,stats,cmds)) in enumerate(zip(rows,sources)):
            x=30+411*i
            j=min(n,len(images)-1)
            mode,fingers,height,angle,beads,commands=stats[j]
            finished=n>=len(images)
            label=('Strict pass' if r['strict']=='1' else 'Incomplete') if finished else modes.get(mode,mode.replace('_',' ').capitalize())
            d.rounded_rectangle([x,134,x+395,642],radius=12,outline='#cfd6cf',fill='white')
            txt(x+14,145,r['true_g']+' g',25,True)
            txt(x+181,147,label,21,True,teal if not finished or r['strict']=='1' else rust)
            with Image.open(io.BytesIO(images[j])) as img:
                frame.paste(img.crop((0,20,256,240)).resize((394,339),Image.Resampling.LANCZOS),(x+1,186))
            value='pending'
            if r['estimate_g'] and float(r['first_weigh_s'])<=n/4:value=str(round(float(r['estimate_g'])))+' g'
            txt(x+14,537,'Wrist estimate   '+value,20,True)
            txt(x+14,569,f'{fingers} fingers touching     /     {angle:.1f}° tilt',19,False,gray)
            txt(x+14,599,('First Astra command at %.2f s'%(cmds[0]['used']/20)) if commands else 'Waiting for Astra',19,False,gray)
        txt(30,659,'The weight labels are for viewers. The wrist measures the load after pickup. A finished attempt holds its last frame.',20,False,gray)
        d.rectangle([30,698,1248,703],fill='#d9dfd9')
        d.rectangle([30,698,30+int(1218*n/79),703],fill=teal)
        p.stdin.write(frame.tobytes())
        if n==32 and dst==LIVE:frame.save(dst/'highlight.jpg',quality=89)
    p.stdin.close()
    assert p.wait()==0
if __name__=='__main__':make(LIVE if '--partial' in sys.argv else OUT)
