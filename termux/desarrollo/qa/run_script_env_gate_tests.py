from pathlib import Path
import tempfile,unittest,os,sys,subprocess
from run_script_env_gate_qa import validate,validate_dir,verify_runsv_environment
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name);self.home=base/"home";self.root=self.home/"luna";self.root.mkdir(parents=True)
        self.prefix=base/"prefix";(self.prefix/"bin").mkdir(parents=True)
        self.python=Path(sys.executable).resolve()
        for name in ("python","python3"):(self.prefix/"bin"/name).symlink_to(self.python)
        (self.prefix/"bin/sh").symlink_to("/bin/sh")
        self.service=base/"service";self.service.mkdir()
        self.body=b'cd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/telegram_luna.py" 2>&1\n'
        self.data=("#!"+str(self.prefix/"bin/sh")+"\n").encode()+self.body
        self.env={"HOME":str(self.home),"PREFIX":str(self.prefix),"PATH":"/usr/bin:/bin","QA_UNRELATED":"never log this"}
    def verify(self,data,ok):
        return validate(data,"luna-telegram",self.root,self.prefix,self.python,verified_environment=ok)
    def test_published_template(self):
        with self.assertRaises(RuntimeError):self.verify(self.data,False)
        self.assertTrue(self.verify(self.data,True))
    def test_disallow_other_expansion(self):
        for d in (self.data.replace(b'$HOME',b'${HOME}'),self.data.replace(b'"$HOME/luna"',b'"$HOME/luna/$(id)"'),
                  self.data.replace(b'"$PREFIX/bin/python"',b'"a$PREFIX/bin/python"'),self.data.replace(b'2>&1',b'2>&1 $X')):
            with self.assertRaises((RuntimeError,ValueError)):self.verify(d,True)
    def test_actual_environment_fixture_process(self):
        # Linux process identity and environ, not runit. In CI separate
        # runit fixture should also exercise the real inherited values.
        supervisor=Path("/bin/sleep").resolve()
        p=subprocess.Popen([str(supervisor),"30"],cwd=self.service,env=self.env)
        self.addCleanup(lambda:(p.terminate(),p.wait()) if p.poll() is None else None)
        import time;time.sleep(.12)
        self.assertTrue(verify_runsv_environment(self.service,supervisor,self.home,self.prefix))
        with self.assertRaises(RuntimeError):verify_runsv_environment(self.service,supervisor,self.home,self.prefix/"wrong")
        run=self.service/"run";run.write_bytes(self.data);run.chmod(0o700)
        self.assertTrue(validate_dir(self.service,"luna-telegram",self.root,self.prefix,self.python,runsv=supervisor))
        (self.root/"telegram_luna.py").write_text("print('synthetic official run template')")
        r=subprocess.run([str(run)],env=self.env,capture_output=True,text=True,timeout=5)
        self.assertEqual((r.returncode,r.stdout.strip()),(0,"synthetic official run template"))
    def test_no_supervisor_no_permission(self):
        with self.assertRaises(RuntimeError):verify_runsv_environment(self.service,self.python,self.home,self.prefix)
if __name__=="__main__":unittest.main(verbosity=2)
