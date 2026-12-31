"""HELD QA only. Parent supplies verified config, not chat-controlled paths."""
import ast, hashlib, importlib, json, os, stat, subprocess, sys, tempfile, textwrap, types
from pathlib import Path
from contextlib import contextmanager
import resource
import fcntl, contextvars

PINS={
"adaptive_lifecycle_seal_qa":"a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce",
"adaptive_managed_maintenance_qa":"476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d"}
ROUTES={
"batch":("luna_web_real","1628003861daeca5923797d248f0f1460541fc30fd30288481467f86326e1b21",25),
"research":("luna_web_avanzada","a38732d0de038243c4cbb799750858381b0cb3939591e5e004ca701408db2ef7",50),
"curiosity":("luna_curiosidad","f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9",60)}
HELD=72
BOOTSTRAP = """import os,sys,stat,hashlib
fd=int(sys.argv[1]);pin=sys.argv[2];name=sys.argv[3]
with os.fdopen(fd,"rb") as f:
    st=os.fstat(f.fileno())
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_size>524288:sys.exit(72)
    raw=f.read(524289)
if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=pin:sys.exit(72)
sys.argv=[name,*sys.argv[4:]]
exec(compile(raw,name,"exec"),{"__name__":"__main__","__file__":name,"__package__":None})
"""
def sha(data):return hashlib.sha256(data).hexdigest()
class Held(ValueError):pass
def require(condition,detail="Ruta gestionada HELD"):
    if not condition:raise Held(detail)
def read_pinned(path,pin):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=path.lstat()
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=524288 and (st.st_dev,st.st_ino)==(z.st_dev,z.st_ino),'helper identity')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(524289)
  end=os.fstat(fd)
  require(len(raw)==st.st_size and sha(raw)==pin and (st.st_mtime_ns,st.st_ctime_ns,st.st_size)==(end.st_mtime_ns,end.st_ctime_ns,end.st_size),'helper pin')
  return raw
 finally:os.close(fd)
# Registry is local to this freshly authenticated launcher, never to the
# filesystem or __file__ alone. This is a cooperative entry boundary, not a
# sandbox against arbitrary code already executing inside the interpreter.
_loaded_helpers=None
_loading_helpers=False
_loader_failed=False
def load_helpers(base):
 global _loaded_helpers,_loading_helpers,_loader_failed
 require(not _loading_helpers and not _loader_failed,'helper loader unavailable')
 require(Path(base).resolve(strict=True)==base,'helper directory')
 # Read and authenticate every helper before compiling the first, including
 # on legitimate reuse. Never accept a partially loaded or shadowed set.
 snapshots={}
 for k,pin in PINS.items():
  path=base/(k+'.py')
  snapshots[k]=(path,pin,read_pinned(path,pin))
 if _loaded_helpers is not None:
  require(set(_loaded_helpers)==set(snapshots),'helper registry scope')
  for k,(path,pin,raw) in snapshots.items():
   mod,oldpath,oldpin=_loaded_helpers[k]
   require(oldpath==path and oldpin==pin and sys.modules.get(k) is mod
           and getattr(mod,'__file__',None)==str(path),'helper object identity')
  return tuple(_loaded_helpers[k][0] for k in PINS)
 require(not any(k in sys.modules for k in snapshots),'unowned helper preload')
 created={}
 _loading_helpers=True
 try:
  for k,(path,pin,raw) in snapshots.items():
   require(k not in sys.modules,'helper appeared during initialization')
   mod=types.ModuleType(k);mod.__file__=str(path)
   created[k]=(mod,path,pin);sys.modules[k]=mod
   exec(compile(raw,str(path),'exec'),mod.__dict__)
   require(all(sys.modules.get(name) is entry[0] and
               getattr(entry[0],'__file__',None)==str(entry[1])
               for name,entry in created.items()),'helper replaced during initialization')
  require(set(created)==set(snapshots),'incomplete helper load')
  _loaded_helpers=created
  return tuple(created[k][0] for k in PINS)
 except BaseException:
  # No partially authenticated set survives our failed initialization; A
  # fresh launcher is required if any approved module raises during exec.
  _loader_failed=True
  for k,(mod,path,pin) in reversed(tuple(created.items())):
   if sys.modules.get(k) is mod:del sys.modules[k]
  raise
 finally:_loading_helpers=False
def reject_packages(root):
    # No content read. Reject direct package markers independently of known names.
    with os.scandir(root) as items:
        for i,item in enumerate(items):
            require(i<2048)
            if item.is_dir(follow_symlinks=False):
                require(not os.path.lexists(Path(item.path)/"__init__.py"))
def verified_runtime_lib(cfg):
    info=cfg.get("runtime_lib")
    if info is None:return None
    # Native signed-runtime provenance must be verified by the trusted parent;
    # this check binds the exact interpreter prefix/lib identity, nothing from
    # ambient LD_LIBRARY_PATH. Directory identity is not a library attestation.
    require(Path("/system/bin/getprop").is_file() and os.getuid()>=10000)
    require(type(info)==dict and set(info)=={"path","dev","ino","uid","mode"})
    python=Path(cfg["python"]);prefix=python.parent.parent;lib=prefix/"lib"
    require(str(lib)==info["path"] and lib.resolve(strict=True)==lib)
    root=Path(cfg["root"]);require(root!=lib and root not in lib.parents and lib not in root.parents)
    for path in (prefix,python,lib):
        st=path.stat();require(st.st_uid==os.getuid() and not st.st_mode&0o022)
    st=lib.stat();require(stat.S_ISDIR(st.st_mode))
    require(info=={"path":str(lib),"dev":st.st_dev,"ino":st.st_ino,"uid":st.st_uid,"mode":stat.S_IMODE(st.st_mode)})
    require(":" not in str(lib) and "\n" not in str(lib))
    return str(lib)
