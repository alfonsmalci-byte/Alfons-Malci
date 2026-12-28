"""HELD QA only: verified exact old .43 local Telegram startup/handler.
The old ejecutar() entry is deliberately not called: it reads credentials,
authenticates providers and starts autonomous Vigilante. No old maintenance
cycle or old tests; the synthetic transport is fixed and network denied.
"""
import os,re,sys,stat
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_idle_boundary_qa as q
import adaptive_old_telegram_boundary_qa as o

TG_SHA="b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808"
AUTO_SHA="8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd"
FIXTURE_ENV=b"# synthetic fixture, no credentials\n"
OWNER=10001
class OldReadPolicy:
    def __init__(self,c,path,pin,who,phase):
        self.c=c;self.path=Path(path);self.pin=pin;self.who=who;self.phase=phase
        self.root=Path(c["root"]);r=o.old_exact(c,path)
        self.managed=r["managed_old"];self.preserved=r["preserved_top"];self.modes={n:x["mode"] for n,x in r["old_top"].items()}
        self.modules={Path(n).stem:n for n in self.managed if n.endswith(".py") and not Path(n).stem.startswith("test_")}
        self.extra_modules={Path(n).stem for n in self.preserved if n.endswith(".py")}|{Path(n).stem for n in self.managed if Path(n).stem.startswith("test_")}
        if self.managed.get("telegram_luna.py")!=TG_SHA or self.managed.get("automejora_luna.py")!=AUTO_SHA:
            raise q.IdleHeld("old source identity")
    def ready(self):
        if self.phase not in ("INITIAL","RESTORED") or q.identity(self.c,self.path,self.pin,self.who["pid"])!=self.who or o.state(self.c,self.path,self.pin,self.who)!=self.phase:
            raise q.IdleHeld("old runtime not steady")
        return True
    def read_managed(self,source,n):
        if Path(source)!=self.root or n not in self.modules.values():raise q.IdleHeld("old nonmanaged/test import")
        with g.directory(source) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
        if g.sha(raw)!=self.managed[n] or mode!=self.modes[n]:raise q.IdleHeld("old source raw pin")
        return raw,mode

class DeniedMotor:
    def __getattr__(self,n):raise AssertionError("old provider/model path must not execute")

class SyntheticTransport:
    TOKEN="1:QA_SYNTHETIC_NO_CREDENTIAL"
    def __init__(self,phase):
        self.calls=[];self.responses=[]
        self.calc="/calcular 17+35*2" if phase=="INITIAL" else "/calcular 10*4/2"
        self.expected="Resultado local: 87" if phase=="INITIAL" else "Resultado local: 20"
        self.updates=[{"update_id":499,"message":{"chat":{"id":10002,"type":"private"},"text":"/version"}},
                      {"update_id":500,"message":{"chat":{"id":OWNER,"type":"private"},"text":"/version"}},
                      {"update_id":501,"message":{"chat":{"id":OWNER,"type":"private"},"text":self.calc}}]
    def __call__(self,url,*,metodo,cuerpo,timeout):
        prefix="https://api.telegram.org/bot"+self.TOKEN+"/"
        if not url.startswith(prefix) or metodo!="POST":raise AssertionError("synthetic transport only")
        op=url[len(prefix):];self.calls.append(op)
        if op=="getMe" and cuerpo=={}:return {"ok":True,"result":{"username":"synthetic_qa"}}
        if op=="deleteWebhook" and cuerpo=={"drop_pending_updates":False}:return {"ok":True}
        if op=="getUpdates" and cuerpo=={"timeout":45,"allowed_updates":["message"],"offset":499}:return {"ok":True,"result":self.updates}
        if op=="sendMessage" and set(cuerpo)=={"chat_id","text"} and cuerpo["chat_id"] in (OWNER,10002):
            self.responses.append((cuerpo["chat_id"],cuerpo["text"]));return {"ok":True}
        raise AssertionError("unapproved synthetic operation")

