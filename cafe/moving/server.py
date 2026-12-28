"""Sequential, no-pause trials. Waiting for a human or a model is allowed only between scenes."""
from pathlib import Path
import traceback, time, os
from .bridge import Mail
from .policy import Policy
from .race import test,SUPERVISED

def ready(name):
    stop=time.monotonic()+540
    while not Path(name+'.verified').is_file():
        if Path(name+'.failed').exists() or time.monotonic()>stop:
            print('UNAVAILABLE',name);return False
        time.sleep(1)
    return True

def run():
    mail=Mail()
    mail.serve()
    def series(code,policy=None):
        role='hand' if code=='B' else 'supervise' if code in SUPERVISED else ''
        if role and role not in mail.ready:
            mail.stage='waiting for '+role
            print('WAITING FOR',role,flush=True)
            end=time.monotonic()+240
            while role not in mail.ready:
                if time.monotonic()>end:
                    print("NO CONNECTION",code);return
                time.sleep(.25)
        for i in range(6):
            mail.stage=code+str(i)
            print('TRIAL',mail.stage,flush=True)
            try:test(code,i,mail,policy)
            except Exception:
                print("ERROR",code,i,flush=True)
                traceback.print_exc()
                if policy and policy.proc.poll() is not None:raise
        print("COMPLETE",code,flush=True)
    groups=[('pi05','CD'),('versal9b','EFGH'),('versal16b','IJ'),('versal4b','LM')]
    if os.getenv('VERSAL_RESUME')=='1':
        groups=groups[1:]
    else:
        series('A')
        if ready('assets'):series('K')
        series('B')
    for name,pairs in groups:
        mail.stage="loading "+name
        if not ready(name):continue
        policy=None
        try:
            print("LOAD",name)
            policy=Policy(name)
            policy.warm()
            for code in pairs:
                if code=='G':
                    if not Path('assets.verified').is_file():break
                    print('ATTACH',name)
                    policy.send({'tune':True})
                    policy.warm()
                series(code,policy)
        except Exception:
            traceback.print_exc()
            print('GROUP_ERROR',name)
        finally:
            if policy:policy.close()
    mail.stage="complete"
    mail.done=True
    print("FINISHED",len(mail.results))
    mail.finish.wait(300)
    print("CLOSED")
if __name__=="__main__":run()
