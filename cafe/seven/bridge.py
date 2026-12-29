"""A latest-frame mailbox on the authenticated HF Jobs network. No external code execution."""
import os,io,json,time,threading,hashlib,math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from queue import SimpleQueue
from types import SimpleNamespace
import numpy as np

def dumps(obj):
    return json.dumps(obj,allow_nan=False,default=lambda x:x.item(),separators=(',',':')).encode()

def validate(role,c):
    def num(x):return type(x) in (int,float) and math.isfinite(x)
    if role=="hand":
        assert type(c)==list and 1<=len(c)<=60
        for n,x,y,z,a,b,d,g in c:
            assert type(n)==int and 1<=n<=400
            assert all(num(v) for v in (x,y,z,a,b,d))
            assert max(abs(x),abs(y))<=500 and -10<=z<=500 and max(abs(a),abs(b),abs(d))<=180
            assert g in ("open","close")
    elif role=="supervise":
        assert set(c)=={"instruction","grip","pace"}
        assert type(c["instruction"])==str and 1<=len(c["instruction"])<=220 and c["instruction"].isprintable()
        assert c["grip"] in ("OPEN","CLOSE","FOLLOW","LATCH","PICK_PLACE")
        assert num(c["pace"]) and .05<=c["pace"]<=1
    else:raise ValueError

class Mail:
    def __init__(self):
        self.active=None
        self.results=[]
        self.stage="starting"
        self.done=False
        self.ready=set();self.heartbeat=0
        self.finish=threading.Event()
    def start(self,role):
        q=SimpleNamespace(role=role,seq=len(self.results)+1+int(os.environ.get("ADAPT_START","0")),latest=None,received=SimpleQueue(),frames={},used=set())
        self.active=q
        return q
    def save(self,report,payload):
        self.active=None
        self.results.append((report,payload))
        print("RESULT",len(self.results),report["code"],report["case"],report["law"],report["final"]["clean"],report["decision_count"],flush=True)
    def serve(self):
        mail=self
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*a):pass
            def reply(self,data,code=200):
                self.send_response(code)
                self.send_header("Content-Type","application/octet-stream")
                self.send_header("Content-Length",str(len(data)))
                self.send_header("Cache-Control","no-store")
                self.end_headers()
                try:self.wfile.write(data)
                except (BrokenPipeError,ConnectionResetError):pass
            def do_GET(self):
                q=mail.active
                if self.path=="/status":
                    return self.reply(dumps(dict(stage=mail.stage,count=len(mail.results),done=mail.done,
                       latest=q.latest[:2] if q and q.latest else None,role=q.role if q else "")))
                if self.path.startswith("/camera/"):
                    mail.heartbeat=time.monotonic()
                    if q and q.latest and self.path.split("/")[-1]!=q.latest[1]:
                        return self.reply(q.latest[-1])
                    return self.reply(b"")
                if self.path.startswith("/result/"):
                    n=self.path.split("/")[-1]
                    if n.isdecimal() and 0<int(n)<=len(mail.results):return self.reply(mail.results[int(n)-1][1])
                self.reply(b"",404)
            def do_POST(self):
                n=int(self.headers.get("Content-Length","0"))
                if not 0<=n<=12000:return self.reply(b"",413)
                data=self.rfile.read(n)
                if self.path=="/finish" and mail.done:
                    self.reply(b"ok");mail.finish.set();return
                if self.path=="/ready" and data in (b'hand',b'supervise'):
                    mail.ready.add(data.decode());return self.reply(b"ok")
                if self.path=="/decision":
                    q=mail.active
                    try:
                        a=json.loads(data)
                        assert q and q.role and a["trial"]==q.seq and a["key"] in q.frames
                        assert a["key"] not in q.used
                        validate(q.role,a["command"])
                        if getattr(q,"minimal",False) and a["command"]["grip"]=="PICK_PLACE":raise ValueError
                        q.used.add(a["key"])
                        q.received.put((time.monotonic(),a["key"],a["command"]))
                    except Exception:return self.reply(b"late_or_invalid")
                    return self.reply(b"ok")
                self.reply(b"",404)
        server=ThreadingHTTPServer(("0.0.0.0",8000),Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()

def packet(q,t,meta,rgb,wrist,xyz):
    data=io.BytesIO()
    key=hashlib.sha256(dumps([q.seq,t,meta])+rgb.tobytes()+wrist.tobytes()).hexdigest()[:20]
    meta.update(trial=q.seq,role=q.role,step=t,key=key)
    np.savez(data,meta=dumps(meta),rgb=rgb,wrist=wrist,xyz=np.clip(np.rint(xyz),-32767,32767).astype('<i2'))
    import zlib
    return key,zlib.compress(data.getvalue(),1)
