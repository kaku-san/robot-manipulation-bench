"""Speed up the first observation. Stream the metadata array at the front
of the identical authenticated camera packet while retaining the full packet.
No predictions or commands are generated here.
"""
from pathlib import Path
import time,threading,json,re,zlib,io,sys,struct,os
import numpy as np
from .client import Client,root,roles,call
import http.client

def header(data):
    assert data[:4]==b'PK\x03\x04'
    size,extra=struct.unpack_from('<HH',data,26)
    assert data[30:30+size]==b'meta.npy'
    return json.loads(np.load(io.BytesIO(data[30+size+extra:]),allow_pickle=False).item())
def write(f,b):
    t=f.with_suffix('.part-'+str(os.getpid()))
    t.write_bytes(b)
    t.replace(f)
def early():
    endpoint=root/'job'
    job=endpoint.read_text().strip()
    assert re.fullmatch('[a-f0-9]{24}',job)
    control=Client(endpoint)
    conn=None;sent=set()
    until=time.monotonic()+2850
    while time.monotonic()<until:
        try:
            if (root/'hand'/'done').exists():break
            state=json.loads(call(control,'/status'))
            if state['done']:break
            if not state['role'] or state['count'] in sent or not state['latest'] or state['latest'][0]>85:
                time.sleep(.14 if state['role'] else .68)
                continue
            if conn is None:conn=http.client.HTTPSConnection(job+'--8000.hf.jobs',timeout=15)
            conn.request('GET','/camera/none',headers={'Authorization':'Bearer '+control.token,'Cache-Control':'no-cache'})
            res=conn.getresponse()
            if res.status!=200:raise IOError('offline')
            head=res.read(4096)
            if not head:continue
            data=zlib.decompressobj().decompress(head,12000)
            m=header(data)
            assert m['role'] in roles and re.fullmatch('[0-9a-f]{20}',m['key'])
            f=root/m['role'];file=f/'live.json'
            last=json.loads(file.read_bytes()) if file.exists() else {}
            sent.add(state['count'])
            if last.get('trial',0)<m['trial']:
                m['local_received']=time.time()
                write(file,json.dumps(m).encode())
                print('EARLY',m['trial'],m['step'],m['key'],time.time(),flush=True)
            rest=zlib.decompress(head+res.read(4*1024*1024))
            with np.load(io.BytesIO(rest),allow_pickle=False) as z:
                assert json.loads(z['meta'].item())['key']==m['key']
                assert z['rgb'].shape==(256,256,3)
            write(f/(m['key']+'.npz'),rest)
        except Exception as e:
            print('CHECK',type(e).__name__,str(e)[:80],flush=True)
            if conn:conn.close()
            conn=None;time.sleep(1.0)
if __name__=='__main__':early()
