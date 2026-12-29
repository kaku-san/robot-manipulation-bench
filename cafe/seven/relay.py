"""Start the private observation and result clients immediately after submission."""
from pathlib import Path
import subprocess,sys,time,os
from .schedule import GROUPS
def run():
    key=sys.argv[1]
    assert key in GROUPS
    offset=int(sys.argv[sys.argv.index('--offset')+1]) if '--offset' in sys.argv else 0
    root=Path('../work/seven')/key
    if offset:root=root/('restart'+str(offset))
    for role in ('hand','supervise'):
        (root/role).mkdir(exist_ok=True,parents=True)
        (root/role/'ready').touch()
    (root/'runs').mkdir(exist_ok=True,parents=True)
    def command(mod):return [sys.executable,'-Bu','-m','seven.'+mod,key]
    if '--submit' in sys.argv:
        subprocess.run(command('launch')+['--submit',str(offset)],check=True)
    assert (root/'job').is_file()
    children=[]
    try:
        for mod in ('early','backup','client'):
            log='relay0' if mod=='client' else mod
            with (root/(log+'.log')).open('a') as fd:
                children.append(subprocess.Popen(command(mod)+[str(offset)],stdout=fd,stderr=subprocess.STDOUT))
        rc=children[-1].wait()
        if rc:raise RuntimeError('Check relay log')
        print('Saved',key,len(list((Path('../work/seven')/key/'runs').glob('*.npz'))))
    finally:
        for p in children:
            if p.poll() is None:p.terminate()
        for p in children:p.wait()
if __name__=='__main__':run()
