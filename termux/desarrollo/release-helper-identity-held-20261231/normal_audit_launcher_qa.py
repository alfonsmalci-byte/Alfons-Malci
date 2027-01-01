"""HELD QA only: actual audit coordinator route with scoped snapshot and bounded reap."""
import hashlib,json,os,selectors,stat,subprocess,sys,tempfile,time,types
from pathlib import Path
AUDIT_HELPER_PIN='3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'
SCOPE_PIN='120c89018079e55db3e423cec97495461d2e98ea8755376ba99eebfcd9288fa7'
PACKAGE='5649c7a878ab158d755e8df768ffd4c55527c4bfdd9896758e98cf943a936c26'
MARKER=b'NORMAL_AUDIT_REAL_CLOCK_WITH_INHERITED_GATES_PASS\n'
class Held(ValueError):pass
def require(ok,detail):
    if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pinned(path,pin):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        s=os.fstat(fd);z=path.lstat()
        require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022 and s.st_size<=65536 and (s.st_dev,s.st_ino)==(z.st_dev,z.st_ino),'helper identity')
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
        end=os.fstat(fd)
        require(len(raw)==s.st_size and sha(raw)==pin and (s.st_mtime_ns,s.st_ctime_ns,s.st_size)==(end.st_mtime_ns,end.st_ctime_ns,end.st_size),'helper pin')
        return raw
    finally:os.close(fd)
def load(path,pin,name):
    raw=pinned(path,pin)
    mod=types.ModuleType(name);mod.__file__=str(path)
    exec(compile(raw,str(path),'exec',dont_inherit=True),mod.__dict__)
    return mod
def runtime_lib(cfg):
    info=cfg.get('runtime_lib')
    if info is None:return None
    require(Path('/system/bin/getprop').is_file() and os.getuid()>=10000,'native runtime')
    py=Path(cfg['python']);prefix=py.parent.parent;lib=prefix/'lib'
    require(py==Path(sys.executable).resolve() and lib.resolve(strict=True)==lib,'native interpreter')
    for p in (prefix,py,lib):
        s=p.stat();require(s.st_uid==os.getuid() and not s.st_mode&0o022,'runtime identity')
    s=lib.stat();require(stat.S_ISDIR(s.st_mode) and info=={'path':str(lib),'dev':s.st_dev,'ino':s.st_ino,'uid':s.st_uid,'mode':stat.S_IMODE(s.st_mode)},'native lib pin')
    require(':' not in str(lib) and '\n' not in str(lib),'native lib path')
    return str(lib)
def collect_bounded(proc,timeout=15,cap=8192):
    """Single owner, untouched PIPEs; direct child cannot spawn descendants."""
    deadline=time.monotonic()+timeout
    out,err=bytearray(),bytearray()
    try:
        if proc.stdout is None or proc.stderr is None:raise Held('missing audit pipes')
        with selectors.DefaultSelector() as sel:
            for pipe,dest in ((proc.stdout,out),(proc.stderr,err)):
                os.set_blocking(pipe.fileno(),False)
                sel.register(pipe,selectors.EVENT_READ,dest)
            while sel.get_map():
                remaining=deadline-time.monotonic()
                if remaining<=0:raise subprocess.TimeoutExpired(proc.args,timeout)
                for key,_ in sel.select(remaining):
                    room=cap-len(out)-len(err)
                    try:data=os.read(key.fd,min(4096,room+1))
                    except BlockingIOError:continue
                    if not data:sel.unregister(key.fileobj);continue
                    if len(data)>room:raise Held('audit output limit')
                    key.data.extend(data)
        remaining=deadline-time.monotonic()
        if remaining<=0:raise subprocess.TimeoutExpired(proc.args,timeout)
        rc=proc.wait(timeout=remaining)
        return rc,bytes(out),bytes(err)
    except BaseException:
        if proc.poll() is None:proc.kill()
        proc.wait(timeout=5)
        raise
    finally:
        for stream in (proc.stdout,proc.stderr):
            if stream is not None:stream.close()
def child(cfgfd,gatefd,lockfd):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated child')
    with os.fdopen(cfgfd,'rb') as f:
        require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode),'config pipe');raw=f.read(8193)
    require(len(raw)<=8192,'config size')
    cfg=json.loads(raw)
    fields={'root','base','bundle','policy','pin','releasepin','helper','parent','uid','python'}
    require(set(cfg) in (fields,fields|{'runtime_lib'}) and cfg['uid']==os.getuid() and cfg['parent']==os.getppid(),'parent')
    root,base,bundle,pf,helper=map(Path,(cfg['root'],cfg['base'],cfg['bundle'],cfg['policy'],cfg['helper']))
    require(helper==Path(__file__) and helper.name=='normal_audit_launcher_qa.py','snapshot origin')
    require(Path(cfg['python'])==Path(sys.executable).resolve(),'interpreter')
    runtime_lib(cfg)
    au=load(helper.parent/'managed_audit_launch_qa.py',AUDIT_HELPER_PIN,'audit_helper')
    scope=load(helper.parent/'normal_audit_scope_qa.py',SCOPE_PIN,'normal_scope')
    g,mp=au.load_helpers(helper.parent)
    sys.addaudithook(au.block_external)
    scope.normal_scope(g,root,base,bundle,pf,cfg['pin'],cfg['releasepin'],gatefd)
    policy=mp.ManagedPolicy.load(root,pf,cfg['pin'],PACKAGE);require(policy.ready(),'policy')
    au.verified_lock(g,root,lockfd)
    with mp.verified_imports(policy) as finder:
        import luna_auditoria_capacidades as a
        require(policy.managed['luna_auditoria_capacidades.py']==au.AUDIT,'audit pin')
        require(sha(Path(a.__file__).read_bytes())==au.AUDIT,'audit source')
        case=next(x for x in a.CASOS if x[0]=='Fecha y hora local')
        require(a.ejecutar(root,casos=[case],notificar=False,_lock_fd=lockfd)=='terminada','audit did not finish')
        d=a.estado(root);require(d['fuente']=='control aislado' and d['casos'][0]['estado']=='ok','directed case')
        scope.normal_scope(g,root,base,bundle,pf,cfg['pin'],cfg['releasepin'],gatefd)
        require(policy.ready() and not any(n.startswith('test_') for n in finder.loaded),'managed runtime')
    print(MARKER.decode().rstrip(),flush=True)
