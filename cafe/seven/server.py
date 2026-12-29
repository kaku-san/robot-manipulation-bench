"""Sequential trials per device. The simulation never waits for a planner mid-trial."""
from pathlib import Path
import os, time, traceback
from .bridge import Mail
from adapt.policy import Policy
from .race import test
from .schedule import GROUPS,lane,role

def run():
    prefix=os.environ['ADAPT_LANE']
    name=GROUPS[prefix]
    mail=Mail();mail.serve()
    start=int(os.environ['ADAPT_START'])
    series=list(lane(prefix))[start:]
    policy=None
    def load():
        until=time.monotonic()+585
        while not Path(name+'.verified').is_file():
            if Path(name+'.failed').is_file() or time.monotonic()>until:raise RuntimeError('Failed to verify '+name)
            time.sleep(1)
        for attempt in range(2):
            mod=None
            try:
                mod=Policy(name)
                mod.warm()
                return mod
            except Exception:
                traceback.print_exc()
                if mod:mod.close()
                if attempt or name=='pi05':raise
                os.environ['ADAPT_EAGER']='1'
    try:
        for k,(code,i,law) in enumerate(series,start):
            if code not in ('A','L') and policy is None:
                mail.stage='loading '+name
                policy=load()
            need=role(code)
            if need:
                mail.stage='camera link '+need
                deadline=time.monotonic()+150
                while need not in mail.ready or time.monotonic()-mail.heartbeat>14:
                    if time.monotonic()>deadline:raise TimeoutError('relay not ready')
                    time.sleep(.2)
            mail.stage=f'{code}/{i}/{law}'
            print('TRIAL',k+1,mail.stage,flush=True)
            test(code,i,mail,policy if code not in ('A','L') else None,law=law)
    finally:
        mail.done=True;mail.stage='complete' if len(mail.results)==len(series) else 'incomplete'
        print(mail.stage,len(mail.results),flush=True)
        if policy:policy.close()
        if mail.results:mail.finish.wait(140)
if __name__=='__main__':run()
