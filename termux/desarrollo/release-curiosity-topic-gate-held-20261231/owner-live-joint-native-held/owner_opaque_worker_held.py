"""HELD opaque-aware managed worker; actual native launcher/lock authority.
Distinct child protocol, never weakening the legacy worker's type check.
Synthetic scope only, no owner keys, external action or production install.
"""
import contextvars,fcntl,hashlib,importlib,io,json,os,resource,stat,subprocess,sys,tempfile,types
from pathlib import Path
from contextlib import contextmanager
REGISTRY_PIN='cc4dd2edddb536d1102fbe6e6abe9de29f0c4bd669e23398c1159592028cd12a'
HELD=72
BOOTSTRAP="""import os,sys,stat,hashlib
fd=int(sys.argv[1]);pin=sys.argv[2];name=sys.argv[3]
with os.fdopen(fd,"rb") as f:
 st=os.fstat(f.fileno())
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_size>65536:sys.exit(72)
 raw=f.read(65537)
if len(raw)!=st.st_size or hashlib.sha256(raw).hexdigest()!=pin:sys.exit(72)
sys.argv=[name,*sys.argv[4:]]
exec(compile(raw,name,"exec"),{"__name__":"__main__","__file__":name,"__package__":None})
"""
class Held(ValueError):pass
def require(ok,s='opaque worker held'):
 if not ok:raise Held(s)

def bootstrap_registry(base):
 p=base/'normal_helper_registry_qa.py';fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);z=p.lstat()
  stamp=lambda x:(x.st_dev,x.st_ino,x.st_uid,x.st_gid,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
  require(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and not a.st_mode&0o022 and a.st_size<=65536,'worker registry scope')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
  require(len(raw)==a.st_size and stamp(a)==stamp(z)==stamp(os.fstat(fd))==stamp(p.lstat()) and hashlib.sha256(raw).hexdigest()==REGISTRY_PIN,'worker registry pin')
 finally:os.close(fd)
 registry=types.ModuleType('opaque_worker_child_registry');registry.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),registry.__dict__)
 mods=registry.bind_launchers(base);require(len(mods)==11)
 return mods

