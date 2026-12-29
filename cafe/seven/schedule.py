"""One worker per VLA. No parallel GPU inference within a worker."""
GROUPS={'P':'pi05','N':'versal9b','X':'versal16b'}
LABELS=['VLA original','VLA timing fix','VLA + local','VLA + local + Astra','Astra + local','Local only','VLA + Astra minimal','VLA + local + script']
def group(c):
    return {'A':4,'L':5}.get(c,int(c[-1]) if len(c)>1 else -1)
def role(c):
    return 'hand' if c=='A' else ('supervise' if group(c) in (3,6) else '')
def lane(prefix):
    k=list(GROUPS).index(prefix)
    # 108 VLA attempts plus 8 direct, 8 local. Stagger supervisor blocks.
    blocks=['36AL0127','0LA13627','A012L367'][k]
    for suffix in blocks:
        c=suffix if suffix in 'AL' else prefix+suffix
        for i in range(12):
            if c in 'AL' and i%3!=k:continue
            laws=['fixed','adaptive'] if group(c) in (2,3,4,5,7) else ['control']
            if (i+(0 if c in 'AL' else k+int(suffix)))%2:laws.reverse()
            for law in laws:yield c,i,law
def schedule():
    for k in GROUPS:yield from lane(k)
