"""Loopback-only download supervision QA and private staging constraints."""
import hashlib,http.server,os,subprocess,sys,tempfile,threading,time,unittest,urllib.request
from pathlib import Path
import provision_vision_qa as p
DATA=b"x"*24
PIN=p.Pin("",len(DATA),hashlib.sha256(DATA).hexdigest())
HERE=Path(__file__).resolve().parent
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        try:
            if self.path=="/headers":time.sleep(3)
            self.send_response(200);self.send_header("Content-Length",str(len(DATA)));self.end_headers()
            for b in DATA:
                self.wfile.write(bytes([b]));self.wfile.flush()
                if self.path=="/slow":time.sleep(.07)
        except (BrokenPipeError,ConnectionResetError):pass

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base="http://127.0.0.1:"+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def test_read1_stops_slow_body(self):
        start=time.monotonic();dest=self.root/"slow"
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.base+"/slow",timeout=.25) as r:
            with self.assertRaises(TimeoutError):p.transfer(r,dest,PIN,deadline=start+.35)
        self.assertLess(time.monotonic()-start,.9)
        self.assertLess(dest.stat().st_size,PIN.size)
    def test_read1_exact_fast(self):
        dest=self.root/"fast"
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.base+"/fast",timeout=.25) as r:
            p.transfer(r,dest,PIN,deadline=time.monotonic()+1)
        self.assertEqual(dest.read_bytes(),DATA)
    def child(self,path,dest,seconds):
        code="""import sys,time,urllib.request
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import provision_vision_qa as p
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(sys.argv[2],timeout=10) as r:
    p.transfer(r,Path(sys.argv[3]),p.Pin('',24,'"""+PIN.sha+"""'),deadline=time.monotonic()+60)
"""
        return p.guarded_process([sys.executable,"-I","-c",code,str(HERE),self.base+path,str(dest)],
          cwd=self.root,env={"HOME":str(self.root),"PATH":os.environ["PATH"]},seconds=seconds)
    def test_wall_timeout_headers(self):
        start=time.monotonic();dest=self.root/"header-delay"
        with self.assertRaises(TimeoutError):self.child("/headers",dest,.45)
        self.assertLess(time.monotonic()-start,1.8);self.assertFalse(dest.exists())
    def test_wall_timeout_body_even_long_child_deadline(self):
        start=time.monotonic();dest=self.root/"slow-body"
        with self.assertRaises(TimeoutError):self.child("/slow",dest,.65)
        self.assertLess(time.monotonic()-start,1.8)
        self.assertTrue(not dest.exists() or dest.stat().st_size<PIN.size)
    def test_guarded_fast(self):
        dest=self.root/"fast-child";self.child("/fast",dest,2)
        self.assertEqual(dest.read_bytes(),DATA)
    def test_no_arbitrary_dest_or_url(self):
        for d in (self.root/"model.onnx",self.root/"x"):
            with self.assertRaises(ValueError):p.download(p.MODEL,d)
        stage=self.root/".luna-vision-stage-qa";stage.mkdir(mode=0o700)
        with self.assertRaises(ValueError):p.download(p.AAR,stage/"model.onnx")
        self.assertFalse(list(stage.iterdir()))
    def test_interrupt_stops_own_process(self):
        marker=self.root/"child-pid"
        code="import os,time,sys;open(sys.argv[1],'w').write(str(os.getpid()));time.sleep(60)"
        with self.assertRaises(TimeoutError):
            p.guarded_process([sys.executable,"-I","-c",code,str(marker)],cwd=self.root,env={"PATH":os.environ["PATH"]},seconds=.5)
        if marker.exists():
            pid=int(marker.read_text())
            self.assertFalse(Path(f"/proc/{pid}").exists())
if __name__=="__main__":unittest.main(verbosity=2)
