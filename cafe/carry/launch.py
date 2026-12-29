"""No model training. Only start an explicitly requested, price-gated private GPU job."""
import io,zipfile,subprocess,re,sys,base64,ast
from pathlib import Path
FILES="""cafe.py lessons.py skill.py cafetest/__init__.py cafetest/direct.py four/__init__.py four/scenes.py four/baseline.py
standard/pi05.py standard/pi05_setup.sh standard/pi05_requirements.txt
benchmark/__init__.py benchmark/setup.py benchmark/portable.py benchmark/worker.py benchmark/geometry.py
benchmark/guided.py benchmark/live_bridge.py benchmark/supervise.py benchmark/adapter.py
moving/__init__.py moving/bridge.py moving/race.py moving/environment.py moving/server.py moving/policy.py
moving/infer.py moving/download.py moving/worker.sh moving/versal9b.json moving/versal16b.json
tracking/__init__.py tracking/control.py force/__init__.py force/guard.py force/servo.py land/__init__.py land/guard.py carry/__init__.py carry/schedule.py carry/race.py carry/guard.py carry/server.py carry/worker.sh""".split()
def run():
    resume='--resume77' in sys.argv
    timeout='26m' if resume else '60m'
    suffix='restart/' if resume else ''
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            path=Path(name)
            if path.is_symlink():raise ValueError
            if name.endswith('.py'):ast.parse(path.read_text())
            elif name.endswith('.sh'):subprocess.run(['bash','-n',name],check=True)
            z.write(path)
    payload=base64.b64encode(f.getvalue()).decode()
    print('Simulation package',len(payload),'bytes. RTX PRO 6000 max',timeout,'at $2.75/h.',flush=True)
    assert len(payload)<128000
    if sys.argv[1:] not in (['--submit'],['--resume77','--submit']):return
    if resume:
        files=Path('../work/carry/runs')
        assert {p.name for p in files.glob('*.npz')}=={f'{i:02}.npz' for i in range(1,78)}
    dest=Path('../work/carry')/suffix/'job'
    if dest.exists():raise RuntimeError('One job already registered')
    hf=str(Path(sys.executable).with_name('hf'))
    rate=subprocess.check_output([hf,'jobs','hardware','--format','agent'],text=True)
    if [l.split('\t')[-1] for l in rate.splitlines() if l.startswith('rtx-pro-6000\t')]!=['$2.75']:raise RuntimeError('Rate changed')
    boot="import base64,io,os,sys,tempfile,zipfile;os.environ['CARRY_OFFSET']=sys.argv[2];os.chdir(tempfile.mkdtemp());zipfile.ZipFile(io.BytesIO(base64.b64decode(sys.argv[1]))).extractall();os.execl('/bin/bash','bash','carry/worker.sh')"
    res=subprocess.run([hf,'jobs','run','--detach','--flavor','rtx-pro-6000','--timeout',timeout,'--expose','8000','--name','clean-transfers-phase5','python:3.12-slim-bookworm','python','-c',boot,payload,str(77 if resume else 0)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    ids=set(re.findall(r'(?:id=|/jobs/[^/ ]+/)([0-9a-f]{24})\b',res.stdout))
    if len(ids)!=1:sys.exit(res.stdout.replace(payload,'[code]')[-590:])
    jid=ids.pop()
    with dest.open('x') as o:o.write(jid+'\n')
    print('Registered',jid,flush=True)
if __name__=='__main__':run()