def safe_dispatch(app,msg,transport):
    chat=msg.get("chat")
    if set(msg)!={"chat","text"} or not isinstance(chat,dict) or set(chat)!={"id","type"} or chat["type"]!="private" or chat["id"] not in (OWNER,10002) or msg["text"] not in ("/version",transport.calc):
        raise q.IdleHeld("old route outside local QA scope")
    # Actual old handler, not a fabricated answer.
    app.manejar(msg)

def start_local(c,path,pin,who,phase):
    p=OldReadPolicy(c,path,pin,who,phase);p.ready();root=p.root
    with g.directory(root) as fd:
        env,mode,_=g.read_at(fd,".env",128)
        owner,omode,_=g.read_at(fd,".telegram_owner",32)
        if env!=FIXTURE_ENV or mode!=0o600 or owner!=b"10001" or omode!=0o600:raise q.IdleHeld("nonfixture data")
        if os.path.lexists(root/".luna_telegram.lock"):
            _,mode,_=g.read_at(fd,".luna_telegram.lock",32)
            if mode!=0o600:raise q.IdleHeld("old consumer lock metadata")
    lock=None
    try:
        # Keep finder only while actually executing approved old managed imports.
        with m.verified_imports(p) as finder:
            import telegram_luna as tg
            if tg.__file__!=str(root/"telegram_luna.py") or tg.NUCLEO_VERSION!="8.0.43":raise q.IdleHeld("old Telegram provenance")
            prev=os.umask(0o077)
            try:lock=tg.adquirir_bloqueo()
            finally:os.umask(prev)
            if not q.strict.consumer_lock(root/".luna_telegram.lock",os.getpid()):raise q.IdleHeld("old real consumer lock")
            transport=SyntheticTransport(phase)
            bot=tg.TelegramBot(transport.TOKEN,solicitante=transport)
            assert bot.get_me()["username"]=="synthetic_qa"
            bot.preparar_long_polling()
            app=tg.Aplicacion(bot,DeniedMotor())
            if app.propietario.chat_id!=OWNER or app.vigilante is not None:raise q.IdleHeld("old fixture owner/vigilante")
            cursor=tg.cargar_offset()
            assert cursor==499
            for update in bot.actualizaciones(cursor):safe_dispatch(app,update["message"],transport)
            # Do not advance real cursor for synthetic ingress.
            for bad in ("/reparar","/automejora","/buscar proveedor","/probar_capacidades"):
                try:safe_dispatch(app,{"chat":{"id":OWNER,"type":"private"},"text":bad},transport)
                except q.IdleHeld:pass
                else:raise AssertionError("old unsafe route dispatched")
            assert transport.responses==[(10002,"Este es un bot privado."),(OWNER,"Soy Luna. Núcleo Sabiduría instalado: 8.0.43. Versión real leída del código; no prueba todas las capacidades."),(OWNER,transport.expected)],transport.responses
            assert transport.calls==["getMe","deleteWebhook","getUpdates","sendMessage","sendMessage","sendMessage"],transport.calls
            assert tg.cargar_offset()==499 and q.strict.consumer_lock(root/".luna_telegram.lock",os.getpid())
            assert set(finder.loaded)<=set(p.modules.values()) and not set(finder.loaded)&set(p.preserved) and not any(n.startswith("test_") for n in finder.loaded)
            # Negative explicit import of one exact public extra is blocked
            # before bytecode; old managed test modules are also inert.
            for n in ("test_comprobar_termux_luna","test_telegram_luna"):
                try:__import__(n)
                except ImportError:pass
                else:raise AssertionError("old extra/test import accepted")
            assert "automejora_luna.py" not in finder.loaded
            p.ready()
            proof={"phase":phase,"identity":who,"receipt_sha":c["receipt_sha"],"version":"8.0.43","calculation":transport.expected,
                "managed_imports":len(finder.loaded),"preserved_imports":0,"consumer_lock":True,"cursor":499,"maintenance":"HELD_NO_OLD_CYCLE","synthetic_transport":True}
        return lock,proof
    except BaseException:
        if lock is not None:lock.close()
        raise
