import os,sys,subprocess,tempfile,time,unittest,threading
from pathlib import Path
import provision_parent_guard_qa as subject
SOURCE=Path(subject.__file__).resolve()
CHILD=r'''
import sys,os,time,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('guarded_actual',sys.argv[1])
m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
root=Path(sys.argv[2])
m.bind_parent(int(sys.argv[3]))
(root/'started').write_text(str(os.getpid()))
end=time.monotonic()+3
while not (root/'response').exists() and time.monotonic()<end:time.sleep(.02)
if (root/'response').exists():(root/'staged').write_bytes(b'synthetic')
'''
PARENT=r'''
import sys,os,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('guarded_actual',sys.argv[1])
m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
root=Path(sys.argv[2])
m.guarded_process([sys.executable,'-I','-c',sys.argv[3],sys.argv[1],str(root),str(os.getpid())],cwd=root,env={'PATH':'/usr/bin:/bin'},seconds=5)
(root/'published').write_bytes(b'synthetic')
'''
def wait_file(p,timeout=4):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if p.exists():return True
        time.sleep(.02)
    return p.exists()
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def launch(self):
        p=subprocess.Popen([sys.executable,"-I","-c",PARENT,str(SOURCE),str(self.root),CHILD],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.addCleanup(lambda:(p.kill(),p.wait()) if p.poll() is None else None)
        self.assertTrue(wait_file(self.root/"started"))
        return p
    def test_exact_parent_death(self):
        p=self.launch();pid=int((self.root/"started").read_text())
        p.kill();p.wait(timeout=3)
        (self.root/"response").touch()
        end=time.monotonic()+2
        while time.monotonic()<end:
            try:state=(Path("/proc")/str(pid)/"stat").read_text().rsplit(")",1)[1].split()[0]
            except FileNotFoundError:break
            if state=="Z":break
            time.sleep(.02)
        else:self.fail("child not terminated")
        self.assertFalse((self.root/"staged").exists())
        self.assertFalse((self.root/"published").exists())
    def test_normal_path(self):
        p=self.launch();(self.root/"response").touch()
        self.assertEqual(p.wait(timeout=5),0)
        self.assertEqual((self.root/"staged").read_bytes(),b"synthetic")
        self.assertEqual((self.root/"published").read_bytes(),b"synthetic")
    def test_wrong_parent_fails_closed(self):
        p=subprocess.run([sys.executable,"-I","-c",CHILD,str(SOURCE),str(self.root),"1"],capture_output=True,timeout=5)
        self.assertNotEqual(p.returncode,0)
        self.assertFalse((self.root/"started").exists())
    def test_stage_cleanup_preserves_replacement_and_unknown(self):
        stage=self.root/"stage";stage.mkdir(mode=0o700)
        st=stage.stat();identity=(st.st_dev,st.st_ino)
        (stage/"model.onnx").write_bytes(b"partial")
        (stage/"foreign").write_bytes(b"other")
        self.assertFalse(subject.cleanup_stage(stage,identity))
        self.assertEqual((stage/"foreign").read_bytes(),b"other")
        (stage/"foreign").unlink()
        stage.rename(self.root/"original")
        stage.mkdir(mode=0o700);(stage/"model.onnx").write_bytes(b"foreign replacement")
        self.assertFalse(subject.cleanup_stage(stage,identity))
        self.assertEqual((stage/"model.onnx").read_bytes(),b"foreign replacement")
        self.assertTrue(subject.cleanup_stage(self.root/"original",identity))
        self.assertFalse((self.root/"original").exists())
    def test_non_main_thread_rejects_before_network(self):
        errs=[]
        def attempt():
            try:subject.download(subject.MODEL,self.root/"model.onnx")
            except RuntimeError as e:errs.append(str(e))
        t=threading.Thread(target=attempt);t.start();t.join()
        self.assertEqual(errs,["download requires single-threaded installer"])
        self.assertFalse((self.root/"model.onnx").exists())
if __name__=="__main__":unittest.main(verbosity=2)
