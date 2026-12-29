"""Six starts per setup. Each matched pair alternates which effort runs first."""
def trials(code):
    for i in range(6):
        if code!='A' and code[-1] in '01':
            yield i,'control'
        else:
            laws=['fixed','adaptive']
            if (i+(0 if code=='A' else 'PNX'.index(code[0])+int(code[-1])))%2:
                laws.reverse()
            for law in laws:yield i,law

def schedule():
    for code in ['A']+[m+n for m in 'PNX' for n in '0123']:
        for i,law in trials(code):
            yield code,('B' if i<3 else 'C')+str(i%3),law
