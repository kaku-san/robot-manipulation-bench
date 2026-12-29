"""Six frozen references, 36 tuned attempts and 12 fresh base controls per GPU."""
from seven.schedule import GROUPS,role
def lane(k):
    j=list(GROUPS).index(k)
    for i in range(j,18,3):yield 'L',i,False
    # Interleave familiar and new pairs. Alternate whether the tuned model goes first.
    for b in range(6):
        fresh=12+((b+j)%6)
        pairs=[(b,True),(b+6,True),(fresh,True),(fresh,False)]
        if (b+j)%2:pairs[2:]=pairs[2:][::-1]
        flags=[2,2,3,3,2,3,2,3]
        if j==1:flags=[2,3,2,2,3,2,3,3]
        if j==2:flags=[2,2,2,3,3,3,3,2]
        if b%2:flags=[5-f for f in flags]
        by={2:iter(pairs),3:iter(pairs)}
        for f in flags:
            i,active=next(by[f])
            yield k+str(f),i,active
