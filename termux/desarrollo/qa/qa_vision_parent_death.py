"""Linux QA only. No network, no Luna files, no installation.
Pass the pinned provision_vision_qa.py as argument to test its actual function.
An extract can be used to reproduce the process-lifecycle issue independently.
"""
import ctypes, hashlib, importlib.util, os, signal, subprocess, sys, tempfile, time, unittest
from pathlib import Path

SOURCE = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).with_name('provision_vision_qa.py')
CHILD = r'''
import ctypes,os,signal,sys,time
from pathlib import Path
root=Path(sys.argv[1]); mode=sys.argv[2]; parent=int(sys.argv[3])
if mode=='guard':
    # Linux-only candidate, verify Android/Termux support before integration.
    libc=ctypes.CDLL(None,use_errno=True)
    prctl=libc.prctl
    prctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong]
    prctl.restype=ctypes.c_int
    if os.getppid()!=parent or prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:
        raise SystemExit(125)
(root/'started').write_text(str(os.getpid()))
# Wait for the test to simulate a response, not an actual HTTP request.
end=time.monotonic()+3
while not (root/'response').exists() and time.monotonic()<end:time.sleep(.02)
if (root/'response').exists():
    (root/'staged').write_bytes(b'synthetic')
'''
PARENT = r'''
import importlib.util,os,sys
from pathlib import Path
source=Path(sys.argv[1]); root=Path(sys.argv[2]); mode=sys.argv[3]; code=sys.argv[4]
s=importlib.util.spec_from_file_location('qa_subject',source)
m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
m.guarded_process([sys.executable,'-I','-c',code,str(root),mode,str(os.getpid())],cwd=root,env={'PATH':os.environ['PATH']},seconds=5)
(root/'published').write_bytes(b'synthetic publication marker')
'''

def wait_for(p,timeout=5):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if p.exists():return True
        time.sleep(.02)
    return p.exists()

@unittest.skipUnless(sys.platform.startswith('linux'),'Linux-only process semantics')
class QA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def launch(self,mode):
        p=subprocess.Popen([sys.executable,'-I','-c',PARENT,str(SOURCE),str(self.root),mode,CHILD],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: (p.kill(),p.wait()) if p.poll() is None else None)
        self.assertTrue(wait_for(self.root/'started'),'child never started')
        return p
    def test_baseline_parent_sigkill_leaves_child_active(self):
        p=self.launch('baseline');p.kill();p.wait(timeout=3)
        (self.root/'response').touch()
        self.assertTrue(wait_for(self.root/'staged',2),'baseline did not reproduce')
        self.assertFalse((self.root/'published').exists())
    def test_candidate_parent_sigkill_stops_child(self):
        p=self.launch('guard');p.kill();p.wait(timeout=3)
        (self.root/'response').touch()
        self.assertFalse(wait_for(self.root/'staged',.6))
        self.assertFalse((self.root/'published').exists())
    def test_candidate_normal_success(self):
        p=self.launch('guard');(self.root/'response').touch()
        self.assertEqual(p.wait(timeout=5),0)
        self.assertEqual((self.root/'staged').read_bytes(),b'synthetic')
        self.assertTrue((self.root/'published').exists())
    def test_candidate_wrong_parent_refuses_before_work(self):
        p=subprocess.run([sys.executable,'-I','-c',CHILD,str(self.root),'guard','0'],timeout=3)
        self.assertEqual(p.returncode,125);self.assertFalse((self.root/'started').exists())

if __name__=='__main__':
    print('subject SHA256',hashlib.sha256(SOURCE.read_bytes()).hexdigest(),flush=True)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
