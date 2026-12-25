from pathlib import Path
import tempfile,unittest,os,subprocess
from boot_hold_guard_qa import guarded
SOURCE=Path(__file__).with_name("old_boot_qa.sh").read_bytes()
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.home=self.root/"home";self.prefix=self.root/"prefix";self.luna=self.home/"luna"
        self.down=self.prefix/"var/service/luna-telegram/down";self.down.parent.mkdir(parents=True)
        self.luna.mkdir(parents=True);self.bin=self.prefix/"bin";self.bin.mkdir()
        for name,body in (("termux-wake-lock","exit 0"),("service-daemon",'printf daemon >> "$HOME/events"'),("sv",'printf up >> "$HOME/events"')):
            p=self.bin/name;p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o700)
        self.env={"HOME":str(self.home),"PREFIX":str(self.prefix),"PATH":str(self.bin)+":/usr/bin:/bin"}
    def execute(self,source):
        self.down.write_bytes(b"synthetic durable hold")
        result=subprocess.run(["/bin/sh"],input=source,env=self.env,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr)
        return (self.home/"events").read_text()
    def test_original_loses_down_under_pending(self):
        (self.luna/".luna_manual_lifecycle_qa.json").write_text("{}")
        self.assertEqual(self.execute(SOURCE),"daemonup")
        self.assertFalse(self.down.exists())
    def test_guard_preserves_hold(self):
        (self.luna/".luna_manual_lifecycle_qa.json").write_text("{}")
        self.assertEqual(self.execute(guarded(SOURCE)),"daemon")
        self.assertEqual(self.down.read_bytes(),b"synthetic durable hold")
    def test_original_journal_preserves_hold(self):
        (self.luna/".luna_transaccion_actualizacion.json").write_text("{}")
        self.assertEqual(self.execute(guarded(SOURCE)),"daemon")
        self.assertTrue(self.down.exists())
    def test_dangling_journal_symlink_preserves_hold(self):
        (self.luna/".luna_manual_lifecycle_qa.json").symlink_to("/nonexistent")
        self.assertEqual(self.execute(guarded(SOURCE)),"daemon")
        self.assertTrue(self.down.exists())
    def test_clean_boot_unchanged(self):
        self.assertEqual(self.execute(guarded(SOURCE)),"daemonup")
        self.assertFalse(self.down.exists())
    def test_unknown_boot_script_not_rewritten(self):
        with self.assertRaises(RuntimeError):guarded(SOURCE+b"echo unexpected\n")
if __name__=="__main__":unittest.main(verbosity=2)
