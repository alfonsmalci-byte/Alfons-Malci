from pathlib import Path
import tempfile,unittest,os,json
from boot_guard_install_qa import BootProtection,BACKUP,NAME
from boot_hold_guard_qa import guarded
SOURCE=Path(__file__).with_name("old_boot_qa.sh").read_bytes()
class BootTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.home=Path(self.temp.name)
        self.guard=BootProtection(self.home,SOURCE)
    def seed(self):
        self.guard.boot.mkdir(parents=True,mode=0o700)
        self.guard.path.write_bytes(SOURCE);self.guard.path.chmod(0o700)
        return self.guard.inspect()
    def test_absence_unchanged(self):
        before=self.guard.inspect();self.assertEqual(before[0],"absent")
        self.assertEqual(self.guard.protect(before,confirmed=True),"absent")
        self.assertFalse(self.guard.termux.exists())
    def test_cancel_no_backup(self):
        before=self.seed()
        with self.assertRaises(RuntimeError):self.guard.protect(before,confirmed=False)
        self.assertEqual(self.guard.path.read_bytes(),SOURCE)
        self.assertFalse(self.guard.backup.exists())
    def test_exact_atomic_backup_and_reuse(self):
        before=self.seed()
        self.assertEqual(self.guard.protect(before,confirmed=True),"guarded")
        self.assertEqual(self.guard.path.read_bytes(),guarded(SOURCE))
        self.assertEqual(self.guard.path.stat().st_mode&0o777,0o700)
        self.assertEqual((self.guard.backup/"original.sh").read_bytes(),SOURCE)
        self.assertEqual((self.guard.backup/"original.sh").stat().st_mode&0o777,0o600)
        self.assertEqual(self.guard.protect(self.guard.inspect(),confirmed=True),"guarded")
    def test_unknown_boot_hooks_no_change(self):
        self.seed();other=self.guard.boot/"other";other.write_text("synthetic private")
        with self.assertRaises(RuntimeError):self.guard.inspect()
        self.assertEqual(other.read_text(),"synthetic private")
        self.assertFalse(self.guard.backup.exists())
    def test_changed_script_no_overwrite(self):
        before=self.seed();self.guard.path.write_bytes(SOURCE+b"echo changed\n")
        with self.assertRaises(RuntimeError):self.guard.protect(before,confirmed=True)
        self.assertIn(b"echo changed",self.guard.path.read_bytes())
        self.assertFalse(self.guard.backup.exists())
    def test_partial_backup_preserved(self):
        before=self.seed();self.guard.backup.mkdir(mode=0o700)
        (self.guard.backup/"original.sh").write_bytes(b"partial")
        with self.assertRaises(RuntimeError):self.guard.protect(before,confirmed=True)
        self.assertEqual(self.guard.path.read_bytes(),SOURCE)
        self.assertEqual((self.guard.backup/"original.sh").read_bytes(),b"partial")
    def test_symlink_rejected(self):
        self.seed();p=self.guard.path;p.rename(p.parent/"elsewhere");p.symlink_to(p.parent/"elsewhere")
        with self.assertRaises(RuntimeError):self.guard.inspect()
if __name__=="__main__":unittest.main(verbosity=2)
