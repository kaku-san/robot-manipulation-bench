"""Create a link for each clip, including failed attempts. Uses the public Hub player."""
from .audit import read,R,ARMS
from .compare import write
from collections import Counter
import hashlib
hub='https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/'

def state(row):
    if int(row['strict']):return 'Verified'
    if int(row['clean20']):return 'Clean only'
    if int(row['spill']):return 'Spill'
    if int(row['dropped']):return 'Drop'
    if int(row['tipped']):return 'Tip'
    if not int(row['grasp']):return 'No grasp'
    if not int(row['lift']):return 'No lift'
    return 'Miss'

def build():
    data,replays,fresh,water=[read(R/'results'/(key+'.csv')) for key in ['trials','replays','holdout','water']]
    def link(r):return '['+state(r)+']('+hub+'videos/'+r['video']+')'
    lines=['# Watch every attempt','',
        '[Start with the 48-second comparison]('+hub+'comparison.mp4) · [Results](README.md) · [Trial table](results/trials.csv) · [Checksums](results/files.csv)','',
        'Each linked result opens its own recording. The clips run at simulated speed. The last frame shows the state after the last command.',
        '','**Verified** means clean delivery and a controlled release with no further finger contact. **Clean only** means a clean delivery without that verification. A miss is any other failed transfer without a more specific label. The trial table retains all flags when more than one thing went wrong.',
        '','[Bottles](#bottles) · [Cups](#cups) · [Repeat scenes](#repeat-scenes) · [Fresh cups](#fresh-cups) · [Earlier controller replays](#earlier-controller-replays) · [Water](#water)','',
        'All five columns use local controllers. The last three names describe examples used to fit timing rules. They do not mean the large model ran live.']
    for heading,split,kind in [('Bottles','new','bottle'),('Cups','new','coffee'),('Repeat scenes','anchor','')]:
        selected=[r for r in data if r['split']==split and (not kind or r['kind']==kind)]
        lines+=['','## '+heading,'','| Scene | Local | Public skills | + π0.5 examples | + 9B examples | + 16B examples |','|---|---|---|---|---|---|']
        for scene in sorted(set(r['scene'] for r in selected)):
            group={r['arm']:r for r in selected if r['scene']==scene}
            lines+=['| '+scene+' | '+' | '.join(link(group[arm]) for arm in ARMS)+' |']
    lines+=['','## Fresh cups','','The previous and revised local controller start from the same view. All 20 pairs are separate from the main 100 scenes.','','| Case | Cup height | Previous | Revised |','|---|---:|---|---|']
    for scene in sorted(set(r['scene'] for r in fresh)):
        a,b=[r for r in fresh if r['scene']==scene]
        assert a['series']=='prior' and b['series']=='revised'
        lines+=[f"| {scene} | {a['height_mm']} mm | {link(a)} | {link(b)} |"]
    lines+=['','## Earlier controller replays','','We recorded these eight additional attempts with Phase 9 settings because the original GPU run saved only scores. Two verification outcomes changed. The benchmark uses the original scores.','','| Scene | Archived verified? | New replay | Phase 10 |','|---|---|---|---|']
    for a in replays:
        b=next(r for r in data if r['scene']==a['scene'] and r['arm']=='local')
        lines+=[f"| {a['scene']} | {['No','Yes'][int(a['archived_strict'])]} | {link(a)} | {link(b)} |"]
    lines+=['','## Water','','[How this works](water/README.md) · [Particle counts](results/water.csv). The water follows a prescribed path. An invalid control excludes the associated fill and cup from spill comparisons.','','| Clip | Fill | Particles lost | Use |','|---|---:|---:|---|']
    fixtures={r['index']:r['id'] for r in read(R.parent/'nine/results/fixtures.csv')}
    for r in water:
        name=r['label']
        view={'still':'Still','pour':'Deliberate pour'}.get(name)
        if not view:
            view=fixtures[str(int(name.split('-')[-2]))]+' · '+('Fixed cup' if name.startswith('rest') else 'Phase 9 replay' if name.startswith('replay') else 'Phase 10')
        url=hub+'water/water-'+name+'-'+r['fill']+'.mp4'
        lines+=[f"| [{view}]({url}) | {r['ml']} mL | {r['lost']} / {r['particles']} | {r['status']} |"]
    text='\n'.join(lines)+'\n'
    for f in R.rglob('*.mp4'):assert hub+f.relative_to(R).as_posix()+')' in text,f
    (R/'VIDEOS.md').write_text(text)
    files=[dict(file=f.relative_to(R).as_posix(),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in sorted(R.rglob('*')) if f.suffix in ('.mp4','.npz')]
    write(R/'results/files.csv',files)
    print(Counter(f['file'].split('.')[-1] for f in files))
if __name__=='__main__':build()
