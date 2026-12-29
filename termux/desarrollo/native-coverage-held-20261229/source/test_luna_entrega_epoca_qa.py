"""Non-acknowledging probes, observed queue, restart and random-ID epochs."""
import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
from luna_entrega_telegram import (RegistroEntrega,CicloSondeo,identidad,
    EntregaError,EpocaNoComprobable,ARCHIVO,GAP,MAX_PENDING)
SRC=Path(__file__).resolve().parent
DATE=1790000000
def update(i,date=DATE,mid=None,chat=42,text="synthetic confidential"):
    return {"update_id":i,"message":{"message_id":i+1 if mid is None else mid,
            "date":date,"chat":{"type":"private","id":chat},"text":text}}
class Test(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.app=Mock();self.app.propietario.chat_id=42;self.bot=Mock()
    def registry(self):return RegistroEntrega(self.root,bot_id=123)
    def batch(self,r,items,off=None):
        r.confirmar_sondeo(off,items)
        return tl.procesar_lote(r,self.app,self.bot,items)
    def test_idle_empty_then_lower_even_without_clock(self):
        r=self.registry();self.batch(r,[update(900)])
        self.batch(r,[],901)
        self.assertTrue(r.d["cola_vacia"])
        r=self.registry();self.assertEqual(r.offset,901)
        self.batch(r,[update(12,DATE+GAP)])
        self.assertEqual((r.offset,r.d["epoca"],self.app.manejar.call_count),(13,1,2))
        self.assertEqual(self.registry().offset,13)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),13)
    def test_offline_unacknowledged_old_date_then_random_lower(self):
        r=self.registry();self.batch(r,[update(900)])
        r=self.registry()
        self.batch(r,[update(9,DATE+GAP)])
        self.assertEqual((r.offset,r.d["epoca"],self.app.manejar.call_count),(10,1,2))
        self.assertNotIn("synthetic confidential",(self.root/ARCHIVO).read_text())
    def test_short_gap_lower_fails_before_any_effect_or_cursor(self):
        r=self.registry();self.batch(r,[update(900)])
        before=(self.root/ARCHIVO).read_bytes()
        with self.assertRaises(EpocaNoComprobable):
            self.batch(r,[update(8,DATE+3),update(901,DATE+3)])
        self.assertEqual((self.root/ARCHIVO).read_bytes(),before)
        self.assertEqual((r.offset,self.app.manejar.call_count),(901,1))
    def test_duplicate_after_ack_timeout_and_restart(self):
        r=self.registry();self.batch(r,[update(900),update(901,DATE+1)])
        r=self.registry()
        # Even if the server response to acknowledgement was lost, retry
        # only with offset omitted. Replay of exact identities has no effects.
        self.batch(r,[update(900),update(901,DATE+1)])
        self.assertEqual(self.app.manejar.call_count,2)
        self.batch(r,[update(902,DATE+2)],902)
        self.assertEqual(self.app.manejar.call_count,3)
        self.assertEqual([x["id"] for x in r.d["pendientes"]],[902])
        self.batch(r,[],903)
        self.assertEqual(r.d["pendientes"],[])
    def test_same_id_other_message_not_a_duplicate(self):
        r=self.registry();self.batch(r,[update(900)])
        with self.assertRaises(EpocaNoComprobable):self.batch(r,[update(900,DATE,mid=777)])
        self.assertEqual(self.app.manejar.call_count,1)
    def test_missing_identity_lower_never_replayed(self):
        r=self.registry();r.reservar(900,42);r.finalizar(True)
        with self.assertRaises(EpocaNoComprobable):self.batch(r,[{"update_id":900}])
        self.assertEqual(r.offset,901);self.app.manejar.assert_not_called()
    def test_no_empty_proof_on_legacy_migration(self):
        tl.guardar_offset(901,self.root/"memoria_telegram_offset.json")
        r=self.registry()
        with self.assertRaises(EpocaNoComprobable):self.batch(r,[update(9,DATE+GAP)])
        self.assertEqual(r.offset,901)
        self.batch(r,[])
        self.batch(r,[update(9,DATE+GAP)])
        self.assertEqual(r.offset,10)
    def test_receipt_v1_migration_and_incident_survives_reset(self):
        data={"schema":1,"cursor":901,"active":None,"incidencias":1,
              "ultima":{"id":900,"owner":None,"at":DATE,"aviso_intentado":True}}
        path=self.root/ARCHIVO;path.write_text(json.dumps(data));path.chmod(0o600)
        tl.guardar_offset(901,self.root/"memoria_telegram_offset.json")
        r=self.registry();self.assertEqual(r.d["schema"],2)
        self.batch(r,[]);self.batch(r,[update(9)])
        self.assertEqual((r.d["epoca"],r.d["incidencias"],r.d["ultima"]["id"]),(1,1,900))
        r=self.registry();self.assertEqual(r.d["ultima"]["epoca"],0)
    def test_reset_interrupt_before_legacy_write(self):
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        code="""import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_entrega_telegram import RegistroEntrega
r=RegistroEntrega(Path(sys.argv[2]),bot_id=123)
r._write_offset=lambda:os._exit(79)
r.planificar([{'update_id':5}])
raise AssertionError('unreachable effect')
"""
        p=subprocess.run([sys.executable,"-I","-c",code,str(SRC),str(self.root)],timeout=10)
        self.assertEqual(p.returncode,79)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),901)
        r=self.registry()
        self.assertEqual((r.offset,r.d["epoca"],r.d["reiniciando"]),(5,1,None))
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),5)
        self.batch(r,[update(5)])
        self.assertEqual(r.offset,6)
    def test_reset_interrupt_after_legacy_write(self):
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        code="""import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_entrega_telegram import RegistroEntrega
r=RegistroEntrega(Path(sys.argv[2]),bot_id=123)
save=r._save
def crash():
    if r.d['reiniciando'] is None:os._exit(79)
    save()
r._save=crash
r.planificar([{'update_id':5}])
raise AssertionError('unreachable effect')
"""
        p=subprocess.run([sys.executable,"-I","-c",code,str(SRC),str(self.root)],timeout=10)
        self.assertEqual(p.returncode,79)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),5)
        r=self.registry();self.assertEqual((r.offset,r.d["reiniciando"]),(5,None))
        self.batch(r,[update(5)]);self.assertEqual(r.offset,6)
    def test_cross_epoch_legacy_mismatch_not_max(self):
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        self.batch(r,[update(5)])
        tl.guardar_offset(901,self.root/"memoria_telegram_offset.json")
        before=(self.root/ARCHIVO).read_bytes()
        with self.assertRaises(EntregaError):self.registry()
        self.assertEqual((self.root/ARCHIVO).read_bytes(),before)
    def test_active_interrupt_after_reset_restores_only_current_epoch(self):
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        r.planificar([update(5)])
        f,d=identidad(update(5))
        r.reservar(5,42,f,d)
        tl.guardar_offset(5,self.root/"memoria_telegram_offset.json")
        r=self.registry()
        self.assertEqual((r.offset,r.d["incidencias"]),(6,1))
        self.batch(r,[update(5)]);self.assertEqual(self.app.manejar.call_count,1)
    def test_prior_build_forward_invalidates_old_empty_proof(self):
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        tl.guardar_offset(1000,self.root/"memoria_telegram_offset.json")
        r=self.registry();self.assertFalse(r.d["cola_vacia"]);self.assertIsNone(r.d["fecha"])
        with self.assertRaises(EpocaNoComprobable):self.batch(r,[update(5)])
    def test_bot_identity_not_rebound(self):
        self.registry();before=(self.root/ARCHIVO).read_bytes()
        with self.assertRaises(EntregaError):RegistroEntrega(self.root,bot_id=456)
        self.assertEqual((self.root/ARCHIVO).read_bytes(),before)
    def test_physical_clock_never_ack_after_suspension_or_timeout(self):
        now=[1.0];c=CicloSondeo(reloj=lambda:now[0])
        self.assertIsNone(c.tomar())
        c.observar([update(900)]);now[0]+=7*86400
        self.assertIsNone(c.tomar())
        c.observar([update(5)]);now[0]+=1
        self.assertEqual(c.tomar(),6)
        # Consumed once; failure or restart cannot repeat it.
        self.assertIsNone(c.tomar())
        c.observar([]);self.assertIsNone(c.tomar())
        c.observar([update(6)]);c.cancelar();self.assertIsNone(c.tomar())
        now[0]+=7*86400
        with self.assertRaises(EpocaNoComprobable):c.observar([])
        self.assertIsNone(c.tomar())
    def test_no_resume_clock_no_effect_permission(self):
        c=CicloSondeo(reloj=lambda:None);c.tomar()
        with self.assertRaises(EpocaNoComprobable):c.observar([update(9)])
        self.assertIsNone(c.tomar())
    def test_partial_ack_never_exceeds_observed_batch(self):
        r=self.registry();self.batch(r,[update(100),update(101),update(102)])
        r=self.registry();c=CicloSondeo(reloj=lambda:1.)
        self.batch(r,[update(100)]);c.tomar();c.observar([update(100)])
        self.assertEqual(c.tomar(),101)
        self.batch(r,[update(101),update(102)],101)
        self.assertEqual(self.app.manejar.call_count,3)
    def test_stale_backup_cursor_not_restored(self):
        from automejora_luna import SistemaAutomejora,JSON_PRIVATE_FILES
        r=self.registry();self.batch(r,[update(900)]);self.batch(r,[],901)
        self.batch(r,[update(5)])
        name="memoria_telegram_offset.json"
        self.assertNotIn(name,JSON_PRIVATE_FILES)
        (self.root/name).write_text("corrupt");before=(self.root/name).read_bytes()
        self.assertFalse(SistemaAutomejora(self.root)._restaurar_memoria(name)[0])
        self.assertEqual((self.root/name).read_bytes(),before)
    def test_batch_is_bounded_even_when_server_ack_is_ambiguous(self):
        r=self.registry()
        for start in (100,200):
            self.batch(r,[update(i) for i in range(start,start+100)])
        self.assertEqual(len(r.d["pendientes"]),MAX_PENDING)
        self.assertLess((self.root/ARCHIVO).stat().st_size,32768)
        with self.assertRaises(EpocaNoComprobable):self.batch(r,[update(300)])
        self.assertEqual(self.app.manejar.call_count,200)
        self.batch(r,[update(300)],300);self.assertEqual(self.app.manejar.call_count,201)

