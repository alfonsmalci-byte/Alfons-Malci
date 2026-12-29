"""Private receipt, real subprocess interruption and actual Telegram
entry with synthetic transport; no genuine provider/bot credentials."""
import os,sys,stat,tempfile,json,time,subprocess,shutil,unittest,fcntl
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
from luna_entrega_telegram import RegistroEntrega,EntregaError,ARCHIVO
from luna_reparacion_segura import lock_obsoleto
SRC=Path(__file__).resolve().parent
def update(i,chat=42,text="synthetic"):
    return {"update_id":i,"message":{"chat":{"id":chat,"type":"private"},"text":text}}
class Test(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def test_handler_failure_unknown_no_replay_and_subsequent_update(self):
        r=RegistroEntrega(self.root);app=Mock();app.propietario.chat_id=42
        app.manejar.side_effect=[tl.LunaError("private synthetic text"),None]
        bot=Mock()
        self.assertEqual(tl.procesar_lote(r,app,bot,[update(10),update(11)]),12)
        self.assertEqual(app.manejar.call_count,2);bot.enviar.assert_called_once()
        raw=(self.root/ARCHIVO).read_text()
        self.assertNotIn("private synthetic",raw);self.assertNotIn("synthetic",raw)
        self.assertEqual(json.loads(raw)["incidencias"],1)
        n=RegistroEntrega(self.root);self.assertEqual(n.offset,12)
        self.assertFalse(n.tomar_aviso(42))
        with self.assertRaises(EntregaError):n.reservar(10,42)
    def test_send_notice_ambiguous_never_repeated(self):
        r=RegistroEntrega(self.root);r.reservar(1,42);r.finalizar(False)
        bot=Mock();bot.enviar.side_effect=tl.LunaError("synthetic timeout")
        owner=Mock(chat_id=42)
        tl.avisar_entrega(r,bot,owner);tl.avisar_entrega(RegistroEntrega(self.root),bot,owner)
        self.assertEqual(bot.enviar.call_count,1)
    def test_owner_changed_no_notice(self):
        r=RegistroEntrega(self.root);r.reservar(1,42);r.finalizar(False)
        self.assertFalse(r.tomar_aviso(43));self.assertFalse(r.tomar_aviso(42))
    def test_unauthorized_message_no_failure_notice(self):
        app=Mock();app.propietario.chat_id=42;app.manejar.side_effect=tl.LunaError("synthetic")
        bot=Mock();r=RegistroEntrega(self.root)
        tl.procesar_lote(r,app,bot,[update(2,43)])
        bot.enviar.assert_not_called();self.assertEqual(r.offset,3)
    def test_actual_process_death_after_effect_before_finalize(self):
        code="""import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_entrega_telegram import RegistroEntrega
root=Path(sys.argv[2]);r=RegistroEntrega(root)
r.reservar(100,42)
(root/'synthetic-effect').write_text('once')
os._exit(79)
"""
        p=subprocess.run([sys.executable,"-I","-c",code,str(SRC),str(self.root)],timeout=10)
        self.assertEqual(p.returncode,79)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),101)
        r=RegistroEntrega(self.root)
        self.assertEqual(r.offset,101);self.assertIn("1.",r.resumen());self.assertEqual((self.root/"synthetic-effect").read_text(),"once")
        self.assertTrue(r.tomar_aviso(42));self.assertFalse(RegistroEntrega(self.root).tomar_aviso(42))
        with self.assertRaises(EntregaError):r.reservar(100,42)
    def test_die_after_receipt_before_legacy_cursor(self):
        code="""import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_entrega_telegram import RegistroEntrega
r=RegistroEntrega(Path(sys.argv[2]))
r._write_offset=lambda:os._exit(79)
r.reservar(100,42)
raise AssertionError('unreachable effect')
"""
        p=subprocess.run([sys.executable,"-I","-c",code,str(SRC),str(self.root)],timeout=10)
        self.assertEqual(p.returncode,79)
        self.assertFalse((self.root/"memoria_telegram_offset.json").exists())
        r=RegistroEntrega(self.root);self.assertEqual(r.offset,101)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),101)
        self.assertIn("1.",r.resumen())
    def test_previous_build_advanced_cursor_never_rewind(self):
        r=RegistroEntrega(self.root);r.reservar(7,42)
        tl.guardar_offset(20,self.root/"memoria_telegram_offset.json")
        n=RegistroEntrega(self.root);self.assertEqual(n.offset,20)
        self.assertEqual(n.d["cursor"],20);self.assertEqual(n.d["incidencias"],1)
    def test_corrupt_state_and_symlink_fail_closed(self):
        p=self.root/ARCHIVO;p.write_bytes(b"broken");p.chmod(0o600)
        with self.assertRaises(EntregaError):RegistroEntrega(self.root)
        self.assertEqual(p.read_bytes(),b"broken")
        p.unlink();secret=self.root/"synthetic";secret.write_text("unchanged")
        p.symlink_to(secret)
        with self.assertRaises((EntregaError,OSError)):RegistroEntrega(self.root)
        self.assertEqual(secret.read_text(),"unchanged")
    def test_lock_fifo_or_symlink_never_truncated(self):
        path=self.root/"lock";os.mkfifo(path,0o600)
        with patch.object(tl,"LOCK_FILE",path),self.assertRaises(tl.LunaError):tl.adquirir_bloqueo()
        self.assertTrue(stat.S_ISFIFO(path.lstat().st_mode))
        self.assertFalse(lock_obsoleto(path,limpiar=True)[0])
        path.unlink();target=self.root/"synthetic";target.write_text("unchanged");path.symlink_to(target)
        with patch.object(tl,"LOCK_FILE",path),self.assertRaises(tl.LunaError):tl.adquirir_bloqueo()
        self.assertEqual(target.read_text(),"unchanged")
    def test_unknown_lock_content_preserved(self):
        p=self.root/"lock";p.write_text("synthetic private")
        with patch.object(tl,"LOCK_FILE",p),self.assertRaises(tl.LunaError):tl.adquirir_bloqueo()
        self.assertFalse(lock_obsoleto(p,limpiar=True)[0]);self.assertEqual(p.read_text(),"synthetic private")
    def test_stale_legacy_cursor_moves_forward_from_receipt(self):
        r=RegistroEntrega(self.root);r.reservar(100,42);r.finalizar(True)
        tl.guardar_offset(50,self.root/"memoria_telegram_offset.json")
        n=RegistroEntrega(self.root);self.assertEqual(n.offset,101)
        self.assertEqual(tl.cargar_offset(self.root/"memoria_telegram_offset.json"),101)
    def test_corrupt_legacy_cursor_not_rewritten(self):
        p=self.root/"memoria_telegram_offset.json";p.write_text("not a cursor");p.chmod(0o600)
        with self.assertRaises(EntregaError):RegistroEntrega(self.root)
        self.assertEqual(p.read_text(),"not a cursor")
    def test_receipt_private_backup_audit_and_no_autorestore(self):
        import luna_recuperacion_datos as backup
        from automejora_luna import SistemaAutomejora,JSON_PRIVATE_FILES
        r=RegistroEntrega(self.root);r.reservar(10,42);r.finalizar(False)
        r.tomar_aviso(42)
        dest=self.root/".luna_backups"/"automejora"/"memoria-20261224";dest.mkdir(parents=True)
        backup.guardar_diario(self.root,dest)
        self.assertEqual((dest/ARCHIVO).read_bytes(),(self.root/ARCHIVO).read_bytes())
        self.assertEqual((dest/ARCHIVO).stat().st_mode&0o777,0o600)
        self.assertEqual(backup.ensayar(self.root),(2,0,0))
        self.assertNotIn(ARCHIVO,JSON_PRIVATE_FILES)
        self.assertNotIn("memoria_telegram_offset.json",JSON_PRIVATE_FILES)
        before=(self.root/ARCHIVO).read_bytes()
        self.assertFalse(SistemaAutomejora(self.root)._restaurar_memoria(ARCHIVO)[0])
        self.assertEqual((self.root/ARCHIVO).read_bytes(),before)
    def _backup_pair(self):
        import luna_recuperacion_datos as backup
        r=RegistroEntrega(self.root,bot_id=11)
        r.reservar(10,42);r.finalizar(True)
        dest=self.root/".luna_backups"/"automejora"/"memoria-20261229"
        dest.mkdir(parents=True)
        return backup,r,dest
    def test_backup_captures_one_generation_during_actual_cursor_advance(self):
        backup,r,dest=self._backup_pair()
        orig=backup._conservar
        def interleaved(root,src,slot,n,**kwargs):
            result=orig(root,src,slot,n,**kwargs)
            if n==backup.DELIVERY[0]:
                r.reservar(11,42);r.finalizar(True)
            return result
        with patch.object(backup,"_conservar",interleaved):
            self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":2,"pendientes":0})
        self.assertEqual((dest/backup.DELIVERY[0]).read_text(),"11")
        self.assertEqual(json.loads((dest/ARCHIVO).read_bytes())["cursor"],11)
        self.assertEqual(r.offset,12)
        self.assertEqual(backup.ensayar(self.root),(2,0,0))
        self.assertEqual(backup.comprobar_diario(self.root,dest),{"confirmadas":2,"pendientes":0})
        before={n:(dest/n).read_bytes() for n in backup.DELIVERY}
        self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":2,"pendientes":0})
        self.assertEqual(before,{n:(dest/n).read_bytes() for n in backup.DELIVERY})
    def test_backup_mixed_authenticated_generation_is_not_confirmed(self):
        backup,r,dest=self._backup_pair()
        cursor=backup.DELIVERY[0]
        self.assertTrue(backup._conservar(self.root,self.root/cursor,dest,cursor))
        r.reservar(11,42);r.finalizar(True)
        self.assertTrue(backup._conservar(self.root,self.root/ARCHIVO,dest,ARCHIVO))
        before={n:(dest/n).read_bytes() for n in backup.DELIVERY}
        for fn in (backup.guardar_diario,backup.comprobar_diario):
            self.assertEqual(fn(self.root,dest),{"confirmadas":0,"pendientes":2})
        self.assertEqual(backup.ensayar(self.root),(0,2,0))
        self.assertEqual(before,{n:(dest/n).read_bytes() for n in backup.DELIVERY})
    def test_backup_partial_resume_only_same_generation(self):
        backup,r,dest=self._backup_pair();cursor=backup.DELIVERY[0]
        self.assertTrue(backup._conservar(self.root,self.root/cursor,dest,cursor))
        original=(dest/cursor).read_bytes()
        self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":2,"pendientes":0})
        self.assertEqual((dest/cursor).read_bytes(),original)
        new=dest.with_name("memoria-20261230");new.mkdir()
        self.assertTrue(backup._conservar(self.root,self.root/cursor,new,cursor))
        r.reservar(11,42);r.finalizar(True)
        self.assertEqual(backup.guardar_diario(self.root,new),{"confirmadas":0,"pendientes":2})
        self.assertFalse((new/ARCHIVO).exists())
        self.assertEqual((new/cursor).read_bytes(),original)
        self.assertEqual(backup.ensayar(self.root),(0,1,1))
    def test_backup_rejects_active_or_unstable_generation(self):
        backup,r,dest=self._backup_pair()
        r.reservar(11,42)
        self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":0,"pendientes":2})
        self.assertFalse((dest/ARCHIVO).exists())
        r.finalizar(True)
        import luna_entrega_telegram as delivery
        read=delivery._read;triggered=False
        def advance(path):
            nonlocal triggered
            data=read(path)
            if not triggered and path==self.root/ARCHIVO:
                triggered=True;r.reservar(12,42);r.finalizar(True)
            return data
        with patch.object(delivery,"_read",advance):
            self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":0,"pendientes":2})
        self.assertFalse((dest/ARCHIVO).exists())
        self.assertEqual(backup.guardar_diario(self.root,dest),{"confirmadas":2,"pendientes":0})
    def test_backup_actual_child_interruption_recovers_without_rewinding(self):
        backup,r,dest=self._backup_pair()
        code="""
import sys,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import luna_recuperacion_datos as b
orig=b._conservar
def interrupt(root,src,slot,n,**kw):
    result=orig(root,src,slot,n,**kw)
    if n==b.DELIVERY[0]:os._exit(79)
    return result
b._conservar=interrupt
b.guardar_diario(Path(sys.argv[2]),Path(sys.argv[3]))
"""
        for advance in (False,True):
            slot=dest if not advance else dest.with_name("memoria-20261230")
            if advance:slot.mkdir()
            proc=subprocess.run([sys.executable,"-I","-S","-B","-c",code,str(SRC),str(self.root),str(slot)],timeout=6)
            self.assertEqual(proc.returncode,79)
            cursor=backup.DELIVERY[0];saved=(slot/cursor).read_bytes()
            self.assertFalse((slot/ARCHIVO).exists())
            if advance:r.reservar(11,42);r.finalizar(True)
            state=backup.guardar_diario(self.root,slot)
            self.assertEqual(state,{"confirmadas":0,"pendientes":2} if advance else {"confirmadas":2,"pendientes":0})
            self.assertEqual((slot/cursor).read_bytes(),saved)
            self.assertEqual((slot/ARCHIVO).exists(),not advance)
        self.assertEqual(r.offset,12)
        self.assertEqual((self.root/backup.DELIVERY[0]).read_text(),"12")
    def test_backup_no_cross_day_join_or_legacy_reseal(self):
        backup,r,dest=self._backup_pair();cursor=backup.DELIVERY[0]
        self.assertTrue(backup._conservar(self.root,self.root/ARCHIVO,dest,ARCHIVO))
        new=dest.with_name("memoria-20261230");new.mkdir()
        self.assertTrue(backup._conservar(self.root,self.root/cursor,new,cursor))
        self.assertEqual(backup.ensayar(self.root),(0,1,1))
        legacy=new.with_name("memoria-20261231");legacy.mkdir()
        (legacy/cursor).write_bytes((self.root/cursor).read_bytes());(legacy/cursor).chmod(0o600)
        self.assertEqual(backup.guardar_diario(self.root,legacy),{"confirmadas":0,"pendientes":2})
        self.assertFalse((legacy/ARCHIVO).exists())
    def test_backup_legacy_cursor_and_fresh_receipt_archive_separately(self):
        import luna_recuperacion_datos as backup
        d=self.root/".luna_backups"/"automejora"/"memoria-20261229";d.mkdir(parents=True)
        cursor=backup.DELIVERY[0];tl.guardar_offset(17,self.root/cursor)
        self.assertEqual(backup.guardar_diario(self.root,d),{"confirmadas":1,"pendientes":0})
        self.assertEqual(backup.ensayar(self.root),(1,0,0))
        # Isolated new owner fixture, no earlier cursor: receipt has null cursor.
        other=self.root/"new";other.mkdir()
        reg=RegistroEntrega(other,bot_id=11)
        d2=other/".luna_backups"/"automejora"/"memoria-20261229";d2.mkdir(parents=True)
        self.assertEqual(backup.guardar_diario(other,d2),{"confirmadas":1,"pendientes":0})
        self.assertEqual(backup.ensayar(other),(1,0,0))
    def test_lock_flock_kept_by_descriptor(self):
        p=self.root/"lock"
        with patch.object(tl,"LOCK_FILE",p):
            with tl.adquirir_bloqueo() as a:
                self.assertEqual(p.read_text(),str(os.getpid()))
                with self.assertRaises(tl.LunaError):tl.adquirir_bloqueo()
                self.assertFalse(lock_obsoleto(p,limpiar=True)[0])
            self.assertTrue(lock_obsoleto(p,limpiar=True)[0]);self.assertEqual(p.read_text(),"")
    def test_batches_sorted_reject_stale_before_effect(self):
        for result in ([{"update_id":3},{"update_id":2}],[{"update_id":1}]):
            bot=tl.TelegramBot("123:synthetic",solicitante=lambda *a,**k:{"ok":True,"result":result})
            if len(result)==2:self.assertEqual([x["update_id"] for x in bot.actualizaciones(2)],[2,3])
            else:
                with self.assertRaises(tl.LunaError):bot.actualizaciones(2)
    def test_send_malformed_ack_no_repetition(self):
        for result in ({},{"message_id":0,"chat":{"id":42}},{"message_id":1,"chat":{"id":43}},{"message_id":True,"chat":{"id":42}}):
            api=Mock(return_value={"ok":True,"result":result});bot=tl.TelegramBot("123:synthetic",solicitante=api)
            with self.assertRaisesRegex(tl.LunaError,"0/1 partes confirmadas"):bot.enviar(42,"fixture")
            self.assertEqual(api.call_count,1)
    def test_waits_until_both_journals_closed(self):
        a=self.root/".luna_transaccion_actualizacion.json";b=self.root/".luna_manual_lifecycle_qa.json"
        a.touch();b.touch();calls=[]
        def wait(_):
            calls.append(1)
            (a if len(calls)==1 else b).unlink()
        tl.esperar_transaccion(self.root,dormir=wait)
        self.assertEqual(calls,[1,1])

