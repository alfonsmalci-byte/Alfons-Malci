#!/usr/bin/env python3
"""Focused native SDK35 x86_64 released-policy worker boundary QA.
Actual verified managed derived cycle with a CLEARLY CONTROLLED native
verifier (exact map + native syntax compile, no repeat broad unit suite).
Original host verifier 1224 run /44 skip separately verified. No actual
owner/root, production service, network, credentials or provider.
"""
from pathlib import Path
import importlib,os,subprocess,sys,re,stat,time,json
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_direct_routes_qa as routes
import adaptive_audit_reporting_hold_qa as reporting
import adaptive_managed_worker_qa as w
import adaptive_managed_workers_qa as workers
import adaptive_cycle_handoff_qa as compose
import adaptive_idle_boundary_qa as q

LAB=Path("/data/data/com.termux/files/home/luna-qa")
class NativeHeld(g.Held):pass

def native_fixture(policy,prefix=None):
    if os.getuid()<10000 or os.uname().machine!="x86_64" or sys.version_info[:3]!=(3,14,11) or not policy.root.is_relative_to(LAB/"fixture-tmp"):raise NativeHeld("native synthetic fixture only")
    for key,value in (("ro.kernel.qemu","1"),("ro.build.version.sdk","35"),("ro.product.cpu.abi","x86_64")):
        r=subprocess.run(["/system/bin/getprop",key],capture_output=True,timeout=5,env={"PATH":"/system/bin"})
        if r.returncode or r.stdout.strip()!=value.encode():raise NativeHeld("native fixture property")
    if prefix is not None and Path(prefix).resolve(strict=True)!=LAB/"usr":raise NativeHeld("native staged prefix")
    w.fixture_guard(policy)
    return True

