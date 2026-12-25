"""Real channel flock and fail-closed read-only gate tests, synthetic root."""
from pathlib import Path
import tempfile,unittest,os,fcntl,hashlib,shutil,json
from unittest.mock import patch
import manual_gate_qa as q
from manual_lifecycle_qa import JOURNAL,ORIGINAL
class Resources:
    def memoria_kb(self):return {"MemAvailable":2*1024*1024}
    def mantenimiento_disponible(self):return True,"synthetic available"
class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.package="BASES = {}\n";self.expected=hashlib.sha256(self.package.encode()).hexdigest()
        self.r=Resources()
        # Pins test protected-file equality; actual installer supplies exact
        # known files. Synthetic expected bytes via patch of constants.
        for n in ("luna_actualizador_motor.py","luna_canal_entrega.py","luna_recursos.py"):
            (self.root/n).write_bytes(n.encode())
        self.ps=patch.multiple(q,
            MOTOR_SHA=hashlib.sha256(b"luna_actualizador_motor.py").hexdigest(),
            CANAL_SHA=hashlib.sha256(b"luna_canal_entrega.py").hexdigest(),
            RESOURCE_SHA=hashlib.sha256(b"luna_recursos.py").hexdigest())
        self.ps.start();self.addCleanup(self.ps.stop)
    def gate(self,**kw):
        with q.channel_lock(self.root) as root:return q.gate_locked(root,self.package,self.expected,self.r,**kw)
    def test_exact_gate(self):self.assertEqual(self.gate(),"verified_gate")
    def test_real_channel_busy(self):
        with q.channel_lock(self.root):
            with self.assertRaisesRegex(RuntimeError,"ocupado"):
                with q.channel_lock(self.root):self.fail("competing lock")
    def test_foreign_lock_symlink_fifo(self):
        p=self.root/q.LOCK;p.symlink_to(self.root/"missing")
        with self.assertRaises(OSError):
            with q.channel_lock(self.root):self.fail("symlink accepted")
        p.unlink();os.mkfifo(p,0o600)
        with self.assertRaises(RuntimeError):
            with q.channel_lock(self.root):self.fail("FIFO accepted")
        self.assertTrue(p.exists())
    def test_paused_preserved(self):
        p=self.root/q.PAUSE;p.write_bytes(b"synthetic stop")
        with self.assertRaisesRegex(RuntimeError,"pausadas"):self.gate()
        self.assertEqual(p.read_bytes(),b"synthetic stop")
    def test_quarantine_preserved(self):
        p=self.root/q.STATE;p.write_text(json.dumps({"bloqueado":self.expected}))
        old=p.read_bytes()
        with self.assertRaisesRegex(RuntimeError,"cuarentena"):self.gate()
        self.assertEqual(p.read_bytes(),old)
    def test_pending_no_new_install_recovery_explicit(self):
        (self.root/JOURNAL).write_bytes(b"synthetic journal")
        (self.root/ORIGINAL).write_bytes(b"synthetic original")
        (self.root/q.PAUSE).write_bytes(b"stop")
        with self.assertRaisesRegex(RuntimeError,"pendiente"):self.gate()
        self.assertEqual(self.gate(recover=True),"recover")
        self.assertTrue((self.root/q.PAUSE).exists())
        self.assertTrue((self.root/JOURNAL).exists())
    def test_unknown_ram_and_disk(self):
        with patch.object(self.r,"memoria_kb",return_value={}):
            with self.assertRaisesRegex(RuntimeError,"RAM"):self.gate()
        with patch.object(self.r,"memoria_kb",return_value={"MemAvailable":100}):
            with self.assertRaisesRegex(RuntimeError,"RAM"):self.gate()
        with patch.object(q.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(20,19,1)):
            with self.assertRaisesRegex(RuntimeError,"almacenamiento"):self.gate()
    def test_wrong_protected_code(self):
        (self.root/"luna_actualizador_motor.py").write_text("different")
        with self.assertRaisesRegex(RuntimeError,"protegida"):self.gate()
if __name__=="__main__":unittest.main(verbosity=2)
