"""Extend the historical data in charts/ with the two matched LitchiCore runs."""
import csv,sys
from pathlib import Path
from PIL import Image
from .audit import R,read
from .compare import write
sys.path.insert(0,str(R.parent/'charts'))
from build import Page,INK,GREEN,BLUE,TRACK,MUTED,W,S
from summarize import LOCAL

def combine():
    old=read(R.parent/'charts/results.csv')
    output=[dict(**r,platform='original') for r in old]
    for phase,dirname in [(9,'litchi'),(10,'ten')]:
        data=read(R.parent/dirname/'results/trials.csv')
        for code,name in LOCAL.items():
            for split,cohort,n in [('new','new100',100),('anchor','repeat18',18)]:
                for kind,object_name in [('', 'both'),('bottle','bottle'),('coffee','cup')]:
                    rows=[r for r in data if r['split']==split and r['arm']==code and (not kind or r['kind']==kind)]
                    assert len(rows)==(n//2 if kind else n)
                    def count(key):return sum(int(r[key]) for r in rows)
                    output.append(dict(phase=phase,code=code,setup=name,grip='local policy',cohort=cohort,
                            object=object_name,attempts=len(rows),lifted=count('lift'),clean20=count('clean20'),
                            strict=count('strict'),strict_eligible=len(rows),reused_from_phase7=0,platform='LitchiCore'))
    write(R/'results/phases.csv',output)
    return output

def chart(rows):
    p=Page(1540)
    # Reuse the verified first eight columns of the archival chart.
    img=Image.open(R.parent/'charts/phase-by-model.png')
    p.image.paste(img.crop((0,218,W,890)).resize((W*S,672*S)),(0,218*S))
    p.title('MOVING CAFÉ    /    PHASES  01–10','How reliably did the robot transfer each item?',
        'Read the two panels separately. The lower panel uses more scenes and a stricter release check.')
    p.text(52,935,'09–10    /    SAME 100 SCENES',22,'mono',GREEN)
    p.text(1388,935,'50 bottles + 50 cups per controller',23,'sans',MUTED,'r')
    p.text(52,978,'Only local policies ran here. The model names identify the source of extra training examples.',24,'sans',MUTED)
    group={(int(r['phase']),r['platform'],r['code'],r['object']):r for r in rows if r['cohort']=='new100'}
    fields=[(9,'original','both','Mac · P9'),(9,'LitchiCore','both','LitchiCore · P9'),(10,'LitchiCore','both','LitchiCore · P10'),(10,'LitchiCore','bottle','Bottles'),(10,'LitchiCore','cup','Cups')]
    p.text(52,1055,'Controller or training source',24,'bold')
    for j,(phase,platform,kind,label) in enumerate(fields):
        x=448+190*j
        p.text(x+86,1035,label,22,'bold',GREEN if j<3 else BLUE,'m')
        p.text(x+86,1066,'Verified / 100' if j<3 else 'P10 verified / 50',19,'sans',MUTED,'m')
        for i,(key,name) in enumerate(LOCAL.items()):
            y=1091+60*i
            if j==0:p.text(52,y+23,'Local' if key=='local' else name,24,'bold' if not i else 'sans',limit=365)
            r=group[phase,platform,key,kind]
            val=int(r['strict'])
            p.box(x,y,172,46,TRACK,5)
            p.box(x,y,172*val/int(r['attempts']),46,'#9cd8bf' if j<3 else '#afcfea',5)
            p.text(x+157,y+23,val,26,'bold',INK,'r')
    p.rule(1408)
    p.text(52,1448,'Verified means a clean landing, a deliberate release and no further finger contact through the recorded end.',23,'sans',MUTED,limit=1330)
    p.text(52,1490,'Compare the two LitchiCore columns to assess the cup change. The Mac also differs in solver, software and hardware.',23,'sans',MUTED,limit=1330)
    p.image.resize((W,1540),Image.Resampling.LANCZOS).save(R/'results/phase-by-model.png')

if __name__=='__main__':chart(combine())
