import os,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
import luna_entrega_telegram as e
F=("budget","50","7","cajas","8")
SIG="a"*64
DATE=1790000000
class Context(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.reg=e.RegistroEntrega(self.root,bot_id=123)
        self.side=self.root/".luna_contexto_local_ack.json"
    def prepare(self):
        self.reg.reservar(100,42,SIG,DATE)
        self.reg.finalizar(True)
        self.assertTrue(self.reg.guardar_contexto_local(42,100,DATE,SIG,F))
    def reopen(self):
        self.reg=e.RegistroEntrega(self.root,bot_id=123)
    def test_restart_once_after_confirmed_poll(self):
        self.prepare()
        self.assertEqual(self.side.stat().st_mode&0o777,0o600)
        self.reg.confirmar_sondeo(101,[])
        before=self.reg.path.read_bytes()
        self.reopen()
        self.assertEqual(self.reg.tomar_contexto_local(42,DATE+7),F)
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+7))
        self.assertEqual(self.reg.path.read_bytes(),before)
    def test_wrong_owner(self):
        self.prepare();self.reopen()
        self.assertIsNone(self.reg.tomar_contexto_local(43,DATE+1))
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_interrupted_reserve(self):
        self.prepare()
        self.reg.reservar(107,42,"b"*64,DATE+7)
        self.reopen()
        self.assertEqual(self.reg.d["incidencias"],1)
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+8))
    def test_intervening_success(self):
        self.prepare()
        self.reg.reservar(107,42,"b"*64,DATE+7)
        self.reg.finalizar(True);self.reopen()
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+8))
    def test_no_ack_or_no_finalize(self):
        self.reg.reservar(100,42,SIG,DATE)
        self.assertFalse(self.reg.guardar_contexto_local(42,100,DATE,SIG,F))
        self.reg.finalizar(False)
        # Production must not call guardar after a false finalizer.
        # The sidecar API alone also needs to enforce this.
        self.assertFalse(self.reg.guardar_contexto_local(42,100,DATE,SIG,F))
    def test_epoch(self):
        self.prepare();self.reg.confirmar_sondeo(101,[])
        self.reg._reset(5);self.reopen()
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_expired_clock(self):
        with patch.object(e.RegistroEntrega,"_context_clock",return_value=[1000000,2000000]):self.prepare()
        with patch.object(e.RegistroEntrega,"_context_clock",return_value=[1600001,2600001]):
            self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_clock_rewind(self):
        with patch.object(e.RegistroEntrega,"_context_clock",return_value=[1000000,2000000]):self.prepare()
        with patch.object(e.RegistroEntrega,"_context_clock",return_value=[1000100,1999999]):
            self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_invalid_date(self):
        self.prepare()
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE-1))
    def test_malformed(self):
        self.prepare()
        self.side.write_text('{"schema":1,"schema":1}')
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_symlink_preserved(self):
        protected=self.root/"protected";protected.write_text("unchanged")
        self.side.symlink_to(protected)
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
        self.assertEqual(protected.read_text(),"unchanged")
        self.assertTrue(self.side.is_symlink())
    def test_failed_consume(self):
        self.prepare()
        with patch.object(e,"_atomic",side_effect=OSError("test failure")):
            self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
        self.reg.reservar(107,42,"b"*64,DATE+7)
        self.reg.finalizar(True);self.reopen()
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+8))
    def test_failed_write(self):
        self.reg.reservar(100,42,SIG,DATE);self.reg.finalizar(True)
        with patch.object(e,"_atomic",side_effect=OSError("test failure")):
            self.assertFalse(self.reg.guardar_contexto_local(42,100,DATE,SIG,F))
        self.reopen();self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
    def test_explicit_forget(self):
        self.prepare();self.assertTrue(self.reg.olvidar_contexto_local());self.reopen()
        self.assertIsNone(self.reg.tomar_contexto_local(42,DATE+1))
if __name__=="__main__":unittest.main(verbosity=2)
