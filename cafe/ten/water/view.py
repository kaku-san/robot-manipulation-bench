"""Draw one frame per SPH sample in a side view centered on the cup base."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from scipy.spatial.transform import Rotation
from ten.watch import txt,encode,decode,INK,GREEN,MUTED,PAPER,R
from ten.audit import read

ROOT=R/'water'

def render(row):
    name=row['label']
    tag='water-'+name+'-'+row['fill']
    src=np.load(ROOT/(tag+'.npz'))
    points,escaped=src['mm'],src['escaped']
    control=name in ('pour','still') or name.startswith('rest-')
    if control:
        qt=Rotation.from_euler('y',np.clip(np.arange(len(points))[:,None]*.1-.5,0,1)*(110 if name=='pour' else 0),degrees=True)
        title='Stationary control' if name!='pour' else 'Deliberate pour   /   110°'
    else:
        angles=np.load(R/'poses'/(name+'.npz'))['pose'][:,[5,6,7,4]]
        qt=Rotation.from_quat(angles[np.minimum(len(angles)-1,np.arange(len(points))*10)])
        orig=decode(R/'videos'/(name+'.mp4'))
        scene=read(R.parent/'nine/results/fixtures.csv')[int(name.split('-')[1])]['id']
        title=('Phase 9 replay' if name.startswith('replay') else 'Phase 10')+'    /    '+scene
    rad=int(row['r_mm'])
    height=int(row['h_mm'])
    count=int(row['particles'])
    ml=float(row['ml'])
    control_only=row.get('status')=='invalid'
    target=ROOT/(tag+'.mp4')
    enc=encode(target,1280,720)
    for j in range(len(points)):
        im=Image.new('RGB',(1280,720),PAPER)
        d=ImageDraw.Draw(im)
        txt(d,44,38,'LITCHICORE    /    ONE-WAY LIQUID REPLAY',20,GREEN,True)
        txt(d,44,92,title,36,INK,True)
        txt(d,44,143,f"{ml:.1f} mL initial fill    ·    {count:,} moving particles    ·    {j/10:.1f} seconds",22,MUTED)
        # Translate with the cup, retain world orientation. The walls have no lid.
        center=np.array([820.,540.]) if not control else np.array([736.,532.])
        def project(points):return qt[j].apply(points)[:,[0,2]]*[3.45,-3.45]+center
        def wall(c):
            lines=project([[-rad,0,height],[-rad,0,6],[rad,0,6],[rad,0,height]])
            d.line(list(map(tuple,lines)),fill=c,width=7)
        if not control:
            im.paste(Image.fromarray(orig[min(j,len(orig)-1)]).resize((400,400)),(46,190))
            txt(d,46,616,'Recorded cup path with beads',21,INK,True)
        else:
            txt(d,46,258,'Control check',25,INK,True)
            txt(d,46,306,'A fixed cup should hold the water.' if name!='pour' else 'A tipped cup should lose water.',21,MUTED)
        mask=points[j,:,0]!=-999
        assert count-int(mask.sum())==escaped[j]
        order=np.argsort(points[j,mask,1])
        xy=project(points[j,mask][order]) if mask.any() else []
        for x,y in xy:
            if 5<x<1270 and 178<y<632:d.ellipse((x-5,y-5,x+5,y+5),fill='#277aab')
        wall(INK)
        txt(d,485,615,'SPH side view',21,GREEN,True)
        txt(d,965,615,f'Escaped   {int(escaped[j])*ml/count:.2f} mL',22,INK,True)
        text='The fluid follows a recorded or prescribed path. It cannot push back on the hand.'
        if control_only:text='Excluded from spill comparisons. The initial fill or matching stationary check lost particles.'
        txt(d,44,677,text,22,'#93321c' if control_only else MUTED)
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
if __name__=='__main__':
    for row in read(R/'results/water.csv'):render(row)
