"""Reproduce the Phase 3 report and compare it with the previous study.

Run python -m force.audit --pack after recording, or python -m force.audit
--verify to check only the published archives and reproduce the measurements.
"""
from argparse import ArgumentParser
from pathlib import Path
import tempfile,zipfile
from tracking import report, evidence, relay_log
from .breakdown import run as breakdown
from .compare import SOURCE,OUT,BASE,NAMES,paired

def main():
    parser=ArgumentParser()
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--folder',type=Path,default=OUT)
    parser.add_argument('--baseline',type=Path,default=BASE)
    parser.add_argument('--partial',action='store_true')
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--pack',action='store_true')
    group.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    assert __debug__, 'Use the standard interpreter without -O'
    # Reuse the identical measurement and recording logic. Only labels change.
    report.VARIANTS[:]=NAMES
    if not args.verify:
        runs=sorted((args.source/'runs').glob('*.npz'))
        report.analyze(runs,args.folder,final=not args.partial)
        paired(runs,args.folder,args.baseline,final=not args.partial)
        print(breakdown(args.folder))
        relay_log.export(args.source,args.folder)
        if args.pack:evidence.pack(args.folder,args.source,args.partial)
    if args.pack or args.verify:
        evidence.verify(args.folder,args.partial)
        with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(args.folder/'runs.zip') as f:
            root=Path(d)
            for entry in f.namelist():
                path=root/Path(entry).name
                with path.open('xb') as dest:dest.write(f.read(entry))
            (root/'player.json').write_bytes((args.folder/'player.json').read_bytes())
            paired(sorted(root.glob('*.npz')),root,args.baseline,final=not args.partial)
            (root/'decisions.csv').write_bytes((args.folder/'decisions.csv').read_bytes())
            breakdown(root)
            for name in ['supervisor_timing.csv','scoreboard.csv','outcomes.csv','checks.json','events.csv','matched.csv','phase3.csv','holds.csv','stability.csv','retention.csv','speeds.csv','warnings.csv','stability.json','profiles.json','three.csv','triples.csv','forces.csv','effort.csv','travel.csv']:
                if args.partial and not (root/name).exists():continue
                assert (root/name).read_bytes()==(args.folder/name).read_bytes(),name
        print('Matched differences and all event tables reproduced.')
if __name__=='__main__':main()
