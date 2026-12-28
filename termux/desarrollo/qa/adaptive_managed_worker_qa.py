#!/usr/bin/env python3
"""HELD QA only: actual verified managed worker entry boundaries.
No real Telegram/network/provider/health or income workers, no production
launcher. Host synthetic fixture marker and kernel socket denial mandatory.
Automejora runs actual derived cycle with own maintenance lock; Telegram
runs actual consumer lock + durable receipt + original handler on in-memory
transport only. No user data, no actual service release.
"""
from __future__ import annotations
import importlib,json,os,re,socket,stat,subprocess,sys,time,errno
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_idle_boundary_qa as idle
import adaptive_direct_routes_qa as routes
import adaptive_audit_reporting_hold_qa as reporting
import adaptive_code_transaction_qa as tx

FIXTURE_ENV=b"# synthetic fixture, no credentials\n"
OWNER=10001
BOT=900001
TOKEN="123456:QA_SYNTHETIC_NOT_REAL"
class WorkerHeld(g.Held):pass

def socket_denial():
    for domain in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
        try:s=socket.socket(domain)
        except OSError as e:
            if e.errno not in (errno.EPERM,errno.EACCES):raise WorkerHeld("socket denial unproved")
        else:s.close();raise WorkerHeld("socket allowed")

def fixture_guard(policy):
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise WorkerHeld("isolated interpreter required")
    root=policy.root
    if root.is_relative_to(Path("/data/data/com.termux/files/home")) and "/luna-qa/" not in str(root):
        raise WorkerHeld("explicit synthetic fixture only")
    socket_denial()
    # Local synthetic keys are not real credentials, require exact neutral
    # fixture env and owner marker. Never inspect a real owner or env.
    with g.directory(root) as fd:
        b,mode,_=g.read_at(fd,tx.LAB_MARK,64)
        if b!=tx.LAB_MARK_RAW or mode!=0o600:raise WorkerHeld("synthetic marker")
        env,mode,_=g.read_at(fd,".env",128)
        if env!=FIXTURE_ENV or mode!=0o600:raise WorkerHeld("synthetic env")
        owner,mode,_=g.read_at(fd,".telegram_owner",32)
        if owner!=str(OWNER).encode() or mode!=0o600:raise WorkerHeld("synthetic owner")
        # Existing pause remains held; never re-enable channel.
        if not os.path.lexists(root/".luna_pausar_actualizaciones"):raise WorkerHeld("channel must stay paused")
    if any(v.strip() for k,v in os.environ.items() if re.search(r"(?:TOKEN|API_KEY|SECRET|PASSWORD|CLOUD_KEY)$",k,re.I)):
        raise WorkerHeld("non-synthetic credential environment")
    policy.ready();idle.reject_package_shadows(root)
    return True

def verified_released_policy(config_path,config_pin):
    """For a future trusted exact idle launcher, not a bypass for QA.
    Recheck actual launcher identity/intent/phase under both existing flocks;
    release locks BEFORE returning steady policy to worker's own lock path.
    """
    c=idle.load_config(config_path,config_pin)
    who=idle.identity(c,config_path,config_pin,os.getpid())
    root=Path(c["root"])
    with g.fixture_locks(root):
        if idle.identity(c,config_path,config_pin,os.getpid())!=who:raise WorkerHeld("launcher identity changed")
        phase,policy=idle.state(c,config_path,config_pin)
        if phase!="RELEASED":raise WorkerHeld("pending transition")
        fixture_guard(policy)
    if idle.identity(c,config_path,config_pin,os.getpid())!=who:raise WorkerHeld("launcher identity changed")
    phase,again=idle.state(c,config_path,config_pin)
    if phase!="RELEASED" or again.pin!=policy.pin:raise WorkerHeld("release changed")
    fixture_guard(again)
    return again

