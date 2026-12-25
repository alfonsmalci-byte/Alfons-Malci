"""Isolated test of real flock and process identity; no service or network."""
import os,sys,subprocess,tempfile,time,unittest,hashlib
from pathlib import Path
import runit_identity_qa as q
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.lock=self.root/".luna_telegram.lock"
    def test_existing_unheld_pid_is_not_readiness(self):
        self.lock.write_text(str(os.getpid()));self.lock.chmod(0o600)
        self.assertFalse(q.consumer_lock(self.lock,os.getpid()))
        self.assertEqual(self.lock.read_text(),str(os.getpid()))
    def test_real_consumer_lock_and_release(self):
        src="import os,sys,fcntl,time; f=open(sys.argv[1],'w'); os.chmod(sys.argv[1],0o600); fcntl.flock(f,fcntl.LOCK_EX); f.write(str(os.getpid())); f.flush(); time.sleep(60)"
        child=subprocess.Popen([sys.executable,"-I","-c",src,str(self.lock)])
        try:
            end=time.monotonic()+3
            while time.monotonic()<end:
                if q.consumer_lock(self.lock,child.pid):break
                time.sleep(.025)
            else:self.fail("real held lock was not recognized")
            self.assertFalse(q.consumer_lock(self.lock,child.pid+1))
        finally:
            child.terminate();child.wait(timeout=3)
        self.assertFalse(q.consumer_lock(self.lock,child.pid))
        self.assertEqual(self.lock.read_text(),str(child.pid))
    def test_reject_fifo_and_symlink(self):
        os.mkfifo(self.lock,0o600)
        start=time.monotonic()
        self.assertFalse(q.consumer_lock(self.lock,os.getpid()))
        self.assertLess(time.monotonic()-start,.5)
        self.lock.unlink()
        (self.root/"elsewhere").write_text(str(os.getpid()))
        self.lock.symlink_to(self.root/"elsewhere")
        self.assertFalse(q.consumer_lock(self.lock,os.getpid()))
    def test_process_identity_honors_boot(self):
        a=q.process_identity(os.getpid(),"boot-a")
        b=q.process_identity(os.getpid(),"boot-b")
        self.assertNotEqual(a,b);self.assertEqual(a.split(":")[1],b.split(":")[1])
    def test_direct_script_invocation_only(self):
        src=self.root/"gestor_keys_luna.py";src.write_text("import time;time.sleep(60)")
        child=subprocess.Popen([sys.executable,"-u",str(src),"servicio"])
        try:
            end=time.monotonic()+3
            while time.monotonic()<end:
                v=q.script_invocation(Path("/proc")/str(child.pid),self.root)
                if v:break
                time.sleep(.02)
            self.assertEqual(v,("luna-keys",("servicio",)))
            self.assertIsNone(q.script_invocation(Path("/proc")/str(child.pid),self.root/"other"))
        finally:child.terminate();child.wait(timeout=3)
if __name__=="__main__":unittest.main(verbosity=2)
