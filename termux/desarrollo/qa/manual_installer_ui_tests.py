"""QA with synthetic stage callbacks, not a software installation."""
import io,os,stat,subprocess,sys,tempfile,unittest
from pathlib import Path
from manual_installer_ui_qa import run,LOGDIR
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.output=io.StringIO();self.state="old";self.calls=[]
    def inspect(self):return self.state
    def preflight(self):
        self.calls.append("check")
        print("Synthetic fixture .env missing / no credentials",flush=True)
        subprocess.run([sys.executable,"-c","print('synthetic subprocess diagnostic')"],check=True)
        return True
    def install(self):
        self.calls.append("install");self.state="new"
        print("synthetic original motor output",flush=True)
        return "new"
    def recover(self):
        self.calls.append("recover");self.state="old";return "old"
    def invoke(self,answer,**kwargs):
        return run(self.root,self.inspect,kwargs.get("preflight",self.preflight),kwargs.get("install",self.install),
                   kwargs.get("recover",self.recover),ask=lambda _:answer,screen=self.output)
    def logs(self):
        d=self.root/LOGDIR
        self.assertEqual(stat.S_IMODE(d.stat().st_mode),0o700)
        files=list(d.iterdir());self.assertTrue(files)
        self.assertTrue(all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in files))
        return "\n".join(p.read_text() for p in files)
    def test_explicit_install_and_no_fixture_noise(self):
        self.assertEqual(self.invoke("INSTALAR"),"installed")
        s=self.output.getvalue()
        self.assertEqual(self.calls,["check","install"])
        self.assertIn("Todavía no se modifica",s);self.assertEqual(s.count("/version"),1)
        self.assertNotIn("Synthetic fixture",s);self.assertNotIn("subprocess",s)
        logs=self.logs();self.assertIn("Synthetic fixture",logs);self.assertIn("synthetic subprocess diagnostic",logs)
    def test_cancel_no_install(self):
        self.assertEqual(self.invoke("no"),"cancelled");self.assertEqual(self.calls,["check"])
        self.assertNotIn("/version",self.output.getvalue())
    def test_preflight_failure(self):
        def fail():print("fake warning",flush=True);raise RuntimeError("private synthetic text")
        self.assertEqual(self.invoke("INSTALAR",preflight=fail),"preflight_failed")
        self.assertNotIn("fake warning",self.output.getvalue());self.assertIn("fake warning",self.logs())
        self.assertNotIn("private synthetic text",self.output.getvalue())
    def test_rollback_not_claimed_installed(self):
        def fail():self.state="old";raise RuntimeError("induced")
        self.assertEqual(self.invoke("INSTALAR",install=fail),"restored")
        self.assertIn("anterior está comprobada",self.output.getvalue());self.assertNotIn("/version",self.output.getvalue())
    def test_failed_unknown_requires_same_command(self):
        def fail():self.state="pending";raise RuntimeError("induced")
        self.assertEqual(self.invoke("INSTALAR",install=fail),"pending")
        self.assertIn("este mismo instalador",self.output.getvalue());self.assertNotIn("/version",self.output.getvalue())
    def test_recovery_explicit_separate(self):
        self.state="pending"
        self.assertEqual(self.invoke("RECUPERAR"),"restored");self.assertEqual(self.calls,["recover"])
    def test_callback_disagrees_no_normal_success(self):
        def mismatch():self.state="new";return "old"
        self.assertEqual(self.invoke("INSTALAR",install=mismatch),"committed_with_error")
        self.assertNotIn("/version",self.output.getvalue())
    def test_already_installed_no_callback(self):
        self.state="new";self.assertEqual(self.invoke("INSTALAR"),"already_installed");self.assertEqual(self.calls,[])
    def test_no_unknown_log_directory_replacement(self):
        d=self.root/LOGDIR
        d.symlink_to(self.root/"missing",target_is_directory=True)
        with self.assertRaises(RuntimeError):self.invoke("INSTALAR")
        self.assertTrue(d.is_symlink())
if __name__=="__main__":unittest.main(verbosity=2)
