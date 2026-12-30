"""Same 100 scoring scenes and 18 repeat checks, paired by object and policy."""
ARMS = ('local','skills','student_pi','student_9b','student_16b')
def blocks():
    # Keep all five arms together for every bottle/cup pair.
    return [tuple((i,arm) for arm in ARMS for i in (j,j+1))
            for j in range(18,118,2)]+[tuple((i,arm) for arm in ARMS for i in (j,j+3))
            for j in (0,1,2,6,7,8,12,13,14)]