class ActualCuratedObserver:
    def __init__(self,policy):
        self.policy=policy;self.suites=[];self.notifications=0;self.blocked=[]
    def enviar(self,_):
        self.notifications+=1
        raise WorkerHeld("notification forbidden in fixture")
    def __call__(self,args,**kw):
        # Original full managed verifier is allowed from its exact temporary
        # curated tree only. Other service/package/network commands are held.
        is_suite=(isinstance(args,(list,tuple)) and "-c" in args and any(isinstance(t,str) and "unittest.defaultTestLoader.discover" in t for t in args))
        if not is_suite:
            self.blocked.append(Path(str(args[0])).name)
            raise OSError("external command held in worker QA")
        if Path(args[0]).resolve(strict=True)!=Path(sys.executable).resolve(strict=True):raise WorkerHeld("unexpected verifier Python")
        cwd=Path(kw["cwd"]).resolve(strict=True)
        if cwd==self.policy.root or self.policy.root in cwd.parents or set(os.listdir(cwd))!=set(self.policy.managed) or g.top_hashes(cwd)!=self.policy.managed:
            raise WorkerHeld("uncurated verifier stage")
        result=subprocess.run(args,**kw)
        out=(result.stdout or "")+"\n"+(result.stderr or "")
        match=re.search(r"Ran (\d+) tests? in ([\d.]+)s",out)
        if match is None:raise WorkerHeld("actual managed verifier result missing")
        rec={"rc":result.returncode,"ran":int(match[1]),"seconds":match[2],"status":next((x for x in out.splitlines() if x.startswith(("OK","FAILED"))),"unknown")}
        self.suites.append(rec)
        return result

def run_automejora_fixture(policy,prefix):
    """Actual derived cycle; no fixture lock nesting, no manual launcher
    action sentinel. Scope remains local synthetic, one bounded cycle.
    """
    fixture_guard(policy)
    prefix=Path(prefix).resolve(strict=True)
    if prefix==policy.root or policy.root in prefix.parents or prefix.parent!=policy.root.parent or not prefix.is_dir():raise WorkerHeld("fixture prefix")
    observer=ActualCuratedObserver(policy)
    with m.verified_imports(policy) as finder:
        auto=importlib.import_module("automejora_luna")
        routes.install_audit_hold(policy)
        reporting.install_audit_reporting_hold(policy)
        Derived=m.adapted_system(auto,policy)
        system=Derived(policy.root,prefix=prefix,python=sys.executable,ejecutor=observer,notificador=observer)
        fixture_guard(policy)
        # Fresh fixture policy fingerprint: never fabricate or seed QA cache.
        if "qa_cache" in system.estado:raise WorkerHeld("unexpected fixture cache")
        out=system.ciclo(avisar=False)
        if out.get("modo_verificacion")!="completas" or len(observer.suites)!=1 or observer.suites[0]["rc"]!=0 or observer.suites[0]["ran"]<506:
            raise WorkerHeld("actual managed verifier failed")
        if out.get("evolucion")!="sin cambios gestionados; no se promocionan archivos ajenos" or out.get("agentes",{}).get("actualizacion")!="pausada":raise WorkerHeld("unexpected cycle evolution/channel")
        mejora=importlib.import_module("luna_mejora_continua")
        periodic=mejora.ciclo(policy.root,out)
        if periodic.get("auditoria_retenida") is not True:raise WorkerHeld("periodic audit not held")
        if observer.notifications or any(n in policy.preserved for n in finder.loaded):raise WorkerHeld("unexpected notification/preserved import")
        fixture_guard(policy)
        # Preserve honest result: optional dependency/service pending may
        # mean cycle ok=false even with actual managed verifier pass.
        return {"actual_suite":observer.suites[0],"cycle_ok":out.get("ok"),"pending":tuple(x.get("codigo") for x in out.get("pendientes",[])),"periodic_held":True,
                "managed_imports":len(finder.loaded),"notifier_calls":observer.notifications,"blocked_commands":tuple(observer.blocked)}

def forbidden_provider(*args,**kwargs):
    raise WorkerHeld("provider generation forbidden in fixture")