def child(pipe,route,mode):
 require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'worker isolation')
 with os.fdopen(pipe,'rb') as f:
  require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode),'worker config pipe')
  raw=f.read(8193)
 require(len(raw)<=8192,'worker config bound')
 def pairs(items):
  result=dict(items);require(len(result)==len(items),'duplicate worker fields');return result
 cfg=json.loads(raw,object_pairs_hook=pairs)
 require(type(cfg) is dict and set(cfg)=={'base','parent','keypin','releasepin','role','gatefd','rolefd','locks','pin','python','runtime_lib'},'worker config scope')
 require(type(cfg['parent']) is int and os.getppid()==cfg['parent'],'worker parent')
 base=Path(cfg['base']);require(base.resolve(strict=True)==base and base==Path(__file__).parent and base.stat().st_uid==os.getuid() and not base.stat().st_mode&0o022)
 sys.path.insert(0,str(base));bootstrap_registry(base)
 import adaptive_lifecycle_seal_qa as g
 import adaptive_managed_maintenance_qa as mp
 import adaptive_managed_workers_qa as wk
 import owner_opaque_steady_held as s
 import owner_joint_transaction as j
 from owner_runtime_layout import _inspect
 require(Path(cfg['python'])==Path(sys.executable).resolve(strict=True),'interpreter')
 home=Path.home();prefix=Path(os.environ['PREFIX']);layout=_inspect(home,prefix)
 require(base.parent==home.parent.parent,'worker helper outside synthetic lab')
 # The native harness places helpers alongside the synthetic layout and runtime.
 # Exact parent/role/receipt proof below is mandatory regardless of caller.
 key=j.read(home/'.luna-release/authority.key',32)
 require(len(key)==32 and j.sha(key)==cfg['keypin'],'synthetic authority mismatch')
 python=Path(cfg['python']);runsv=base.parent/'runtime/bin/runsv';gate=layout.root/'admission';original=(base/'boot-original.sh').read_bytes()
 lib=wk.verified_runtime_lib({'root':str(layout.root),'python':str(python),'runtime_lib':cfg['runtime_lib']})
 require(lib is not None and os.environ.get('LD_LIBRARY_PATH')==lib,'worker runtime library')
 fds=(cfg['gatefd'],cfg['rolefd']);require(len(set(fds))==2 and all(type(x) is int and x>=3 for x in fds),'inherited worker descriptors')
 ids=cfg['locks'];require(ids is None or route=='curiosity' and not set(ids)&set(fds),'worker lock scope')
 data=sys.stdin.read(10001);wk.validate(route,mode,data)
 def deny(event,args):
  if event=='open' and isinstance(args[0],(str,bytes)):
   n=os.path.basename(os.fsdecode(args[0]));require(not(n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md'))),'opaque path opened')
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise Held('external operation forbidden in native synthetic worker')
 sys.addaudithook(deny)
 with s.worker_lease(layout,runsv,python,gate,*fds,original,key,cfg['keypin'],cfg['releasepin'],cfg['role'],cfg['parent']) as policy:
  require(policy.pin==cfg['pin'],'worker policy pin')
  with wk.worker_locks(g,policy.root,ids):
   wk.reject_packages(policy.root)
   with mp.verified_imports(policy):
    name,pin,_=wk.ROUTES[route];raw,_=policy.read_managed(policy.root,name+'.py');require(wk.sha(raw)==pin,'worker route pin')
    m=importlib.import_module(name);sys.stdin=io.StringIO(data)
    if route=='batch':m._leer_lote()
    elif route=='research':
     try:print(json.dumps(m.explorar(mode,data),ensure_ascii=False))
     except (ValueError,OSError,RecursionError) as exc:print(json.dumps({'error':m.proteger_secretos(str(exc))[:180]}))
    else:print(m.Curiosidad(str(policy.root)).ejecutar())

def make(policy,base,helper_pin,keypin,releasepin,role,fds):
 import adaptive_managed_workers_qa as wk
 import adaptive_managed_maintenance_qa as mp
 import adaptive_lifecycle_seal_qa as g
 import owner_opaque_steady_held as s
 from owner_runtime_layout import _inspect
 require(type(policy) is s.Policy and policy.ready(),'opaque worker policy')
 require(role in ('maintenance','telegram') and len(fds)==2 and len(set(fds))==2 and all(type(x) is int and x>=3 for x in fds),'opaque worker role')
 layout=_inspect(Path.home(),Path(os.environ['PREFIX']));release=layout.home/'.luna-release';gate=layout.root/'admission'
 require(layout.root==policy.root,'worker layout');s.inherited_lock(fds[0],gate,s.prior.lock_id(gate),os.getpid(),'READ',b'OPENED\n');s.inherited_lock(fds[1],release/'roles'/role,s.prior.lock_id(release/'roles'/role),os.getpid(),'WRITE')
 base=Path(base);require(base.resolve(strict=True)==base and base!=policy.root and policy.root not in base.parents,'helper scope')
 name=base/'owner_opaque_worker_held.py';wk.read_pinned(name,helper_pin)
 finder=[f for f in sys.meta_path if isinstance(f,mp.VerifiedFinder)];require(len(finder)==1 and finder[0].policy is policy,'worker import boundary')
 py=Path(sys.executable).resolve();lib=py.parent.parent/'lib';st=lib.stat();runtime={'path':str(lib),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid,'mode':stat.S_IMODE(st.st_mode)}
 cfg={'base':str(base),'parent':os.getpid(),'keypin':keypin,'releasepin':releasepin,'role':role,'gatefd':fds[0],'rolefd':fds[1],'pin':policy.pin,'python':str(py),'runtime_lib':runtime}
 require(wk.verified_runtime_lib(dict(cfg,root=str(policy.root)))==str(lib),'worker runtime lib')
 class OpaqueWorker(wk.Worker):
  def __init__(self):
   self.g,self.p,self.policy=g,mp,policy
   self._maintenance=contextvars.ContextVar('opaque_verified_maintenance',default=None)
  def run(self,route,mode,data):
   wk.validate(route,mode,data);policy.ready();wk.reject_packages(policy.root)
   r,w=os.pipe()
   try:
    snapshot=wk.read_pinned(name,helper_pin)
    keys=('PATH','PREFIX','TMPDIR','LANG','LC_ALL','HOME')
    env={k:os.environ[k] for k in keys if k in os.environ}
    env['LD_LIBRARY_PATH']=wk.verified_runtime_lib(dict(cfg,root=str(policy.root)))
    with self.launch_locks(route) as locks,tempfile.TemporaryDirectory(prefix='opaque-worker-',dir=release) as cwd,tempfile.TemporaryFile(dir=release) as code,tempfile.TemporaryFile(dir=release) as out,tempfile.TemporaryFile(dir=release) as err:
     raw=json.dumps(dict(cfg,locks=locks),separators=(',',':')).encode();require(len(raw)<=4096 and os.write(w,raw)==len(raw),'worker wire')
     os.close(w);w=-1;code.write(snapshot);code.flush();code.seek(0)
     cmd=[str(py),'-I','-S','-B','-c',BOOTSTRAP,str(code.fileno()),helper_pin,str(name),'--child',str(r),route,mode]
     proc=subprocess.run(cmd,input=data.encode(),stdout=out,stderr=err,pass_fds=(r,code.fileno(),*fds,*(locks or [])),cwd=cwd,env=env,timeout=wk.ROUTES[route][2])
     out.seek(0);answer=out.read(50001);policy.ready()
     if proc.returncode:
      err.seek(0);diag=err.read(512).decode('utf-8','replace')
      print('OPAQUE_NATIVE_WORKER_DIAG',proc.returncode,diag[:200].replace('\n',' '),flush=True)
     if len(answer)>50000:return subprocess.CompletedProcess(cmd,HELD,'','HELD')
     return subprocess.CompletedProcess(cmd,proc.returncode,answer.decode('utf-8'),'HELD' if proc.returncode else '')
   finally:
    os.close(r)
    if w!=-1:os.close(w)
 return OpaqueWorker()

if __name__=='__main__':
 try:
  require(len(sys.argv)==5 and sys.argv[1]=='--child')
  resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536));child(int(sys.argv[2]),sys.argv[3],sys.argv[4])
 except Exception as exc:
  print('OPAQUE_WORKER_HELD',type(exc).__name__,str(exc)[:160],file=sys.stderr,flush=True);sys.exit(HELD)
