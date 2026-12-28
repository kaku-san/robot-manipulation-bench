"""Create a strip of matched original camera frames from the published archives."""
import csv, io, json, zipfile
from PIL import Image,ImageDraw
from moving.film import text,INK,BG,GREEN,GOLD
from .audit import PREV,OUT
from .schedule import schedule
import numpy as np

def run():
    result=json.loads((OUT/'interpretation.json').read_text())
    key=result['start']
    tick=result['at']
    k=min(79,round(tick/5))
    old=json.loads((PREV/'player.json').read_text())['clips'][key]['row']['order']
    code,s=key.split('-')
    sources=[(PREV,old,'Phase 3 · Adaptive')]+[(OUT,list(schedule()).index((code,s,law))+1,'Phase 4 · '+law.title()) for law in ('fixed','adaptive')]
    image=Image.new('RGB',(1248,288),BG);d=ImageDraw.Draw(image)
    for j,(path,n,label) in enumerate(sources):
        with zipfile.ZipFile(path/'runs.zip') as z,np.load(io.BytesIO(z.read(f'runs/{n:02}.npz')),allow_pickle=False) as a:
            r=json.loads(a['report'].item());assert r['code']+'-'+r['case']==key
            m=min(k,len(a['edges'])-2);i=min(k*5,len(a['trace']))-1
            frame=Image.open(io.BytesIO(a['jpeg'][slice(*a['edges'][m:m+2])].tobytes())).convert('RGB')
            # Same crop and scale for the three scenes.
            img=frame.crop((0,43,256,205)).resize((396,250),Image.Resampling.LANCZOS)
            x=10+416*j
            image.paste(img,(x,33));text(d,x+4,17,label,19,INK,True)
            text(d,x+390,17,f'{m/4:.2f} s',16,GREEN,True,'rm')
    image.save(OUT/'story.jpg',quality=95)
if __name__=='__main__':run()