def config(cfg):
    required={"root","policy","pin","package","base","helper","python","parent","uid"}
    require(set(cfg) in (required,required|{"runtime_lib"}))
    require(cfg["uid"]==os.getuid() and isinstance(cfg["parent"],int))
    root,policy,base,python=map(Path,[cfg["root"],cfg["policy"],cfg["base"],cfg["python"]])
    for path in (root,policy,base,python):require(path.is_absolute() and path.resolve(strict=True)==path)
    require(base!=root and root not in base.parents and python==Path(sys.executable).resolve())
    require(base.stat().st_uid==os.getuid() and not base.stat().st_mode&0o022)
    read_pinned(base/"adaptive_managed_workers_qa.py",cfg["helper"])
    verified_runtime_lib(cfg)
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
def verified_lock_fd(g,root,name,fd):
    # Independent open must be locked by another OFD; inherited OFD must
    # already own that lock. Never call LOCK_UN on an inherited descriptor.
    with g.directory(root) as d:
        st=os.fstat(fd);g.owner_regular(st,128)
        require(g.ident(st)==g.ident(os.stat(name,dir_fd=d,follow_symlinks=False)))
        probe=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
        try:
            require(g.ident(os.fstat(probe))==g.ident(st))
            try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:raise Held("missing inherited flock")
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        finally:os.close(probe)
@contextmanager
def worker_locks(g,root,ids):
    if ids is None:
        with g.fixture_locks(root):yield
        return
    require(type(ids)==list and len(ids)==2 and len(set(ids))==2 and all(type(x)==int and x>=3 for x in ids))
    for name,fd in zip(g.LOCKS,ids):verified_lock_fd(g,root,name,fd)
    # Parent owns both open descriptions throughout wait. Child never unlocks.
    yield
def child(fd,route,mode):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
    with os.fdopen(fd,"rb") as f:
        require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode))
        raw=f.read(8193)
    require(len(raw)<=8192)
    cfg=json.loads(raw)
    ids=cfg.pop("locks",None)
    require(ids is None or route=="curiosity")
    require(os.getppid()==cfg["parent"])
    data=sys.stdin.read(10001);validate(route,mode,data)
    g,p,pol=config(cfg)
    # Native parent may already hold a lock; no nested bypass or wait.
    with worker_locks(g,pol.root,ids):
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
        if "runtime_lib" in cfg:self.cfg["runtime_lib"]=dict(cfg["runtime_lib"])
        self.g,self.p,self.policy=config(cfg)
        self._maintenance=contextvars.ContextVar("verified_curiosity_maintenance",default=None)
    @contextmanager
    def maintenance_handoff(self,stream):
        # Call only from exact adapted automejora cycle while its actual stream
        # remains locked and alive. Channel lock acquired nonblocking below.
        require(self._maintenance.get() is None)
        self.policy.check_maintenance(stream)
        verified_lock_fd(self.g,self.policy.root,self.g.LOCKS[1],stream.fileno())
        token=self._maintenance.set(stream)
        try:yield
        finally:self._maintenance.reset(token)
    @contextmanager
    def launch_locks(self,route):
        stream=self._maintenance.get()
        if route!="curiosity" or stream is None:
            yield None
            return
        self.policy.check_maintenance(stream)
        verified_lock_fd(self.g,self.policy.root,self.g.LOCKS[1],stream.fileno())
        with self.g.directory(self.policy.root) as d:
            n=self.g.LOCKS[0]
            channel=os.open(n,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
            try:
                self.g.owner_regular(os.fstat(channel),128)
                require(self.g.ident(os.fstat(channel))==self.g.ident(os.stat(n,dir_fd=d,follow_symlinks=False)))
                fcntl.flock(channel,fcntl.LOCK_EX|fcntl.LOCK_NB)
                verified_lock_fd(self.g,self.policy.root,n,channel)
                yield [channel,stream.fileno()]
            finally:os.close(channel)
    def run(self,route,mode,data):
        validate(route,mode,data)
        self.policy.ready();reject_packages(self.policy.root)
        r,w=os.pipe()
        try:
            name=str(Path(self.cfg["base"])/"adaptive_managed_workers_qa.py")
            snapshot=read_pinned(name,self.cfg["helper"])
            keys=("PATH","PREFIX","TMPDIR","LANG","LC_ALL")
            keys+=("SSL_CERT_FILE","SSL_CERT_DIR") if route=="batch" else ("HOME",)
            env={k:os.environ[k] for k in keys if k in os.environ}
            lib=verified_runtime_lib(self.cfg)
            if lib is not None:env["LD_LIBRARY_PATH"]=lib
            # No credentials/data passed; actual worker cwd is original, sys.path -I.
            with self.launch_locks(route) as locks, tempfile.TemporaryFile(dir=self.cfg["base"]) as code, tempfile.TemporaryFile(dir=self.cfg["base"]) as out,tempfile.TemporaryFile(dir=self.cfg["base"]) as err:
                child_cfg=dict(self.cfg)
                if locks is not None:child_cfg["locks"]=locks
                raw=json.dumps(child_cfg,separators=(",",":")).encode()
                require(len(raw)<=4096);require(os.write(w,raw)==len(raw));os.close(w);w=-1
                code.write(snapshot);code.flush();code.seek(0)
                cmd=[self.cfg["python"],"-I","-S","-B","-c",BOOTSTRAP,str(code.fileno()),self.cfg["helper"],name,"--child",str(r),route,mode]
                proc=subprocess.run(cmd,input=data.encode(),stdout=out,stderr=err,pass_fds=(r,code.fileno(),*(locks or [])),cwd=self.policy.root,env=env,timeout=ROUTES[route][2])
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
