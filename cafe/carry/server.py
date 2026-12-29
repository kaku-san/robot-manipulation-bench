"""Sequential, no-pause trials. Waiting for a human or a model is allowed only between scenes."""
from pathlib import Path
import traceback, time, os
from moving.bridge import Mail
from moving.policy import Policy
from .race import test
from .schedule import trials

def ready(name):
    stop=time.monotonic()+540
    while not Path(name+'.verified').is_file():
        if Path(name+'.failed').exists() or time.monotonic()>stop:
            print('UNAVAILABLE',name);return False
        time.sleep(1)
    return True

class ResumeMail(Mail):
    def start(self,role):
        state=super().start(role)
        state.seq+=77
        return state

def run():
    resume=os.getenv('CARRY_OFFSET')=='77'
    mail=ResumeMail() if resume else Mail()
    mail.serve()
    def series(code,policy=None):
        role='hand' if code=='A' else 'supervise' if code.endswith('3') else ''
        if role and role not in mail.ready:
            mail.stage='waiting for '+role
            print('WAITING FOR',role,flush=True)
            end=time.monotonic()+240
            while role not in mail.ready:
                if time.monotonic()>end:
                    print("NO CONNECTION",code);return
                time.sleep(.25)
        for j,(i,law) in enumerate(trials(code)):
            if resume and code=='N3' and j<5:continue
            mail.stage=code+str(i)+"/"+law
            print('TRIAL',mail.stage,flush=True)
            try:test(code,i,mail,policy,law=law)
            except Exception:
                print("ERROR",code,i,flush=True)
                traceback.print_exc()
                if policy and policy.proc.poll() is not None:raise
        print("COMPLETE",code,flush=True)
    if not resume:series('A')
    for name,prefix in [('pi05','P'),('versal9b','N'),('versal16b','X')]:
        if resume and prefix=="P":continue
        if not ready(name):continue
        policy=None
        try:
            print("LOAD",name)
            policy=Policy(name)
            policy.warm()
            for suffix in ("3" if resume and prefix=="N" else "0123"):
                series(prefix+suffix,policy)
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
