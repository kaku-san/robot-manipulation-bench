"""Narrative and paired tables generated from saved observations."""
from .audit import OUT,LIVE,CARRY,NAMES,save,write,read
from .analyze import summ,total,q,num
from .schedule import GROUPS,LABELS
from collections import Counter
import sys, json, numpy as np
from pathlib import Path
import io,zipfile
from PIL import Image,ImageDraw,ImageFont
HUB='https://huggingface.co/kakusanjain/robot-manipulation-bench'
ACT='https://github.com/kaku-san/robot-manipulation-bench-guide/raw/main/adapt.html'
NICK={'pi05':'π0.5-LIBERO','versal9b':'Versal-9B','versal16b':'Versal-16B','direct':'Direct Astra','local':'Local only'}
def rate(rows,k):
    v=[r for r in rows if r[k]!='']
    return f"{total(v,k)}/{len(v)}" if v else '—'
def weighted(dst,triallist):
    triplet=[]
    for c in ['B4','B3','B5']:
        r=next(a for a in triallist if a['setup']=='P3' and a['scene']==c and a['grip']=='fixed')
        triplet.append(r)
    return triplet

def compose(dst):
    def records(key):return read(dst/(key+'.csv'))
    audit=json.loads((dst/'audit.json').read_text())
    partial=dst==LIVE
    allrows=records('trials');paired=records('pairs')
    rows=[r for r in allrows if num(r,'matched')]
    new=[r for r in allrows if r['split']=='unseen']
    familiar=[r for r in allrows if r['split']=='familiar']
    speed=records('speed');mass=records('payload');planner=records('astra')
    cam=records('decisions')
    strict=total(rows,'strict');v=total(rows,'clean20');primary=total(rows,'clean12')
    m={r['scene']:r for r in mass}
    measures=[r for r in allrows if r['estimate_g']]
    estimates=[round(float(m[k]['estimate_median'])) for k in ('B4','B3','B5')]
    estimates_text=', '.join(str(n) for n in estimates)
    force_data=[r for r in allrows if r['tracked']=='1']
    states=[r for r in planner if r['first_close_s']!='' and r['first_decision_s']!='']
    with_cmd=[r for r in planner if r['received']=='1']
    age=q([r['age_ms'] for r in with_cmd])
    assisted=[r for r in allrows if r['group']=='3']
    minimal=[r for r in allrows if r['group']=='6']
    alone=[r for r in allrows if r['group']=='5']
    direct=[r for r in allrows if r['group']=='4']
    ntime=next(v for v in speed if v['model']=='versal9b')
    lines={}
    lines['lead']=(f'On the {len(paired)} matched attempts, clean transfers by 20 seconds went from {total(paired,"p5_clean20")} to {v}. '
        f'Of {len([a for a in rows if a["tracked"]=="1"])} eligible attempts, {total(paired,"p5_strict")} passed the strict release check in Phase 5 and {strict} in Phase 6. At the 12-second deadline, clean transfers went from {total(paired,"p5_clean12")} to {primary}.')
    lines['mass']=(f'The wrist produced {len(measures)} first estimates in {len(force_data)} tracked attempts, with a median absolute error of '
        f'{q([r["abs_error_g"]for r in measures]):.1f} g. The estimate comes from controller code. '
        'We cannot tell from an accurate reading alone whether Astra used it.')
    lines['speed']=(f'Versal-9B used a CUDA graph for the action decoder, reducing median batch time by a factor of {float(ntime["ratio"]):.1f}. '
        'In a single preflight check the largest position difference was 4.0 mm. Versal-16B could not capture its decoder graph. Its second option differed by 11.1 mm, above our 6 mm tolerance, so we kept its original path. π0.5 kept the same inference engine.')
    lines['planner']=(f'At least one decision reached {len(with_cmd)} of {len(planner)} assigned trials. '
        f'Of {len(states)} trials with both a decision and a closing command, {total(states,"first_before_close")} received a decision before the first close. '
        f'The median age of the first command’s source frame was {age/1000:.2f} seconds. '
        f'In {sum(int(r["decisions_with_weight"])>0 for r in planner)} assigned trials, an applied command used an observation that included a wrist estimate. The controller could use that estimate independently.')
    lines['network']=(f'Astra reviewed live camera-derived positions and hand feedback. The simulation ran while it responded. '
        f'After early delays, a second reader forwarded the measurement at the front of a camera packet before the remaining images finished downloading. It provided the first command’s source frame in {total(planner,"early_used")} trials. '
        'This changed network timing during the experiment. Every assigned attempt is counted, including those without a reply.')
    lines['brief']=(f'{sum(int(r["decisions_with_weight"])>0 for r in assisted)} of {len(assisted)} supervised VLA attempts with local control applied a command using an observation that included a weight estimate. '
        f'Across all roles, {len(planner)-len(with_cmd)} of {len(planner)} attempts received no reply.')
    lines['brief_mass']=f'The wrist estimated {estimates_text} g for the 150, 350 and 550 g bottles (medians). A reading requires sustained contact, even if the grip later fails.'
    lines['caption']='At eight seconds, each hand is using π0.5 with Astra, local tracking and fixed grip. The labels show final outcomes and the first wrist estimates. Each recording holds its last frame after stopping.'
    lines['start']='B4' if not partial else 'B0'
    lines['at']=32
    lines['next']='Keep Phase 5 for the original scenes. Next, test a short-lived close request that expires if the fingers drift off center. To test whether Astra responds to weight, ask for a new decision after the wrist measurement and compare it with the local speed rule.'
    save(dst/'story.json',lines)
    print(lines['lead'],lines['brief'],lines['brief_mass'])
    return lines

def picture(dst):
    rows=weighted(dst,read(dst/'trials.csv'))
    W=1200;H=398
    out=Image.new('RGB',(W,H),'#172822')
    draw=ImageDraw.Draw(out)
    def font(n):
        for p in ('/System/Library/Fonts/Supplemental/Arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
            if Path(p).is_file():return ImageFont.truetype(p,n)
        return ImageFont.load_default(size=n)
    for col,r in enumerate(rows):
        key=r['run'];p=f'runs/{int(key[1:]):02}.npz'
        if dst==LIVE:src=LIVE/key[0]/p
        else:
            with zipfile.ZipFile(OUT/(key[0]+'.zip')) as z:src=io.BytesIO(z.read(p))
        with np.load(src) as z:
            edges=z['edges'];j=min(len(edges)-2,32)
            im=Image.open(io.BytesIO(z['jpeg'][edges[j]:edges[j+1]].tobytes())).convert('RGB')
        x=col*400
        out.paste(im.crop((0,29,256,235)).resize((396,319),Image.Resampling.LANCZOS),(x+2,2))
        draw.text((x+18,328),r['true_g']+' g  /  '+('Strict pass' if num(r,'strict') else 'Clean' if num(r,'clean20') else 'Incomplete'),fill='white',font=font(24))
        y='Estimate '+str(round(float(r['estimate_g'])))+' g' if r['estimate_g'] else 'No force estimate'
        draw.text((x+18,362),y,fill='#d2e9db',font=font(20))
    out.save(dst/'weight.jpg',quality=92)
if __name__=='__main__':
    dst=LIVE if '--partial' in sys.argv else OUT
    compose(dst);picture(dst)
