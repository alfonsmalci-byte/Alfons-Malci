"""HELD QA only. Parent supplies verified config, not chat-controlled paths."""
import ast, hashlib, importlib, json, os, stat, subprocess, sys, tempfile, textwrap, types
from pathlib import Path
from contextlib import contextmanager
import resource

PINS={
"adaptive_lifecycle_seal_qa":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
"adaptive_managed_maintenance_qa":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129"}
ROUTES={
"batch":("luna_web_real","1628003861daeca5923797d248f0f1460541fc30fd30288481467f86326e1b21",25),
"research":("luna_web_avanzada","a38732d0de038243c4cbb799750858381b0cb3939591e5e004ca701408db2ef7",50),
"curiosity":("luna_curiosidad","f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9",60)}
HELD=72
def sha(data):return hashlib.sha256(data).hexdigest()
class Held(ValueError):pass
def require(condition):
    if not condition:raise Held("Ruta gestionada HELD")
def read_pinned(path,pin):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and s.st_size<=524288)
        data=os.read(fd,524289)
        require(len(data)==s.st_size and sha(data)==pin)
        return data
    finally:os.close(fd)
def load_helpers(base):
    for name,pin in PINS.items():
        path=base/(name+".py");raw=read_pinned(path,pin)
        if name in sys.modules:
            require(sys.modules[name].__file__==str(path))
            continue
        mod=types.ModuleType(name);mod.__file__=str(path);sys.modules[name]=mod
        exec(compile(raw,str(path),"exec"),mod.__dict__)
    return tuple(sys.modules[n] for n in PINS)
def reject_packages(root):
    # No content read. Reject direct package markers independently of known names.
    with os.scandir(root) as items:
        for i,item in enumerate(items):
            require(i<2048)
            if item.is_dir(follow_symlinks=False):
                require(not os.path.lexists(Path(item.path)/"__init__.py"))
def config(cfg):
    require(set(cfg)=={"root","policy","pin","package","base","helper","python","parent","uid"})
    require(cfg["uid"]==os.getuid() and isinstance(cfg["parent"],int))
    root,policy,base,python=map(Path,[cfg["root"],cfg["policy"],cfg["base"],cfg["python"]])
    for path in (root,policy,base,python):require(path.is_absolute() and path.resolve(strict=True)==path)
    require(base!=root and root not in base.parents and python==Path(sys.executable).resolve())
    require(base.stat().st_uid==os.getuid() and not base.stat().st_mode&0o022)
    read_pinned(base/"adaptive_managed_workers_qa.py",cfg["helper"])
    g,p=load_helpers(base)
    pol=p.ManagedPolicy.load(root,policy,cfg["pin"],cfg["package"])
    return g,p,pol
def validate(route,mode,data):
    require(route in ROUTES and isinstance(data,str) and len(data.encode("utf-8"))<=10000)
    if route=="batch":
        require(mode=="")
        def pairs(xs):
            d=dict(xs);require(len(d)==len(xs));return d
        d=json.loads(data,object_pairs_hook=pairs)
        require(type(d)==dict and set(d)=={"urls","tema"} and type(d["urls"])==list and len(d["urls"])<=2 and all(type(u)==str and len(u)<=4096 for u in d["urls"]) and type(d["tema"])==str and len(d["tema"])<=500)
    elif route=="research":require(mode in ("navegar","contrastar"))
    else:require(mode=="" and data=="")
def child(fd,route,mode):
    require(sys.flags.isolated and sys.dont_write_bytecode)
    with os.fdopen(fd,"rb") as f:
        require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode))
        raw=f.read(8193)
    require(len(raw)<=8192)
    cfg=json.loads(raw)
    require(os.getppid()==cfg["parent"])
    data=sys.stdin.read(10001);validate(route,mode,data)
    g,p,pol=config(cfg)
    # Native parent may already hold a lock; no nested bypass or wait.
    with g.fixture_locks(pol.root):
        reject_packages(pol.root)
        with p.verified_imports(pol):
            name,pin,_=ROUTES[route]
            raw,_=pol.read_managed(pol.root,name+".py");require(sha(raw)==pin)
            m=importlib.import_module(name)
            import io
            sys.stdin=io.StringIO(data)
            if route=="batch":m._leer_lote()
            elif route=="research":
                try:print(json.dumps(m.explorar(mode,data),ensure_ascii=False))
                except (ValueError,OSError,RecursionError) as exc:print(json.dumps({"error":m.proteger_secretos(str(exc))[:180]}))
            else:print(m.Curiosidad(str(pol.root)).ejecutar())
