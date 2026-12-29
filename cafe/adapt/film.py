"""Encode real camera recordings for the interactive comparison.
Renders one tiled clip per scene. Keys and frame limits are in player.json.
To reproduce after the audit: python -m adapt.film. Requires ffmpeg with libx264.
"""
from pathlib import Path
import hashlib,io,json,subprocess,sys,zipfile,csv,os
from PIL import Image
import numpy as np
from .audit import NAMES,LIVE,OUT,CARRY,read,save
D=224
def unpack(src):
    with np.load(src,allow_pickle=False) as x:
        report=json.loads(x['report'].item())
        z=x['jpeg'];ed=x['edges']
        streams=[z[i:j].tobytes()for i,j in zip(ed,ed[1:])]
        meta=[]
        m=x['mode'];a=x['aux'];t=x['trace'];cmd=json.loads(x['decisions'].item())
        for j in range(0,len(m),5):
            meta.append([str(m[j]),int(a[j,1]),round(float(t[j,9]),1),round(float(a[j,0]),1),int(t[j,13]),int(t[j,14])])
        return report,streams,meta,cmd

def atlas(path,tiles):
    cols=7 if len(tiles)>25 else 5
    rows=(len(tiles)+cols-1)//cols
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{cols*D}x{rows*D}',
        '-framerate','4','-i','-','-an','-c:v','libx264','-threads','4','-preset','veryfast','-profile:v','high','-crf','25','-g','12',
        '-movflags','+faststart','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)
    canvas=Image.new('RGB',(cols*D,rows*D),'#172822')
    for frame in range(80):
        for i,series in enumerate(tiles):
            if frame>=len(series):continue
            with Image.open(io.BytesIO(series[frame])) as pic:
                canvas.paste(pic.resize((D,D),Image.Resampling.LANCZOS),((i%cols)*D,(i//cols)*D))
        p.stdin.write(canvas.tobytes())
    p.stdin.close()
    assert p.wait()==0
    return cols

def movies(partial=False,refresh=False):
    dst=LIVE/'preview' if partial else OUT
    dst.mkdir(exist_ok=True)
    shots=read((LIVE if partial else OUT)/'trials.csv')
    prior=read(CARRY/'trials.csv')
    files={}
    for s in NAMES:
        v=[r for r in shots if r['scene']==s]
        if not v:continue
        if not partial:assert len(v)==25
        tiles=[];index=[]
        def add(phase,key,src):
            r,stream,meta,cmd=unpack(src)
            assert r['case']==s and len(stream)==len(meta)
            g=r['code'];law=r['law']
            clearance=next((a['step'] for a in r['events'] if a['event']=='clearance_verified'),0)
            index.append(dict(phase=phase,id=key,c=g,law=law,tile=len(tiles),frames=meta,
                steps=r['final']['steps'],stage=r['final']['clean'],clearance=clearance,
                commands=[[e['used'],e['seen'],e['command']['grip'] if isinstance(e['command'],dict) else 'Waypoints']for e in cmd],
                events=[[e['step']-1,e['event']] for e in r['events'] if e['event'] in ('weigh','verified','hold_passed','lost_grip','place_requested','clearance_verified','release','zone_entered')]))
            tiles.append(stream)
        if s in NAMES[:6]:
            with zipfile.ZipFile(CARRY/'runs.zip') as archive:
                for r in prior:
                    if r['scene']==s:add(5,'old'+r['order'],io.BytesIO(archive.read('runs/%02d.npz'%int(r['order']))))
        for r in v:
            key=r['run'];n=int(key[1:])
            if partial:add(6,key,LIVE/key[0]/'runs'/f'{n:02}.npz')
            else:
                with zipfile.ZipFile(OUT/(key[0]+'.zip')) as archive:add(6,key,io.BytesIO(archive.read(f'runs/{n:02}.npz')))
        path=dst/(s+'.mp4')
        cols=atlas(path,tiles)
        files[s]=dict(cols=cols,rows=index,bytes=path.stat().st_size)
        print(s,len(index),path.stat().st_size,flush=True)
        if partial and s=='B0':break
    save(dst/'player.json',files)
if __name__=='__main__':movies('--partial'in sys.argv)