# Use the actual Telegram entry and actual application handlers against a
# deterministic synthetic server. The seam blocks every external socket.
ACTUAL=r"""
import sys,io,json,os,socket,time
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
import telegram_luna as tl
from luna_entrega_telegram import CicloSondeo,GAP
mode=sys.argv[2];polls=0;sends=0
def blocked(*a,**k):raise AssertionError("unexpected external socket")
socket.socket.connect=blocked;socket.socket.connect_ex=blocked
socket.getaddrinfo=blocked;socket.create_connection=blocked
sleep=time.sleep
def sleeper(seconds):
    if mode in ("unknown","stale") and seconds==30:raise KeyboardInterrupt
    return sleep(seconds)
tl.time.sleep=sleeper
if mode=="stale":
    real_clock=time.clock_gettime(time.CLOCK_BOOTTIME)
    samples=iter([real_clock,real_clock+GAP])
    tl.CicloSondeo=lambda:CicloSondeo(reloj=lambda:next(samples))
def item(i,date,text):
    return {"update_id":i,"message":{"message_id":i+1,"date":date,
            "chat":{"id":42,"type":"private"},"text":text}}
def fake(req,timeout):
    global polls,sends
    prefix="https://api.telegram.org/bot123:synthetic/"
    assert req.full_url.startswith(prefix),"unexpected external transport"
    method=req.full_url[len(prefix):];payload=json.loads(req.data or b"{}")
    if method=="getMe":result={"id":123,"is_bot":True,"username":"qa_bot"}
    elif method=="getWebhookInfo":result={"url":"","pending_update_count":0}
    elif method=="getMyCommands":result=[{"command":"estado","description":"Estado de Luna"},{"command":"ayuda","description":"Ayuda breve"}]
    elif method=="getUpdates":
        polls+=1
        with (root/"polls").open("a") as out:out.write(str(payload.get("offset"))+"\n")
        if "offset" in payload:assert payload["timeout"]==0 and timeout==15
        else:assert payload["timeout"]==45 and timeout==55
        if mode in ("unknown","stale"):
            assert polls==1 and "offset" not in payload
            result=[item(5,1790000000+GAP,"17+35×2")]
        elif polls==1:
            assert "offset" not in payload
            result=[item(900,1790000000,"/version")]
        elif polls==2:
            assert payload["offset"]==901
            # Server has acknowledged the previous update, but response
            # may be lost. Retry must not send the 901 offset again.
            if mode=="lost_ack":raise TimeoutError("synthetic response lost")
            result=[]
        elif polls==3:
            assert "offset" not in payload
            result=[item(5,1790000000+GAP,"17+35×2")]
        elif polls==4:
            assert payload["offset"]==6
            result=[]
        else:
            assert "offset" not in payload
            raise KeyboardInterrupt
    elif method=="sendMessage":
        assert payload["chat_id"]==42
        sends+=1
        assert mode not in ("unknown","stale")
        if sends==2:assert "87" in payload["text"]
        with (root/"sends").open("a") as out:out.write(str(sends)+"\n")
        result={"message_id":sends,"chat":{"id":42}}
    elif method=="sendChatAction":result=True
    else:raise AssertionError("unexpected method "+method)
    return io.BytesIO(json.dumps({"ok":True,"result":result}).encode())
tl._abrir_api=fake
try:tl.ejecutar()
except KeyboardInterrupt:pass
"""
class ActualEpoch(unittest.TestCase):
    def execute(self,mode):
        import shutil,os
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name)/"luna";root.mkdir()
        for f in SRC.glob("*.py"):shutil.copy2(f,root/f.name)
        (root/".env").write_text("TELEGRAM_TOKEN=123:synthetic\n")
        (root/".telegram_owner").write_text("42");(root/".telegram_owner").chmod(0o600)
        history=root/"memoria_telegram.json";history.write_text('{"42":[]}');history.chmod(0o600)
        if mode=="unknown":tl.guardar_offset(901,root/"memoria_telegram_offset.json")
        # A committed synthetic receipt with no empty-queue proof, not an
        # implicit migration in the real startup path under test.
        RegistroEntrega(root,bot_id=123)
        env={"HOME":temp.name,"TMPDIR":temp.name,"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
        p=subprocess.run([sys.executable,"-I","-c",ACTUAL,str(root),mode],env=env,cwd=root,capture_output=True,text=True,timeout=25)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        state=json.loads((root/ARCHIVO).read_text())
        return root,state
    def test_idle_then_new_epoch_real_handler(self):
        root,state=self.execute("epoch")
        self.assertEqual((root/"polls").read_text().splitlines(),["None","901","None","6","None"])
        self.assertEqual((root/"sends").read_text().splitlines(),["1","2"])
        self.assertEqual((state["cursor"],state["epoca"],state["cola_vacia"]),(6,1,True))
    def test_ack_accepted_but_timeout_then_lower_real_handler(self):
        root,state=self.execute("lost_ack")
        self.assertEqual((root/"polls").read_text().splitlines(),["None","901","None","6","None"])
        self.assertEqual((root/"sends").read_text().splitlines(),["1","2"])
        self.assertEqual((state["cursor"],state["epoca"]),(6,1))
    def test_unknown_legacy_lower_real_entry_never_ack(self):
        root,state=self.execute("unknown")
        self.assertEqual((root/"polls").read_text().splitlines(),["None"])
        self.assertFalse((root/"sends").exists())
        self.assertEqual(state["cursor"],901)
    def test_stale_http_reply_no_effect_or_ack(self):
        root,state=self.execute("stale")
        self.assertEqual((root/"polls").read_text().splitlines(),["None"])
        self.assertFalse((root/"sends").exists())
        self.assertIsNone(state["cursor"]);self.assertFalse(state["cola_vacia"])

if __name__=="__main__":unittest.main(verbosity=2)
