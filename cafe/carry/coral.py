"""Compare the first divergence of two fixed-grip trials. Recorded video only."""
import numpy as np
from .story import load, label
from .audit import OUT, SOURCE, load_npz
from .contrast import trace
from moving.film import BG, INK, DIM, GREEN, GOLD, BLUE, text, encode, Image, ImageDraw

def main():
    paths=[SOURCE/'runs'/f'{n}.npz' for n in (32,43)]
    recordings=[load_npz(p) for p in paths]
    a,b=recordings
    diff=trace(a,b)
    assert diff['identical_applied_ticks']==194 and diff['first_supervisor_open_s']==8.25
    assert a[0]['final']['clean'] and b[0]['primary']['clean']
    assert a[0]['case']==b[0]['case']=='C0'
    assert any(e['event']=='lost_grip' and e['step']==243 for e in a[0]['events'])
    assert any(e['event']=='clearance_verified' and e['step']==227 for e in b[0]['events'])
    cs=[load(code,'C0')[1] for code in ('P2','P3')]
    def frame(k):
        im=Image.new('RGB',(1160,560),BG)
        dr=ImageDraw.Draw(im)
        text(dr,22,32,'The same cup, two releases',28,INK,True)
        text(dr,1134,33,'π0.5-LIBERO    /    Fixed grip    /    Phase 5',19,DIM,True,'rm')
        tick=k*5
        sec=tick/20
        for i,c in enumerate(cs):
            x=24+i*576
            text(dr,x,84,['Local controller','Local controller + Astra'][i],22,GREEN if i else INK,True)
            im.paste(c.image(k),(x,112))
            y=124
            ix=min(len(c.t)-1,max(tick-1,0))
            end=tick>=len(c.t)
            m=c.modes[ix]
            title,col=label(c,k)
            if end:title=['Unverified landing','Verified clean'][i]
            text(dr,x+274,y,title,21,col,True)
            w=recordings[i][7][ix,-1]
            vals=[('Grip request','Open' if w<0 else 'Close'),('Hand command','Open' if c.a[ix,-1]<0 else 'Close'),
                 ('Cup base',f'{c.t[ix,9]:.0f} mm'),('Tilt',f'{c.aux[ix,0]:.1f}°'),('Beads kept',str(28-int(c.t[ix,13]))+' / 28')]
            for j,(field,value) in enumerate(vals):
                text(dr,x+274,172+j*33,field,17,DIM)
                text(dr,x+528,172+j*33,value if k else '—',18,INK,True,'rm')
            text(dr,x+274,350,'Final frame held' if end else f'{sec:.2f} s',18,DIM)
        for t,title,explanation in [
            (0.,'Both robots start from the same moving scene.','The same local controller tracks the coral cup in both runs.'),
            (5.2,'The grip requests differ. The hand motion still matches.','The controller needs a secure grip before it can carry the cup.'),
            (8.25,'Astra asks to open. The hand stays closed.','The controller waits for the safe zone on the blue table.'),
            (9.7,'At 9.70 s the applied commands first differ.','The supervised hand starts lowering. The other hand continues sideways.'),
            (11.1,'The supervised hand opens at 11.10 s.','Clearance is confirmed at 11.30 s. The hand leaves without touching again.'),
            (12.1,'The other hand loses its grip at 12.10 s.','The cup still lands upright on the blue table.'),
            (13.1,'Both pass the 20-second test. Only one let go deliberately.','The supervised attempt also passed at 12 seconds. This is one matched pair.')]:
            if sec>=t:head,sub=title,explanation
        text(dr,22,425,head,24,INK,True)
        text(dr,22,465,sub,20,DIM)
        text(dr,22,520,'Camera snapshots at 4 Hz    /    Control at 20 Hz    /    Simulation with 28 beads',17,GREEN)
        dr.rectangle((0,553,1159*k/63,559),fill=GREEN)
        return im
    encode(OUT/'coral-cup.mp4',(frame(k) for k in range(64)),1160,560)
if __name__=='__main__':main()
