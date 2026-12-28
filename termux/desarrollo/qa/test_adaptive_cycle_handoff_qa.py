"""Synthetic exact strict10 actual maintenance cycle + worker handoff gate."""
import ast,ctypes,fcntl,hashlib,importlib,json,os,re,shutil,stat,subprocess,sys,tempfile,time,types,contextlib
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv)==5
base=Path(__file__).resolve().parent
seed,target,descriptor=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:4])
native=sys.argv[4]=="native"
assert sys.argv[4] in ("host","native")
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(name,pin):
    p=base/(name+".py");st=p.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:raw=f.read(524289)
    assert len(raw)==st.st_size<=524288 and sha(raw)==pin
    m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(raw,str(p),"exec"),m.__dict__)
    return m
# Kernel inherited denial, not a monkeypatched socket or fabricated data.
filter=load("adaptive_worker_socket_filter_qa","ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c")
assert filter.install()
print("ACTUAL_CYCLE_SOCKET_FILTER_PASS",flush=True)
worker_sha="c4907d9117e0f4864ffa31d816adbbcbde8415964c38a4473fec817dc41fe3cc"
workers=load("adaptive_managed_workers_qa",worker_sha)
g,p=workers.load_helpers(base)
routes=load("adaptive_direct_routes_qa","a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037")
reporting=load("adaptive_audit_reporting_hold_qa","7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec")
compose=load("adaptive_cycle_handoff_qa", "32b8cc40e30fb95bffcac83fa7e74dd14a6cb2ed9238b05127edae6464911d9f")
raw=descriptor.read_bytes();assert sha(raw)=="cd20eef40759d90b9b786c0b8808e76ff7d3e321835f97f4401cff0a4906bde7"
D=json.loads(raw);assert D["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
managed,extras=D["fixture"]["managed_new"],D["fixture"]["preserved_top"]
assert len(managed)==204 and len(extras)==10 and g.top_hashes(target)==managed
PACKAGE="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
def put(path,data,mode=0o600):path.write_bytes(data);path.chmod(mode)
def fixture(work):
    root=work/"luna";root.mkdir(mode=0o700)
    for group,source in ((managed,target),(extras,seed)):
        with g.directory(source) as fd:
            for n,pin in group.items():
                b,mode,_=g.read_at(fd,n,g.MAX_FILE);assert sha(b)==pin;put(root/n,b,mode)
    for n in g.LOCKS:put(root/n,b"")
    private={".env":b"# synthetic fixture, no credentials\n",".telegram_owner":b"10001",".luna_pausar_actualizaciones":b"QA existing pause","memoria_privada.json":b'{"qa":"keep-exact"}\n',"model.gguf":b"GGUF_SYNTHETIC_PROTECTED","memoria_telegram_offset.json":b"499"}
    for n,b in private.items():put(root/n,b)
    active=root/g.SEALS[0];active.mkdir(mode=0o700)
    for n in managed:put(active/n,(root/n).read_bytes(),stat.S_IMODE((root/n).stat().st_mode))
    put(active/"manifest.json",g.json_bytes({"version":"8.0.44","creado":"QA_PUBLIC_CYCLE_FIXTURE","files":managed}))
    previous=g.tree_snapshot(seed/g.SEALS[1],want_version="8.0.42")
    assert len(previous["files"])==110 and g.sha(g.json_bytes(previous))=="5fc6260aeaa58eb32de9620681e888fdd2256c2cb77752010336e122322f5f0a"
    shutil.copytree(seed/g.SEALS[1],root/g.SEALS[1]);g.same_tree(root/g.SEALS[1],previous)
    modes={n:x["mode"] for n,x in g.top_snapshot(root).items()}
    file=work/"policy.json";pin=p.save_policy(file,p.make_policy(managed,extras,PACKAGE,previous,modes))
    prefix=work/"prefix";prefix.mkdir(mode=0o700)
    return root,prefix,file,pin,previous,private
class Observer:
    def __init__(self,policy):self.policy=policy;self.suites=[];self.notifications=0;self.blocked=[]
    def enviar(self,_):self.notifications+=1;raise AssertionError("no external notification")
    def __call__(self,args,**kw):
        is_suite=isinstance(args,(list,tuple)) and "-c" in args and any(isinstance(t,str) and "unittest.defaultTestLoader.discover" in t for t in args)
        if not is_suite:self.blocked.append(Path(str(args[0])).name);raise OSError("external command held in cycle QA")
        assert not native and Path(args[0]).resolve(strict=True)==Path(sys.executable).resolve(strict=True)
        cwd=Path(kw["cwd"]).resolve(strict=True)
        assert cwd!=self.policy.root and self.policy.root not in cwd.parents and set(os.listdir(cwd))==set(managed) and g.top_hashes(cwd)==managed
        r=subprocess.run(args,**kw)
        out=(r.stdout or "")+"\n"+(r.stderr or "")
        m=re.search(r"Ran (\d+) tests? in ([\d.]+)s",out)
        if not m or r.returncode:print("VERIFIER_FAILURE_TAIL",out[-3000:],flush=True)
        assert m is not None
        self.suites.append({"rc":r.returncode,"ran":int(m[1]),"seconds":m[2],"status":next((x for x in out.splitlines() if x.startswith(("OK","FAILED"))),"unknown")})
        return r
with tempfile.TemporaryDirectory(prefix="luna-qa-cycle-handoff-") as directory:
    work=Path(directory).resolve();root,prefix,policyfile,pin,previous,private=fixture(work)
    os.environ["HOME"]=str(work)
    cfg={"root":str(root),"policy":str(policyfile),"pin":pin,"package":PACKAGE,"base":str(base),"helper":worker_sha,"python":str(Path(sys.executable).resolve()),"parent":os.getpid(),"uid":os.getuid()}
    if native:
        assert Path("/system/bin/getprop").is_file() and os.getuid()>=10000
        lib=Path(cfg["python"]).parent.parent/"lib";st=lib.stat()
        cfg["runtime_lib"]={"path":str(lib),"dev":st.st_dev,"ino":st.st_ino,"uid":st.st_uid,"mode":stat.S_IMODE(st.st_mode)}
    worker=workers.Worker(cfg);policy=worker.policy;observer=Observer(policy);original_top=g.top_snapshot(root)
    with p.verified_imports(policy) as finder:
        worker.install()
        auto=importlib.import_module("automejora_luna")
        routes.install_audit_hold(policy);reporting.install_audit_reporting_hold(policy)
        Derived=compose.compose(worker,auto,workers)
        if native:
            # Explicit route-only test: exact map+real compilation, NOT suite.
            # Do not let any synthetic cache survive or be treated as full QA.
            class System(Derived):
                def verificar_directorio(self,r,con_pruebas=True):
                    assert Path(r).resolve()==policy.root
                    def verify(stage,tests):
                        assert tests and g.top_hashes(stage)==managed and set(os.listdir(stage))==set(managed)
                        for n in managed:
                            if n.endswith(".py"):compile((stage/n).read_bytes(),str(stage/n),"exec")
                        return True,"QA CONTROLADO: mapa exacto + compilación nativa, sin suite completa"
                    return policy.verify(verify,con_pruebas=con_pruebas)
        else:System=Derived
        system=System(root,prefix=prefix,python=sys.executable,ejecutor=observer,notificador=observer)
        assert "qa_cache" not in system.estado
        import luna_objetivos,luna_curiosidad,luna_conocimiento,luna_integracion
        order=[];results={};originals=[]
        for cls,name,label in ((luna_objetivos.Objetivos,"avanzar","objective"),(luna_curiosidad.Curiosidad,"ciclo_servicio","curiosity"),(luna_conocimiento.Conocimiento,"ciclo","knowledge")):
            original=getattr(cls,name);originals.append((cls,name,original))
            def trace(self,*args,_fn=original,_label=label,**kw):
                stream=worker._maintenance.get();assert stream is not None
                workers.verified_lock_fd(g,root,g.LOCKS[1],stream.fileno())
                order.append(_label);r=_fn(self,*args,**kw);results[_label]=r
                workers.verified_lock_fd(g,root,g.LOCKS[1],stream.fileno())
                return r
            setattr(cls,name,trace)
        obj=luna_objetivos.Objetivos(root);cur=luna_curiosidad.Curiosidad(root)
        def new_task(title,tema):
            text=obj.crear(title+" | calcular 17+35*2");id_=re.search(r"Objetivo #(\d+)",text)[1]
            assert "activo" in obj.control("autorizar",id_)
            c=cur.agregar(tema);tid=re.search(r"Tema público #(\d+)",c)[1]
            return int(id_),int(tid)
        def row_obj(id_):
            with obj._db() as db:return db.execute("SELECT estado,resultado,intentos FROM pasos WHERE objetivo=?",(id_,)).fetchone()
        def row_cur(id_):
            with cur._db() as db:return db.execute("SELECT estado,intentos,fallos,evidencia,fecha,proxima FROM temas WHERE id=?",(id_,)).fetchone()
        def clear_native_cache():
            if native:
                system.estado.pop("qa_cache",None);auto.guardar_json_atomico(system.state_file,system.estado)
        id1,tid1=new_task("QA calculo local","QA geometría discreta")
        first=system.ciclo(avisar=False)
        assert "held" not in first,first
        assert first.get("modo_verificacion")=="completas",first
        assert order==["objective","curiosity","knowledge"],(order,results)
        assert first.get("curiosidad")==results["curiosity"] and "sin_fuentes" in first["curiosidad"],first
        assert row_obj(id1)==("completado","Resultado local: 87",1),row_obj(id1)
        rr=row_cur(tid1);assert rr[:5]==("sin_fuentes",1,1,None,None) and rr[5]>time.time(),rr
        persisted=json.loads(system.state_file.read_bytes());assert persisted["curiosidad"]==first["curiosidad"]
        assert persisted["qa_cache"]["huella"]==policy.fingerprint()
        if native:
            assert not observer.suites and "sin suite completa" in first["verificacion"]
        else:
            assert len(observer.suites)==1 and observer.suites[0]["rc"]==0 and observer.suites[0]["ran"]>=506,observer.suites
        print("ACTUAL_COMBINED_CYCLE_FIRST",json.dumps({"order":order,"curiosity":first["curiosidad"],"objective":row_obj(id1),"curiosity_row":rr[:5],"durable":True,"mode":first["modo_verificacion"],"suite":observer.suites,"native_full_suite":not native},ensure_ascii=False),flush=True)
        clear_native_cache()
        # Real next local task; clear only synthetic daily clock to permit
        # next test opportunity, then competing channel lock must defer worker.
        id2,tid2=new_task("QA segundo cálculo","QA teoría de conjuntos")
        with cur._db() as db:db.execute("DELETE FROM reloj")
        order.clear();results.clear()
        channel=os.open(root/g.LOCKS[0],os.O_RDONLY|os.O_NOFOLLOW)
        try:
            fcntl.flock(channel,fcntl.LOCK_EX|fcntl.LOCK_NB)
            second=system.ciclo(avisar=False)
        finally:os.close(channel)
        assert "held" not in second and order==["objective","curiosity","knowledge"],(second,order)
        assert "retenida" in second["curiosidad"] and second["curiosidad"]==results["curiosity"]
        assert row_obj(id2)==("completado","Resultado local: 87",1)
        assert row_cur(tid2)[:5]==("pendiente",0,0,None,None)
        assert json.loads(system.state_file.read_bytes())["curiosidad"]==second["curiosidad"]
        assert second["modo_verificacion"]==("completas" if native else "reutilizadas")
        assert len(observer.suites)==(0 if native else 1)
        print("ACTUAL_COMBINED_CYCLE_CHANNEL_HELD",json.dumps({"order":order,"curiosity":second["curiosidad"],"queue_unchanged":True,"durable":True,"mode":second["modo_verificacion"]},ensure_ascii=False),flush=True)
        clear_native_cache()
        id3,tid3=new_task("QA negativo","QA geometría analítica")
        before=(row_obj(id3),row_cur(tid3),system.state_file.read_bytes());order.clear();results.clear()
        journal=root/next(iter(p.JOURNALS));put(journal,b"synthetic pending")
        try:held=system.ciclo(avisar=False);assert held.get("ok") is False and "held" in held
        finally:journal.unlink()
        assert not order and before==(row_obj(id3),row_cur(tid3),system.state_file.read_bytes())
        foreign=work/"foreign.lock";put(foreign,b"")
        class Wrong(System):
            def _managed_open_lock(self):return foreign.open("r+")
        wrong=Wrong(root,prefix=prefix,python=sys.executable,ejecutor=observer,notificador=observer)
        rejected=wrong.ciclo(avisar=False)
        assert rejected.get("ok") is False and "held" in rejected
        assert not order and before==(row_obj(id3),row_cur(tid3),system.state_file.read_bytes())
        try:importlib.import_module("puente_luna")
        except ImportError:pass
        else:raise AssertionError("preserved module executed")
        assert all(n not in extras for n in finder.loaded)
        assert g.top_snapshot(root)==original_top and all((root/n).read_bytes()==b for n,b in private.items())
        g.same_tree(root/g.SEALS[1],previous);assert observer.notifications==0 and worker._maintenance.get() is None
        if native:assert "qa_cache" not in json.loads(system.state_file.read_bytes())
        print("ACTUAL_COMBINED_CYCLE_PENDING_WRONG_LOCK_HELD_NO_ACTION",len(finder.loaded),"managed imports; extras unchanged",flush=True)
        print("ACTUAL_COMBINED_CYCLE_HANDOFF_QA_PASS",flush=True)