class Worker:
    def __init__(self,cfg):
        self.cfg=dict(cfg);require(cfg["parent"]==os.getpid())
        self.g,self.p,self.policy=config(cfg)
    def run(self,route,mode,data):
        validate(route,mode,data)
        self.policy.ready();reject_packages(self.policy.root)
        r,w=os.pipe()
        try:
            raw=json.dumps(self.cfg,separators=(",",":")).encode()
            require(len(raw)<=4096);require(os.write(w,raw)==len(raw));os.close(w);w=-1
            env={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR") if k in os.environ}
            # No credentials/data passed; actual worker cwd is original, sys.path -I.
            cmd=[self.cfg["python"],"-I","-B",str(Path(self.cfg["base"])/"adaptive_managed_workers_qa.py"),"--child",str(r),route,mode]
            with tempfile.TemporaryFile(dir=self.cfg["base"]) as out,tempfile.TemporaryFile(dir=self.cfg["base"]) as err:
                proc=subprocess.run(cmd,input=data.encode(),stdout=out,stderr=err,pass_fds=(r,),cwd=self.policy.root,env=env,timeout=ROUTES[route][2])
                out.seek(0);answer=out.read(50001)
                if len(answer)>50000:return subprocess.CompletedProcess(cmd,HELD,"","HELD")
                return subprocess.CompletedProcess(cmd,proc.returncode,answer.decode("utf-8"),"HELD" if proc.returncode else "")
        finally:
            os.close(r)
            if w!=-1:os.close(w)
    def adapter(self,route):
        name,pin,timeout=ROUTES[route]
        def run(argv,**kw):
            require(kw.get("timeout")==timeout and kw.get("text") is True and kw.get("capture_output") is True)
            expected=[sys.executable,str(self.policy.root/(name+".py"))]
            require(argv[:2]==expected)
            if route=="batch":require(argv==expected+["--leer-lote"]);mode=""
            elif route=="research":require(len(argv)==4 and argv[2]=="--worker");mode=argv[3]
            else:require(argv==expected+["--worker",str(self.policy.root)]);mode=""
            try:return self.run(route,mode,kw.get("input",""))
            except (Held,self.g.Held,OSError,ValueError) as exc:return subprocess.CompletedProcess([],HELD,"","HELD")
        return run
    def install(self):
        # Must run inside verified_imports prior to service imports or aliases.
        require(any(isinstance(f,self.p.VerifiedFinder) and f.policy is self.policy for f in sys.meta_path))
        for route,(module,pin,_) in ROUTES.items():
            raw,_=self.policy.read_managed(self.policy.root,module+".py");require(sha(raw)==pin)
            m=importlib.import_module(module);tree=ast.parse(raw)
            cls,method={"batch":(None,"lectura_acotada"),"research":("InvestigacionWeb","ejecutar"),"curiosity":("Curiosidad","ciclo_servicio")}[route]
            nodes=tree.body if cls is None else next(n.body for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls)
            node=next(n for n in nodes if isinstance(n,ast.FunctionDef) and n.name==method)
            source=textwrap.dedent("".join(raw.decode().splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
            require(source.count("subprocess.run(")==1)
            source=source.replace("subprocess.run(","_verified_run(")
            if route=="research":source=source.replace("No se completó la investigación dentro del proceso aislado.","Investigación no completada: proceso gestionado retenido o interrumpido.")
            if route=="curiosity":source=source.replace("Investigación interrumpida; se conserva la cola.","Investigación retenida o interrumpida; se conserva la cola.")
            if route=="batch":source=source.replace("Lectura no completada dentro del margen de RAM o tiempo.","Lectura no completada: proceso gestionado retenido o margen de RAM/tiempo.")
            ns=dict(m.__dict__);ns["_verified_run"]=self.adapter(route)
            exec(compile(source,"<verified-worker-adapter-QA>","exec"),ns)
            setattr(m if cls is None else getattr(m,cls),method,ns[method])
        # These exact unmanaged-launch boundaries are deliberately unavailable
        # in this QA adaptive service. Product/native capabilities not modified.
        for module,pin,attrs,error in (
            ("luna_cerebro_local","9de5018000f7cc18cc04cda2b5d01d65a47020ac76daf706f3d0e095d3774ec0",("responder_protegido",),"CerebroError"),
            ("luna_navigator_js","6990341af28196e40cc1072c44701413d5d7dcc9ba7092825c8650a9f49f5bdd",("_preflight","renderizar_documento"),"NavigatorJSError")):
            raw,_=self.policy.read_managed(self.policy.root,module+".py");require(sha(raw)==pin)
            m=importlib.import_module(module)
            def held(*args,_error=getattr(m,error),**kwargs):
                raise _error("Ruta de proceso gestionada HELD: no cualificada todavía.")
            for attr in attrs:
                require(callable(getattr(m,attr)));setattr(m,attr,held)
if __name__=="__main__":
    try:
        require(len(sys.argv)==5 and sys.argv[1]=="--child")
        resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
        child(int(sys.argv[2]),sys.argv[3],sys.argv[4])
    except Exception:sys.exit(HELD)
