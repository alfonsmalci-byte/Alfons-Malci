import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import luna_ingresos as core
import luna_ingresos_integracion as i
from telegram_luna import Aplicacion

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"db"
        self.owner=SimpleNamespace(chat_id=42,autorizar=lambda chat,kind:(chat==42,False))
        self.msg=[]
        self.telegram=SimpleNamespace(enviar=lambda chat,msg:self.msg.append((chat,msg)))
        self.job=dict(id=1,title="Multilingual Translator",company_name="Synthetic",url="https://remotive.com/remote-jobs/writing/test-1",candidate_required_location="Europe")
        self.calls=0
    def tearDown(self):
        self.temp.cleanup()
    def loader(self):
        self.calls+=1
        return [self.job]
    def worker(self):
        return i.IncomeWorker(self.telegram,self.owner,self.path,self.loader)
    def test_worker_owner_and_duplicate(self):
        w=self.worker(); w.once(); w.once()
        self.assertEqual(self.calls,1)
        self.assertEqual(len(self.msg),1)
        self.assertEqual(self.msg[0][0],42)
        self.assertIn("Remotive",self.msg[0][1])
        self.worker().once()
        self.assertEqual(len(self.msg),1)
    def test_no_owner(self):
        self.owner.chat_id=None;self.worker().once()
        self.assertEqual(self.calls,0);self.assertEqual(self.msg,[])
    def test_pause_persistently(self):
        i.command("/ingresos_pausar","",42,1,path=self.path)
        self.worker().once()
        self.assertEqual(self.calls,0)
        i.command("/ingresos_reanudar","",42,2,path=self.path)
        self.worker().once()
        self.assertEqual(self.calls,1)
    def test_no_region_match(self):
        self.job["candidate_required_location"]="USA"
        self.worker().once()
        self.assertEqual(self.calls,1)
        self.assertEqual(self.msg,[])
    def test_learn_and_replay(self):
        for msg in (1,2,3):
            i.command("/ingresos_resultado","traduccion | 20 | 0 | 60",42,msg,path=self.path)
        again=i.command("/ingresos_resultado","traduccion | 20 | 0 | 60",42,2,path=self.path)
        self.assertIn("ya se registró",again)
        result=i.command("/ingresos","",42,4,path=self.path)
        self.assertIn("3 registros",result); self.assertIn("Prioridad aprendida",result)
        self.assertIn("60.00 EUR",result)
    def test_bad_values_and_id(self):
        for arg in ("web | NaN | 0 | 1","web | 10 | -1 | 1","web | 10 | 0 | -1","wrong"):
            self.assertIn("Usa",i.command("/ingresos_resultado",arg,42,1,path=self.path))
        self.assertIn("identificador",i.command("/ingresos_resultado","web | 10 | 0 | 1",42,None,path=self.path))
        with core.db_open(self.path) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM results").fetchone()[0],0)
    def test_real_handler_rejects_other_chat_and_handles_owner(self):
        app=Aplicacion.__new__(Aplicacion);app.telegram=self.telegram;app.propietario=self.owner
        with patch.object(i,"db_path",return_value=self.path):
            app.manejar({"chat":{"id":7,"type":"private"},"text":"/ingresos","message_id":1})
            self.assertFalse(self.path.exists())
            app.manejar({"chat":{"id":42,"type":"private"},"text":"/ingresos","message_id":2})
            self.assertTrue(self.path.exists())
        self.assertIn("bot privado",self.msg[0][1])
        self.assertIn("LUNA INGRESOS",self.msg[1][1])
    def test_manual_wakes_without_network(self):
        w=self.worker()
        i.command("/ingresos_buscar","",42,1,w,self.path)
        self.assertTrue(w.wake.is_set()); self.assertEqual(self.calls,0)
    def test_stop_after_start(self):
        self.owner.chat_id=None
        w=self.worker();w.start();w.stop()
        self.assertFalse(w.thread.is_alive())

if __name__=="__main__": unittest.main()