def run_native_automejora(released,prefix,base):
    native_fixture(released,prefix)
    python=Path(sys.executable).resolve(strict=True);lib=python.parent.parent/"lib";st=lib.stat()
    cfg={"root":str(released.root),"policy":str(released.root/q.TXN/q.POLICY),"pin":released.pin,"package":q.PACKAGE,"base":str(base),"helper":"c4907d9117e0f4864ffa31d816adbbcbde8415964c38a4473fec817dc41fe3cc","python":str(python),"parent":os.getpid(),"uid":os.getuid(),"runtime_lib":{"path":str(lib),"dev":st.st_dev,"ino":st.st_ino,"uid":st.st_uid,"mode":stat.S_IMODE(st.st_mode)}}
    worker=workers.Worker(cfg);policy=worker.policy
    if policy.pin!=released.pin or policy.fingerprint()!=released.fingerprint():raise NativeHeld("released policy mismatch")
    observer=w.ActualCuratedObserver(policy)
    checks=[]
    with worker.p.verified_imports(policy) as finder:
        worker.install()
        auto=importlib.import_module("automejora_luna")
        routes.install_audit_hold(policy);reporting.install_audit_reporting_hold(policy)
        Derived=compose.compose(worker,auto,workers)
        class ControlledFixtureSystem(Derived):
            def verificar_directorio(self,root,con_pruebas=True):
                if Path(root).resolve()!=policy.root or con_pruebas is not True:raise NativeHeld("controlled verifier scope")
                def qualify(cwd,tests):
                    if tests is not True or set(os.listdir(cwd))!=set(policy.managed) or g.top_hashes(cwd)!=policy.managed:raise NativeHeld("controlled map mismatch")
                    # Material Python3.14/Android parser check, no imports,
                    # no unittest or extra code discovery/exec.
                    count=0
                    for n in sorted(policy.managed):
                        raw,mode=policy.read_managed(cwd,n);compile(raw,n,"exec");count+=1
                    checks.append(count)
                    return True,"QA nativa controlada: mapa exacto y sintaxis 204; suite original no repetida"
                return policy.verify(qualify,con_pruebas=True)
        s=ControlledFixtureSystem(policy.root,prefix=prefix,python=sys.executable,ejecutor=observer,notificador=observer)
        if "qa_cache" in s.estado:raise NativeHeld("unexpected fixture cache")
        objmod=importlib.import_module("luna_objetivos");curmod=importlib.import_module("luna_curiosidad");know=importlib.import_module("luna_conocimiento")
        order=[];results={}; originals=[]
        for cls,name,label in ((objmod.Objetivos,"avanzar","objective"),(curmod.Curiosidad,"ciclo_servicio","curiosity"),(know.Conocimiento,"ciclo","knowledge")):
            original=getattr(cls,name);originals.append((cls,name,original))
            def trace(self,*args,_fn=original,_label=label,**kw):
                stream=worker._maintenance.get()
                if stream is None:raise NativeHeld("missing cycle flock")
                workers.verified_lock_fd(g,policy.root,g.LOCKS[1],stream.fileno())
                order.append(_label);r=_fn(self,*args,**kw);results[_label]=r
                workers.verified_lock_fd(g,policy.root,g.LOCKS[1],stream.fileno())
                return r
            setattr(cls,name,trace)
        obj=objmod.Objetivos(policy.root);cur=curmod.Curiosidad(policy.root)
        obj_id=int(re.search(r"Objetivo #(\d+)",obj.crear("QA supervised local | calcular 17+35*2"))[1])
        if "activo" not in obj.control("autorizar",str(obj_id)):raise NativeHeld("fixture objective")
        cur_id=int(re.search(r"Tema público #(\d+)",cur.agregar("QA supervised geometría discreta"))[1])
        try:out=s.ciclo(avisar=False)
        finally:
            for cls,name,original in originals:setattr(cls,name,original)
        with obj._db() as db:objrow=db.execute("SELECT estado,resultado,intentos FROM pasos WHERE objetivo=?",(obj_id,)).fetchone()
        with cur._db() as db:currow=db.execute("SELECT estado,intentos,fallos,evidencia,fecha,proxima FROM temas WHERE id=?",(cur_id,)).fetchone()
        if order!=["objective","curiosity","knowledge"] or objrow!=("completado","Resultado local: 87",1) or currow[:5]!=("sin_fuentes",1,1,None,None) or currow[5]<=time.time() or out.get("curiosidad")!=results.get("curiosity") or "sin_fuentes" not in out["curiosidad"] or json.loads(s.state_file.read_bytes()).get("curiosidad")!=out["curiosidad"]:raise NativeHeld("actual v3 durable cycle")
        if worker._maintenance.get() is not None:raise NativeHeld("scope leaked")
        if checks!=[204] or observer.suites or out.get("modo_verificacion")!="completas":raise NativeHeld("controlled native entry")
        if out.get("evolucion")!="sin cambios gestionados; no se promocionan archivos ajenos" or out.get("agentes",{}).get("actualizacion")!="pausada":raise NativeHeld("unexpected evolution/channel")
        # Never leave a controlled-verifier receipt masquerading as a passed
        # native full QA cache, even inside disposable fixture.
        s.estado.pop("qa_cache",None);auto.guardar_json_atomico(s.state_file,s.estado)
        mejora=importlib.import_module("luna_mejora_continua")
        periodic=mejora.ciclo(policy.root,out)
        if periodic.get("auditoria_retenida") is not True or observer.notifications or any(n in policy.preserved for n in finder.loaded):raise NativeHeld("periodic/preserved boundary")
        native_fixture(policy,prefix)
        return {"actual_v3_order":order,"objective":objrow,"curiosity":currow[:5],"durable":True,"native_controlled_verifier":True,"native_full_suite":False,"native_compiled":204,"cycle_ok":out.get("ok"),"pending":[x.get("codigo") for x in out.get("pendientes",[])],"periodic_held":True,"managed_imports":len(finder.loaded),"notifier_calls":0,"blocked_commands":observer.blocked}

def run_native_telegram(policy):
    native_fixture(policy)
    return w.run_telegram_fixture(policy)

if __name__=="__main__":
    print("HELD_NATIVE_WORKER_QA_ONLY");raise SystemExit(2)