class SyntheticTransport:
    """Actual TelegramBot methods call this deterministic local sink only.
    No token from file/env, no HTTP client, no server or socket."""
    def __init__(self,policy):
        self.policy=policy;self.methods=[];self.sent=[];self.counter=0;self.polled=0
        now=int(time.time())
        self.batch=[{"update_id":499+i,"message":{"message_id":700+i,"date":now+i,"chat":{"id":OWNER,"type":"private"},"from":{"id":OWNER,"is_bot":False},"text":text}} for i,text in enumerate(("17+35×2","/lenguajes"))]
    def __call__(self,url,*,metodo,cuerpo,timeout):
        fixture_guard(self.policy)
        prefix="https://api.telegram.org/bot"+TOKEN+"/"
        if metodo!="POST" or not url.startswith(prefix) or type(cuerpo) is not dict:raise WorkerHeld("unexpected synthetic transport")
        method=url[len(prefix):];self.methods.append(method)
        if method=="getMe" and not cuerpo:return {"ok":True,"result":{"id":BOT,"is_bot":True,"username":"luna_qa_bot"}}
        if method=="deleteWebhook" and cuerpo=={"drop_pending_updates":False}:return {"ok":True,"result":True}
        if method=="getMyCommands" and cuerpo=={"scope":{"type":"default"}}:return {"ok":True,"result":[{"command":"estado","description":"Estado de Luna"},{"command":"ayuda","description":"Ayuda breve"}]}
        if method=="getUpdates":
            if self.polled==0:
                if "offset" in cuerpo:raise WorkerHeld("first poll must not acknowledge")
                self.polled+=1;return {"ok":True,"result":self.batch}
            if self.polled==1:
                if cuerpo.get("offset")!=501:raise WorkerHeld("wrong acknowledged synthetic cursor")
                self.polled+=1;return {"ok":True,"result":[]}
            raise WorkerHeld("no uncontrolled polling loop")
        if method=="sendChatAction" and cuerpo=={"chat_id":OWNER,"action":"typing"}:return {"ok":True,"result":True}
        if method=="sendMessage" and cuerpo.get("chat_id")==OWNER and isinstance(cuerpo.get("text"),str):
            self.counter+=1;self.sent.append(cuerpo["text"])
            return {"ok":True,"result":{"message_id":800+self.counter,"chat":{"id":OWNER}}}
        raise WorkerHeld("unexpected synthetic method")

def run_telegram_fixture(policy):
    fixture_guard(policy)
    with m.verified_imports(policy) as finder:
        t=importlib.import_module("telegram_luna")
        routes.install_telegram_routes(policy,t)
        reporting.install_audit_reporting_hold(policy)
        # Real consumer lock before first transport call. Unlike old entry,
        # no getMe or other call before verified adaptive journal absence.
        fixture_guard(policy);lock=t.adquirir_bloqueo()
        try:
            fixture_guard(policy)
            sink=SyntheticTransport(policy);telegram=t.TelegramBot(TOKEN,solicitante=sink)
            info=telegram.get_me()
            if info.get("id")!=BOT:raise WorkerHeld("synthetic bot identity")
            motor=t.MotorIA({},solicitante=forbidden_provider,solicitante_multipart=forbidden_provider)
            if motor.configurados:raise WorkerHeld("unexpected configured provider")
            registro=t.RegistroEntrega(policy.root,t.OFFSET_FILE.name,bot_id=BOT)
            fixture_guard(policy);telegram.preparar_long_polling()
            app=t.Aplicacion(telegram,motor);app.registro_entrega=registro
            if app.propietario.chat_id!=OWNER or app.vigilante is not None or hasattr(app,"income_worker"):raise WorkerHeld("unexpected service worker")
            t.avisar_entrega(registro,telegram,app.propietario)
            cycle=t.CicloSondeo()
            for _ in range(2):
                fixture_guard(policy);offset=cycle.tomar()
                batch=telegram.actualizaciones(offset);cycle.observar(batch)
                registro.confirmar_sondeo(offset,batch)
                fixture_guard(policy);t.procesar_lote(registro,app,telegram,batch)
            fixture_guard(policy)
            if registro.offset!=501 or t.RegistroEntrega(policy.root,t.OFFSET_FILE.name,bot_id=BOT).offset!=501:raise WorkerHeld("durable cursor")
            if not any("87" in x for x in sink.sent) or not any("204 archivos gestionados solamente" in x and "extras excluidos" in x for x in sink.sent):raise WorkerHeld("unexpected local handler response")
            if sink.polled!=2 or sink.methods.count("getMe")!=1 or any(n in policy.preserved for n in finder.loaded):raise WorkerHeld("unexpected polling/import")
            if not all(name in {"getMe","deleteWebhook","getMyCommands","getUpdates","sendChatAction","sendMessage"} for name in sink.methods):raise WorkerHeld("unexpected service method")
            return {"transport":"synthetic local sink, no Telegram network","actual_consumer_lock":True,"actual_handler":True,"durable_cursor":501,"polls":sink.polled,"local_math":87,"curated_files":204,"send_count":len(sink.sent),"provider":False,"health_income_workers":False,"managed_imports":len(finder.loaded)}
        finally:lock.close()

if __name__=="__main__":
    print("HELD_QA_WORKER_ONLY_NO_REAL_SERVICE");raise SystemExit(2)
