"""HELD QA only: one actual native no-site managed maintenance cycle."""
import importlib,json,os,re,subprocess,sys,time
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_direct_routes_qa as routes
import adaptive_audit_reporting_hold_qa as reporting
import adaptive_cycle_handoff_no_site_qa as compose

class Held(g.Held):pass
class Observer:
    def __init__(self):self.blocked=[];self.notifications=0
    def enviar(self,_):self.notifications+=1;raise Held("fixture notifier forbidden")
    def __call__(self,args,**kw):
        # No original verifier subprocess, package install, service restart,
        # provider execution or external command in this controlled native QA.
        self.blocked.append(Path(str(args[0])).name)
        raise OSError("external command held in no-site cycle QA")
def run(worker,worker_module,prefix):
    policy=worker.policy;root=policy.root;prefix=Path(prefix)
    lab=Path("/data/data/com.termux/files/home/luna-qa")
    if os.getuid()<10000 or os.uname().machine!="x86_64" or tuple(sys.version_info[:3])!=(3,14,11) or prefix!=lab/"usr" or not root.is_relative_to(lab/"fixture-tmp"):
        raise Held("synthetic signed native fixture only")
    if any(v.strip() for k,v in os.environ.items() if re.search(r"(?:TOKEN|API_KEY|SECRET|PASSWORD|CLOUD_KEY)$",k,re.I)):raise Held("non-synthetic credential environment")
    worker_module.startup_guard(worker.cfg)
    observer=Observer();checks=[];spawned=[];unqualified=[]
    real=subprocess.Popen
    def restricted(*args,**kw):
        # QA execution boundary: every actual subprocess must be the one
        # exact no-site worker bootstrap for the synthetic curiosity action.
        a=args[0] if args else kw.get("args")
        e=kw.get("env") or {};fds=kw.get("pass_fds",())
        expected=[worker.cfg["python"],"-I","-S","-B","-c",worker_module.BOOTSTRAP]
        if not (isinstance(a,list) and len(a)==13 and a[:6]==expected and a[7]==worker.cfg["helper"] and a[8]==str(Path(worker.cfg["base"])/"adaptive_managed_workers_no_site_qa.py") and a[9]=="--child" and a[-2:]==["curiosity",""] and Path(kw.get("cwd","/")).resolve()==root and len(fds)==4 and len(set(fds))==4 and e.get("LD_LIBRARY_PATH")==worker.cfg["runtime_lib"]["path"] and not any(k.startswith("PYTHON") for k in e)):
            unqualified.append("held before Popen")
            raise OSError("unqualified subprocess held in fixture")
        spawned.append("curiosity -I -S -B exact bootstrap")
        return real(*args,**kw)
    subprocess.Popen=restricted
    try:
        with worker.p.verified_imports(policy) as finder:
            worker.install()
            auto=importlib.import_module("automejora_luna")
            routes.install_audit_hold(policy);reporting.install_audit_reporting_hold(policy)
            Derived=compose.compose(worker,auto,worker_module)
            class Controlled(Derived):
                def verificar_directorio(self,r,con_pruebas=True):
                    if Path(r).resolve()!=policy.root or con_pruebas is not True:raise Held("controlled verifier scope")
                    def qualify(stage,tests):
                        if tests is not True or set(os.listdir(stage))!=set(policy.managed) or g.top_hashes(stage)!=policy.managed:raise Held("controlled map mismatch")
                        count=0
                        for n in sorted(policy.managed):
                            raw,mode=policy.read_managed(stage,n);compile(raw,n,"exec");count+=1
                        checks.append(count)
                        return True,"QA nativa controlada sin site: mapa exacto y sintaxis 204; suite original no repetida"
                    return policy.verify(qualify,con_pruebas=True)
            system=Controlled(root,prefix=prefix,python=sys.executable,ejecutor=observer,notificador=observer)
            if "qa_cache" in system.estado:raise Held("fixture cache")
            import luna_objetivos,luna_curiosidad,luna_conocimiento
            order=[];results={};originals=[]
            for cls,name,label in ((luna_objetivos.Objetivos,"avanzar","objective"),(luna_curiosidad.Curiosidad,"ciclo_servicio","curiosity"),(luna_conocimiento.Conocimiento,"ciclo","knowledge")):
                original=getattr(cls,name);originals.append((cls,name,original))
                def trace(self,*args,_fn=original,_label=label,**kw):
                    stream=worker._maintenance.get()
                    if stream is None:raise Held("missing actual maintenance scope")
                    worker_module.verified_lock_fd(g,root,g.LOCKS[1],stream.fileno())
                    order.append(_label);result=_fn(self,*args,**kw);results[_label]=result
                    worker_module.verified_lock_fd(g,root,g.LOCKS[1],stream.fileno())
                    return result
                setattr(cls,name,trace)
            obj=luna_objetivos.Objetivos(root);cur=luna_curiosidad.Curiosidad(root)
            made=obj.crear("QA cálculo local | calcular 17+35*2");oid=int(re.search(r"Objetivo #(\d+)",made)[1])
            if "activo" not in obj.control("autorizar",str(oid)):raise Held("synthetic objective authorization")
            queued=cur.agregar("QA geometría discreta");tid=int(re.search(r"Tema público #(\d+)",queued)[1])
            out=system.ciclo(avisar=False)
            if checks!=[204] or "held" in out or out.get("modo_verificacion")!="completas" or "suite original no repetida" not in out.get("verificacion",""):raise Held("controlled native cycle")
            if order!=["objective","curiosity","knowledge"] or out.get("curiosidad")!=results["curiosity"] or "sin_fuentes" not in out["curiosidad"]:raise Held("actual authorized order/result")
            with obj._db() as db:orow=db.execute("SELECT estado,resultado,intentos FROM pasos WHERE objetivo=?",(oid,)).fetchone()
            with cur._db() as db:crow=db.execute("SELECT estado,intentos,fallos,evidencia,fecha,proxima FROM temas WHERE id=?",(tid,)).fetchone()
            if orow!=("completado","Resultado local: 87",1) or crow[:5]!=("sin_fuentes",1,1,None,None) or crow[5]<=time.time():raise Held("durable synthetic task result")
            persisted=json.loads(system.state_file.read_bytes())
            if persisted["curiosidad"]!=out["curiosidad"]:raise Held("persisted status mismatch")
            # Controlled map/compile must never become reusable native full QA.
            system.estado.pop("qa_cache",None);auto.guardar_json_atomico(system.state_file,system.estado)
            if "qa_cache" in json.loads(system.state_file.read_bytes()):raise Held("controlled cache retained")
            if out.get("evolucion")!="sin cambios gestionados; no se promocionan archivos ajenos" or out.get("agentes",{}).get("actualizacion")!="pausada":raise Held("unexpected channel/evolution")
            if spawned!=["curiosity -I -S -B exact bootstrap"] or unqualified or observer.notifications or any(n in policy.preserved for n in finder.loaded):raise Held("unexpected external action")
            if worker._maintenance.get() is not None:raise Held("maintenance scope leaked")
            policy.ready();worker_module.startup_guard(worker.cfg)
            return {"native_controlled_verifier":True,"native_full_suite":False,"native_compiled":204,"cache_retained":False,
                    "cycle_ok":out.get("ok"),"pending":[x.get("codigo") for x in out.get("pendientes",[])],"verification":out["verificacion"],
                    "order":order,"objective":orow,"curiosity":out["curiosidad"],"curiosity_row":crow[:5],"durable":True,
                    "actual_subprocesses":spawned,"unqualified_subprocesses":unqualified,"blocked_commands":observer.blocked,
                    "notifier_calls":observer.notifications,"managed_imports":len(finder.loaded)}
    finally:subprocess.Popen=real
