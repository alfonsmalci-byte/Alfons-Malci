from pathlib import Path
import os,tempfile,unittest,sys,hashlib,subprocess
from run_script_gate_qa import validate,validate_dir
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"luna";self.root.mkdir()
        self.prefix=Path(self.tmp.name)/"prefix";(self.prefix/"bin").mkdir(parents=True)
        self.python=Path(sys.executable).resolve()
        (self.prefix/"bin/python3").symlink_to(self.python)
        (self.prefix/"bin/sh").symlink_to("/bin/sh")
        self.base="#!"+str(self.prefix/"bin/sh")+"\n"
        self.exec=f"exec {self.prefix}/bin/python3 -u {self.root}/telegram_luna.py"
        self.service=Path(self.tmp.name)/"service";self.service.mkdir()
    def verify(self,s,n="luna-telegram"):
        return validate((self.base+s+"\n").encode(),n,self.root,self.prefix,self.python)
    def test_literal_exec(self):
        self.assertEqual(self.verify(self.exec),hashlib.sha256((self.base+self.exec+"\n").encode()).hexdigest())
    def test_optional_cd_and_logging(self):
        self.verify(f'exec 2>&1\ncd "{self.root}" || exit 1\n'+self.exec+" >/dev/null 2>&1")
    def test_watcher_args(self):
        self.verify(f'exec "{self.prefix}/bin/python3" -u "{self.root}/gestor_keys_luna.py" servicio',"luna-keys")
    def test_automejora_exact_options(self):
        self.verify(f'exec {self.prefix}/bin/python3 {self.root}/automejora_luna.py --daemon --no-notify',"luna-automejora")
    def test_unsafe(self):
        for cmd in (self.exec+"; touch x",self.exec+" &",self.exec+" | cat",
                    self.exec+" `id`",self.exec+" $(id)",self.exec+" >x",
                    "echo hello\n"+self.exec,"exec python3 "+str(self.root/"telegram_luna.py"),
                    self.exec+" --debug",self.exec.replace("telegram_luna.py","evil.py"),
                    'cd "$HOME/luna"\n'+self.exec,self.exec+"\nexit 0",
                    self.exec+" 2>>/dev/null",self.exec.replace("python3","python4"),
                    self.exec.replace("-u","-c")):
            with self.subTest(cmd=cmd):
                with self.assertRaises((RuntimeError,ValueError,OSError)):self.verify(cmd)
    def test_line_endings(self):
        for data in ((self.base+self.exec+"\n").replace("\n","\r\n").encode(),(self.base+self.exec).encode(),(self.base+self.exec+"\v\n").encode()):
            with self.assertRaises(RuntimeError):validate(data,"luna-telegram",self.root,self.prefix,self.python)
    def test_run_dir_reject_hooks_and_symlink(self):
        p=self.service/"run";p.write_text(self.base+self.exec+"\n");p.chmod(0o700)
        self.assertTrue(validate_dir(self.service,"luna-telegram",self.root,self.prefix,self.python))
        for hook in ("finish","check"):
            x=self.service/hook;x.symlink_to("/nonexistent")
            with self.assertRaises(RuntimeError):validate_dir(self.service,"luna-telegram",self.root,self.prefix,self.python)
            x.unlink()
        p.rename(self.service/"real");p.symlink_to(self.service/"real")
        with self.assertRaises(RuntimeError):validate_dir(self.service,"luna-telegram",self.root,self.prefix,self.python)
    def test_real_shell_exec_exact_script(self):
        p=self.root/"telegram_luna.py";p.write_text("print('synthetic exec only')")
        run=self.service/"run";run.write_text(self.base+self.exec+"\n");run.chmod(0o700)
        validate_dir(self.service,"luna-telegram",self.root,self.prefix,self.python)
        r=subprocess.run([str(run)],capture_output=True,timeout=5,text=True)
        self.assertEqual((r.returncode,r.stdout.strip()),(0,"synthetic exec only"))
if __name__=="__main__":unittest.main(verbosity=2)