class NormalLauncher:
    def __init__(self,policy,policyfile,base,bundle,gatefd,releasepin,helper,helper_pin,au,g,mp,*,native_lib=None):
        self.policy=policy;self.root=policy.root;self.base=Path(base);self.bundle=Path(bundle);self.pf=Path(policyfile);self.helper=Path(helper);self.helper_pin=helper_pin
        self.au=au;self.g=g;self.mp=mp;self.gatefd=gatefd;self.releasepin=releasepin
        require(sys.modules.get('managed_audit_launch_qa') is au and au.load_helpers(self.helper.parent)==(g,mp),'parent registry')
        require(type(policy) is mp.ManagedPolicy and sum(isinstance(f,mp.VerifiedFinder) and f.policy is policy for f in sys.meta_path)==1,'parent finder')
        require(self.helper.name=='normal_audit_launcher_qa.py','normal launcher name')
        pinned(self.helper,helper_pin);pinned(self.helper.parent/'managed_audit_launch_qa.py',AUDIT_HELPER_PIN)
        self.scope=load(self.helper.parent/'normal_audit_scope_qa.py',SCOPE_PIN,'normal_scope')
        self.cfg={'root':str(self.root),'base':str(self.base),'bundle':str(self.bundle),'policy':str(self.pf),'pin':policy.pin,'releasepin':releasepin,'helper':str(self.helper),'parent':os.getpid(),'uid':os.getuid(),'python':str(Path(sys.executable).resolve())}
        if native_lib is not None:self.cfg['runtime_lib']=dict(native_lib)
        runtime_lib(self.cfg);self.verify();self.children=[]
    def verify(self):
        require(self.policy.ready(),'policy')
        return self.scope.normal_scope(self.g,self.root,self.base,self.bundle,self.pf,self.policy.pin,self.releasepin,self.gatefd)
    def spawn(self,argv,**kw):
        require(not self.children,'one directed audit child')
        require(len(argv)==4 and argv[:3]==[sys.executable,str(self.root/'luna_auditoria_capacidades.py'),'--lock-fd'],'exact command')
        fd=int(argv[3]);require(argv[3]==str(fd) and fd>=3 and fd!=self.gatefd,'audit fd')
        require(kw==dict(cwd=self.root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,pass_fds=(fd,)),'exact call scope')
        self.verify();self.au.verified_lock(self.g,self.root,fd)
        snapshot=pinned(self.helper,self.helper_pin)
        r,w=os.pipe()
        try:
            data=json.dumps(self.cfg,separators=(',',':')).encode();require(len(data)<4096 and os.write(w,data)==len(data),'config write')
            os.close(w);w=-1
            env={'HOME':str(self.root),'TMPDIR':str(self.base),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
            lib=runtime_lib(self.cfg)
            if lib is not None:env.update({'PREFIX':str(Path(lib).parent),'LD_LIBRARY_PATH':lib,'PATH':str(Path(lib).parent/'bin')+':/system/bin'})
            with tempfile.TemporaryFile(dir=self.base) as snap:
                snap.write(snapshot);snap.flush();snap.seek(0)
                cmd=[self.cfg['python'],'-I','-S','-B','-c',self.au.BOOTSTRAP,str(snap.fileno()),self.helper_pin,str(self.helper),str(r),str(self.gatefd),str(fd)]
                proc=subprocess.Popen(cmd,cwd=self.root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(r,snap.fileno(),self.gatefd,fd),start_new_session=True)
                self.children.append(proc);return proc
        finally:
            os.close(r)
            if w!=-1:os.close(w)
    def install(self):
        return self.au.Launcher.install(self)
    def finish(self):
        require(len(self.children)==1,'one launched audit')
        proc=self.children[0]
        rc,out,err=collect_bounded(proc)
        require(rc==0 and out==MARKER and not err,'directed audit result')
        self.verify()
        return rc
    def close(self):
        for proc in self.children:
            if proc.poll() is None:proc.kill()
            proc.wait(timeout=5)
            for stream in (proc.stdout,proc.stderr):
                if stream is not None and not stream.closed:stream.close()
if __name__=='__main__':
    try:
        require(len(sys.argv)==4,'arguments')
        child(*map(int,sys.argv[1:]))
    except (Held,OSError,ValueError,AssertionError) as e:
        print('NORMAL_AUDIT_HELD',type(e).__name__,flush=True);sys.exit(72)
