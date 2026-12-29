"""Generate the matched counts for the published study and the offline viewer."""
from .audit import *

HF='https://huggingface.co/kakusanjain/robot-manipulation-bench'
GIT='https://github.com/kaku-san/robot-manipulation-bench-guide'
def link(text,slug):return f'[{text}]({HF}/resolve/main/eight/results/{slug})'
def compare():
    rows=a.read(OUT/'matrix.csv')
    timings=a.read(OUT/'timing.csv');stats=load(OUT/'audit.json');fits=load(OUT/'fits.json')
    diag=a.read(OUT/'diagnostics.csv');motion=a.read(OUT/'motion.csv')
    cost=load(OUT/'cost.json')
    same=a.read(OUT/'pairs.csv')
    by={(r['condition'],r['scene']):r for r in rows}
    assert len(by)==234
    def sub(c,s='new',kind='both'):
        return [v for v in rows if v['condition']==c and (s=='all' or s==v['subset'])and (kind=='both'or v['kind']==kind)]
    def hits(c,s='new',m='strict',kind='both'):
        return sum(int(r[m])for r in sub(c,s,kind))
    def fraction(c,s='new',m='strict',kind='both'):
        return f'{hits(c,s,m,kind)}/{len(sub(c,s,kind))}'
    def score(c,s='new'):
        return f"{fraction(c,s)} ({hits(c,s,'clean20')} clean)"
    def matrix(s):
        table=['| Motion model | Base | Base + Astra | Tuned | Tuned + Astra |','| --- | ---: | ---: | ---: | ---: |']
        for k in GROUPS:
            table.append('| '+LABELS[k]+' | '+' | '.join(score(k+f,s)for f in ('B2','B3','T2','T3'))+' |')
        return '\n'.join(table)
    def pair(l,r,s='new',m='strict'):
        x=[p for p in same if p['left']==l and p['right']==r and(s=='all' or s==p['subset'])]
        assert len(x)==len(sub(r,s))
        field=m+'_change'
        wins=[p['scene']for p in x if int(p[field])==1]
        losses=[p['scene']for p in x if int(p[field])==-1]
        return wins,losses
    def changes(s,axis):
        p=[v for v in same if v['subset']==s and v['axis']==axis]
        if axis=='supervision':p=[v for v in p if v['right'][1]=='T']
        return (sum(v['strict_change']=='1'for v in p),sum(v['strict_change']=='-1'for v in p),sum(v['strict_change']=='0'for v in p))
    def count(v,field):return sum(int(r[field]or 0)for r in v)
    def allscore(s,cols):
        return [sum(hits(k+g,s)for k in GROUPS)for g in cols]
    tb,ab,tt,at=allscore('new',['B2','B3','T2','T3'])
    b0,b1,t0,t1=allscore('repeat',['B2','B3','T2','T3'])
    nw,nl,ne=changes('new','tuning');rw,rl,re=changes('repeat','tuning')
    aw,al,ae=changes('new','supervision')
    wf=sorted([k for k in ORDER if k!='L' and k[1]=='T'],key=lambda k:(-hits(k),-hits(k,'new','clean20')))
    best=wf[0];val=hits(best)
    winners=[name(k) for k in wf if hits(k)==val]
    lead=f"On the six new starts, local control alone verified {hits('L')} releases. The highest tuned score was {val}/6 with "+' and '.join(winners)+'.'
    learned=f"On the new scenes, tuning gained {nw} verified releases, lost {nl} and left {ne} outcomes unchanged across 36 matched pairs. On the 12 repeat scenes, it gained {rw} and lost {rl} across 72 pairs. Each comparison holds the model family and supervision setting fixed."
    times=[r for r in rows if r['astra']=='1'and r['source']=='P8']
    before=count(times,'first_before_close');both=sum(bool(r['first_close_s']) and bool(r['first_decision_s']) for r in times)
    early=statistics.median(float(r['first_decision_s'])for r in times if r['first_decision_s'])
    astra=f"Astra reached {stats['received']} of the 72 assigned runs. Its first response took a median of {early:.2f} seconds. It arrived before the first close in {before} of {both} runs with both events. On the new scenes, adding Astra to tuned models gained {aw} verified releases and lost {al} in 18 paired attempts. These are three models facing the same six objects."
    latency=f"Across {stats['ticks']:,} controller ticks, {stats['late']} started over 50 ms late. Of those, {stats['late_model_ticks']} came from model runs. The controller-only runs overlapped model loading and training. The local control repeated its earlier grasp, lift, landing and release outcomes on {stats['local_repeated']}/12 scenes."
    dollars=f"Estimated Hugging Face GPU use was ${cost['estimated_usd']:.2f} for three RTX PRO 6000 workers at $2.75 per hour, including setup, training and evaluation. The combined time cap was 87 GPU minutes. Local processing and the existing Astra subscription are excluded."
    diagtop='| Setup | Repeat | New | All 18 | New bottles | New cups |\n| --- | ---: | ---: | ---: | ---: | ---: |'
    for c in ORDER:
        diagtop+='\n| '+name(c)+' | '+' | '.join([fraction(c,'repeat'),fraction(c),fraction(c,'all'),fraction(c,kind='bottle'),fraction(c,kind='cup')])+' |'
    tables=[]
    ptable=['| Model | Base → tuned | Change with Astra | Tuned alone → tuned + Astra |','| --- | --- | --- | --- |']
    for k in GROUPS:
        def cell(l,r):
            win,loss=pair(k+l,k+r)
            return 'Gained '+(', '.join(win)or 'none')+' · Lost '+(', '.join(loss)or 'none')
        ptable.append('| '+LABELS[k]+' | '+' | '.join([cell('B2','T2'),cell('B3','T3'),cell('T2','T3')])+' |')
    fit=['| Model | Weights fitted | Error before → after | Median prediction | Hand path difference |','| --- | ---: | ---: | ---: | ---: |']
    for k in GROUPS:
        f=fits[k];first=f['velocity_mse_before'];last=f['selected']['validation_mse']
        med=float(next(m for m in timings if m['condition']==k+'T2')['median_prediction_ms'])
        delta=statistics.median(float(m['hand_path_rms_mm'])for m in motion if m['model']==GROUPS[k])
        fit.append(f"| {LABELS[k]} | {f['trainable']:,} | {first:.4f} → {last:.4f} | {med:.0f} ms | {delta:.1f} mm |")
    detail=['| Setup | Grasp | Lift | Held | Reached | Clean | Verified | Cups with loss |','| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for k in ORDER:
        detail.append('| '+name(k)+' | '+' | '.join(str(hits(k,m=q))for q in ['grasp','lift','hold','arrived','clean20','strict'])+' | '+str(sum(int(r['spill'])>0 for r in sub(k)))+'/3 |')
    print('NEW',matrix('new'),'\nREPEAT',matrix('repeat'),'\n',learned,astra,sep='\n')
    return dict(main=lead,new=matrix('new'),repeat=matrix('repeat'),full=diagtop,pairs='\n'.join(ptable),fit='\n'.join(fit),
       stages='\n'.join(detail),learning=learned,astra=astra,timing=latency,cost=dollars,
       local_new=score('L'),local_prev=score('L','repeat'),local_all=score('L','all'),gain=[nw,nl,ne],super=[aw,al,ae],
       pools=[[tb,ab,tt,at],[b0,b1,t0,t1]],moved=count(motion,'first_raw_changed'),**stats)
if __name__=='__main__':a.save(LIVE/'counts.json',compare())
