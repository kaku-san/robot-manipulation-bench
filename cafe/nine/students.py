"""Run public and teacher variants with the registered, unchanged paired runner."""
import argparse
from .run import run, ROOT

ARMS=('skills','student_pi','student_9b','student_16b')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=2,choices=range(1,6))
    p.add_argument('--arms',nargs='+',choices=ARMS,default=ARMS)
    p.add_argument('--output',type=type(ROOT),default=ROOT/'.runs')
    p.add_argument('--limit',type=int)
    args=p.parse_args()
    for arm in args.arms:
        args.arm=arm
        run(args)

if __name__=='__main__':
    main()
