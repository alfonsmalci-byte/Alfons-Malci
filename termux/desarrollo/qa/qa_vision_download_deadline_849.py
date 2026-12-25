"""Independent QA; original transfer from provision_vision_qa.py b56a0346.
Loopback only, synthetic bytes, no installation, no asset download.
read1 is a partial mitigation: headers, DNS, redirects, socket idle timeout
and fsync are not hard-bounded by this change. A whole-download watchdog
is still needed before integrating the manual installer.
"""
import hashlib,http.server,os,tempfile,threading,time,urllib.request
from pathlib import Path
from dataclasses import dataclass
@dataclass(frozen=True)
class Pin:
    url:str
    size:int
    sha:str
def transfer(stream,dest,pin,mode=0o600,deadline=None):
    h=hashlib.sha256();n=0
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as out:
        while True:
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            chunk=stream.read(min(65536,pin.size+1-n))
            if not chunk: break
            n+=len(chunk)
            if n>pin.size:raise ValueError("asset size exceeded")
            h.update(chunk);out.write(chunk)
        if n!=pin.size or h.hexdigest()!=pin.sha:raise ValueError("asset integrity mismatch")
        os.fchmod(out.fileno(),mode)
        out.flush();os.fsync(out.fileno())

def candidate(stream,dest,pin,mode=0o600,deadline=None):
    h=hashlib.sha256();n=0
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as out:
        read=getattr(stream,"read1",None) if deadline is not None else stream.read
        if not callable(read):raise ValueError("deadline requires bounded read1")
        while True:
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            chunk=read(min(65536,pin.size+1-n))
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            if not chunk: break
            n+=len(chunk)
            if n>pin.size:raise ValueError("asset size exceeded")
            h.update(chunk);out.write(chunk)
        if n!=pin.size or h.hexdigest()!=pin.sha:raise ValueError("asset integrity mismatch")
        os.fchmod(out.fileno(),mode)
        out.flush();os.fsync(out.fileno())

DATA=b"x"*24
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length",str(len(DATA)))
        self.end_headers()
        try:
            for b in DATA:
                self.wfile.write(bytes([b]))
                self.wfile.flush()
                if self.path=="/slow":time.sleep(.07)
        except (BrokenPipeError,ConnectionResetError):pass

def main():
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        base="http://127.0.0.1:"+str(server.server_port)
        pin=Pin("",len(DATA),hashlib.sha256(DATA).hexdigest())
        with tempfile.TemporaryDirectory() as d:
            for i,(fn,path,limit) in enumerate(((transfer,"/slow",.35),(candidate,"/slow",.35),(candidate,"/fast",.8))):
                start=time.monotonic()
                state="ok"
                dest=Path(d)/str(i)
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(base+path,timeout=.25) as response:
                        fn(response,dest,pin,deadline=start+limit)
                except TimeoutError:state="timeout"
                elapsed=time.monotonic()-start
                print(fn.__name__,path,state,round(elapsed,3),"bytes",dest.stat().st_size)
                if i==0:assert state=="timeout" and elapsed>1.1
                elif i==1:assert state=="timeout" and elapsed<.85 and dest.stat().st_size<len(DATA)
                else:assert state=="ok" and dest.read_bytes()==DATA
    finally:
        server.shutdown()
        server.server_close()
if __name__=="__main__":main()
