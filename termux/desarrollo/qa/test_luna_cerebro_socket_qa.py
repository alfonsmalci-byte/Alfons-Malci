"""Actual AF_UNIX streams/peer creds and no private data beyond fixtures."""
import http.server,os,pathlib,socket,subprocess,sys,tempfile,time,unittest
from unittest.mock import patch
import luna_cerebro_socket as m

FIXTURE=r"""
import json,socket,sys,pathlib
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(str(p));s.listen(1)
s.settimeout(8);c,_=s.accept();c.settimeout(2);data=bytearray()
try:
    while b'\r\n\r\n' not in data:
        chunk=c.recv(4096)
        if not chunk:break
        data.extend(chunk)
    if b'\r\n\r\n' in data:
        h,body=bytes(data).split(b'\r\n\r\n',1);n=0
        for line in h.split(b'\r\n'):
            if line.lower().startswith(b'content-length:'):n=int(line.split(b':',1)[1])
        while len(body)<n:
            chunk=c.recv(4096)
            if not chunk:break
            body+=chunk
        data=bytearray(h+b'\r\n\r\n'+body)
        response=b'{"fixture":"ok"}'
        c.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: '+str(len(response)).encode()+b'\r\nConnection: close\r\n\r\n'+response)
finally:
    out.write_bytes(data);c.close();s.close()
"""
def unix_probe():
    if not hasattr(socket,"AF_UNIX") or not hasattr(socket,"SO_PEERCRED"):return False
    try:
        # Never connect to TCP or an external endpoint.
        with tempfile.TemporaryDirectory() as t:
            p=str(pathlib.Path(t)/"p.sock")
            with socket.socket(socket.AF_UNIX) as s,socket.socket(socket.AF_UNIX) as c:
                s.bind(p);s.listen(1);c.connect(p)
                conn,_=s.accept();conn.close()
        return True
    except OSError:return False
UNIX_OK=unix_probe()

class TestSession(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=pathlib.Path(tmp.name)
    def test_ephemeral_private_key_and_path(self):
        with m.Session(self.root) as s:
            self.assertEqual(s.root.stat().st_mode&0o777,0o700)
            self.assertEqual(s.keyfile.stat().st_mode&0o777,0o600)
            self.assertEqual(s.keyfile.read_text().strip(),s.key)
            self.assertEqual(len(s.key),64)
            self.assertFalse(s.socket.exists());root=s.root
        self.assertFalse(root.exists())
    def test_no_shared_dir_and_strict_routes(self):
        self.root.chmod(0o755)
        with self.assertRaises(m.LocalSocketError):m.Session(self.root)
        with patch.object(socket,"socket",side_effect=AssertionError("network not allowed")):
            for route,body in (("http://fixture/",None),("/v1/models",{}),("/v1/chat/completions",None)):
                with self.assertRaises(m.LocalSocketError):m.request(self.root/"x.sock",1,"a"*64,route,body)
    def test_parent_mismatch_refused_without_arm(self):
        with self.assertRaises(m.LocalSocketError):m.arm_parent_death(os.getpid())

@unittest.skipUnless(UNIX_OK,"AF_UNIX unavailable or intentionally blocked in host update preflight")
class TestActualPeer(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=pathlib.Path(tmp.name)
    def start_fixture(self,s):
        out=self.root/"observed"
        proc=subprocess.Popen([sys.executable,"-I","-c",FIXTURE,str(s.socket),str(out)])
        self.addCleanup(self.stop,proc)
        until=time.monotonic()+5
        while not s.socket.exists() and proc.poll() is None and time.monotonic()<until:time.sleep(.02)
        self.assertTrue(s.socket.exists());return proc,out
    @staticmethod
    def stop(proc):
        if proc.poll() is None:proc.kill();proc.wait(timeout=5)
    def test_verified_peer_receives_one_message(self):
        with m.Session(self.root) as s:
            p,out=self.start_fixture(s)
            self.assertEqual(m.request(s.socket,p.pid,s.key,"/v1/chat/completions",{"messages":[{"role":"user","content":"SYNTHETIC_LUNA_ONLY"}]}),{"fixture":"ok"})
            self.assertEqual(p.wait(timeout=5),0)
            raw=out.read_bytes()
            self.assertIn(b"Authorization: Bearer "+s.key.encode(),raw)
            self.assertIn(b"SYNTHETIC_LUNA_ONLY",raw)
    def test_impostor_pid_receives_zero_bytes(self):
        with m.Session(self.root) as s:
            p,out=self.start_fixture(s)
            with self.assertRaisesRegex(m.LocalSocketError,"proceso conectado"):
                m.request(s.socket,os.getpid(),s.key,"/v1/chat/completions",{"messages":[{"role":"user","content":"SYNTHETIC_NOT_SENT"}]})
            self.assertEqual(p.wait(timeout=5),0);self.assertEqual(out.read_bytes(),b"")
    def test_regular_file_symlink_and_insecure_parent_denied(self):
        with m.Session(self.root) as s:
            s.socket.write_text("fixture")
            with self.assertRaises(m.LocalSocketError):m.request(s.socket,os.getpid(),s.key,"/v1/models")
            s.socket.unlink()
            p,out=self.start_fixture(s)
            link=s.root/"linked.sock";link.symlink_to(s.socket)
            with self.assertRaises(m.LocalSocketError):m.request(link,p.pid,s.key,"/v1/models")
            s.root.chmod(0o755)
            try:
                with self.assertRaises(m.LocalSocketError):m.request(s.socket,p.pid,s.key,"/v1/models")
            finally:s.root.chmod(0o700)
            self.assertEqual(m.request(s.socket,p.pid,s.key,"/v1/models"),{"fixture":"ok"})
            self.assertEqual(p.wait(timeout=5),0)
            self.assertNotIn(b"SYNTHETIC_NOT_SENT",out.read_bytes())
    def test_parent_death_stops_actual_child(self):
        ready=self.root/"ready";survive=self.root/"survived"
        code=r"""
import os,pathlib,subprocess,sys,time
root=pathlib.Path(sys.argv[1]);source=sys.argv[2]
child='''import os,pathlib,sys,time
sys.path.insert(0,sys.argv[1]);import luna_cerebro_socket as m
m.arm_parent_death(int(sys.argv[2]))
pathlib.Path(sys.argv[3]).write_text(str(os.getpid()))
time.sleep(2);pathlib.Path(sys.argv[4]).write_text("survived")
'''
p=subprocess.Popen([sys.executable,"-I","-c",child,source,str(os.getpid()),str(root/"ready"),str(root/"survived")])
until=time.monotonic()+5
while not (root/"ready").exists() and p.poll() is None and time.monotonic()<until:time.sleep(.02)
if not (root/"ready").exists():p.kill();p.wait();raise SystemExit(2)
os._exit(79)
"""
        p=subprocess.run([sys.executable,"-I","-c",code,str(self.root),str(pathlib.Path(__file__).parent)],timeout=9)
        self.assertEqual(p.returncode,79);self.assertTrue(ready.is_file())
        pid=int(ready.read_text())
        time.sleep(2.4)
        self.assertFalse(survive.exists(),"child ran after parent death")
        proc=pathlib.Path(f"/proc/{pid}/stat")
        try:
            state=proc.read_text().rsplit(")",1)[1].split()[0]
        except (FileNotFoundError,PermissionError):state=None
        self.assertIn(state,(None,"Z","X"))