HARNESS=r'''
import sys,io,json,os,socket
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
import telegram_luna as tl
def blocked(*a,**k):raise AssertionError("unexpected external socket")
socket.socket.connect=blocked;socket.socket.connect_ex=blocked
socket.getaddrinfo=blocked;socket.create_connection=blocked
polls=0;send_count=0;mode=sys.argv[2]
def fake(req,timeout):
    global polls,send_count
    prefix="https://api.telegram.org/bot123:synthetic/"
    assert req.full_url.startswith(prefix),"unexpected external transport"
    method=req.full_url[len(prefix):];payload=json.loads(req.data or b"{}")
    with (root/"events").open("a") as out:out.write(method+"\n")
    if method=="getMe": result={"id":123,"is_bot":True,"username":"qa_bot"}
    elif method=="getWebhookInfo":result={"url":"","pending_update_count":0}
    elif method=="getMyCommands":result=[{"command":"estado","description":"Estado de Luna"},{"command":"ayuda","description":"Ayuda breve"}]
    elif method=="getUpdates":
        polls+=1
        if polls==1:
            assert "offset" not in payload
            result=[{"update_id":100,"message":{"message_id":100,"date":1790000000,"chat":{"id":42,"type":"private"},"text":"/version"}},
                    {"update_id":101,"message":{"message_id":101,"date":1790000001,"chat":{"id":42,"type":"private"},"text":"17+35×2"}}]
        else:
            assert payload["offset"]==102
            raise KeyboardInterrupt
    elif method=="sendMessage":
        assert payload["chat_id"]==42
        send_count+=1
        if send_count==1 and mode=="failure":
            raise TimeoutError("synthetic ambiguous")
        result={"message_id":send_count,"chat":{"id":42}}
        if mode=="failure" and send_count==2:assert "No pude confirmar" in payload["text"]
        if mode=="failure" and send_count==3:assert "87" in payload["text"]
    elif method=="sendChatAction":result=True
    else:raise AssertionError("unexpected Telegram method "+method)
    return io.BytesIO(json.dumps({"ok":True,"result":result}).encode())
tl._abrir_api=fake
try:tl.ejecutar()
except KeyboardInterrupt:pass
'''
class ActualEntry(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"luna";self.root.mkdir()
        for f in SRC.glob("*.py"):shutil.copy2(f,self.root/f.name)
        (self.root/".env").write_text("TELEGRAM_TOKEN=123:synthetic\n")
        (self.root/".telegram_owner").write_text("42")
        (self.root/".telegram_owner").chmod(0o600)
        history=self.root/"memoria_telegram.json";history.write_text('{"42":[]}');history.chmod(0o600)
        RegistroEntrega(self.root,bot_id=123)
        self.env={"HOME":self.temp.name,"TMPDIR":self.temp.name,"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8","PYTHONDONTWRITEBYTECODE":"1"}
    def execute(self,mode):
        return subprocess.run([sys.executable,"-I","-c",HARNESS,str(self.root),mode],env=self.env,cwd=self.root,capture_output=True,text=True,timeout=25)
    def test_actual_entry_error_notice_following_reply_and_restart(self):
        p=self.execute("failure");self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        state=json.loads((self.root/ARCHIVO).read_text())
        self.assertEqual(state["incidencias"],1);self.assertEqual(state["cursor"],102);self.assertIsNone(state["active"]);self.assertTrue(state["ultima"]["aviso_intentado"])
        self.assertEqual((self.root/"events").read_text().splitlines().count("sendMessage"),3)
        p=self.execute("restart");self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual((self.root/"events").read_text().splitlines().count("sendMessage"),3)
    def test_actual_entry_gate_lock_but_no_poll_until_commit(self):
        a=self.root/".luna_transaccion_actualizacion.json";b=self.root/".luna_manual_lifecycle_qa.json"
        a.touch();b.touch()
        p=subprocess.Popen([sys.executable,"-I","-c",HARNESS,str(self.root),"normal"],env=self.env,cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        self.addCleanup(lambda:(p.kill(),p.wait()) if p.poll() is None else None)
        lock=self.root/".luna_telegram.lock"
        until=time.monotonic()+10
        while time.monotonic()<until:
            if lock.exists() and lock.read_text().strip():break
            if p.poll() is not None:self.fail("entry stopped early")
            time.sleep(.05)
        else:self.fail("no consumer lock")
        events=self.root/"events";self.assertEqual(events.read_text().splitlines(),["getMe"])
        a.unlink();time.sleep(1.2)
        self.assertEqual(events.read_text().splitlines(),["getMe"])
        b.unlink();out,err=p.communicate(timeout=10)
        self.assertEqual(p.returncode,0,out+err);self.assertIn("getUpdates",events.read_text())
        self.assertEqual(json.loads((self.root/ARCHIVO).read_text())["incidencias"],0)
if __name__=="__main__":unittest.main(verbosity=2)
