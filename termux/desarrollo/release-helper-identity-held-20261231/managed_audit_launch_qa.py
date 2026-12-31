"""HELD host-only QA. Reuse snapshot/inherited lock design from V3.
Fixed synthetic clock case only, no owner's data, no production service.
"""
import ast,fcntl,hashlib,importlib,importlib.util,json,os,stat,subprocess,sys,tempfile,textwrap,time,types
from pathlib import Path
AUDIT='53977f75dc84b670933bdc5450dd2aa2d5534a8ca03bfb9f20b1adbf80f8308b'
HELPERS={'adaptive_lifecycle_seal_qa':'a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce','adaptive_managed_maintenance_qa':'476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d'}
PACKAGE='5649c7a878ab158d755e8df768ffd4c55527c4bfdd9896758e98cf943a936c26'
BOOTSTRAP="""import os,sys,stat,hashlib
fd=int(sys.argv[1]);pin=sys.argv[2];name=sys.argv[3]
with os.fdopen(fd,'rb') as f:
 s=os.fstat(f.fileno())
 if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_size>65536:sys.exit(72)
 raw=f.read(65537)
if len(raw)!=s.st_size or hashlib.sha256(raw).hexdigest()!=pin:sys.exit(72)
sys.argv=[name,*sys.argv[4:]]
exec(compile(raw,name,'exec'),{'__name__':'__main__','__file__':name,'__package__':None})
"""
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(path,pin):
 path=Path(path);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);z=path.lstat()
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022 and st.st_size<=131072 and (st.st_dev,st.st_ino)==(z.st_dev,z.st_ino),'helper identity')
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(131073)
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
 for k,pin in HELPERS.items():
  path=base/(k+'.py')
  snapshots[k]=(path,pin,pinned(path,pin))
 if _loaded_helpers is not None:
  require(set(_loaded_helpers)==set(snapshots),'helper registry scope')
  for k,(path,pin,raw) in snapshots.items():
   mod,oldpath,oldpin=_loaded_helpers[k]
   require(oldpath==path and oldpin==pin and sys.modules.get(k) is mod
           and getattr(mod,'__file__',None)==str(path),'helper object identity')
  return tuple(_loaded_helpers[k][0] for k in HELPERS)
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
  return tuple(created[k][0] for k in HELPERS)
 except BaseException:
  # No partially authenticated set survives our failed initialization; A
  # fresh launcher is required if any approved module raises during exec.
  _loader_failed=True
  for k,(mod,path,pin) in reversed(tuple(created.items())):
   if sys.modules.get(k) is mod:del sys.modules[k]
  raise
 finally:_loading_helpers=False
def root_check(root,base):
 require(root.resolve(strict=True)==root and base.resolve(strict=True)==base and root.parent==base and root.name=='synthetic-root' and base.name.startswith('luna-audit-launch-fixture-'),'synthetic scope')
 require(stat.S_IMODE(root.stat().st_mode)==0o700 and stat.S_IMODE(base.stat().st_mode)==0o700 and not (root/'.env').exists(),'synthetic privacy')
def verified_lock(g,root,fd):
 name='.luna_auditoria.lock'
 with g.directory(root) as d:
  st=os.fstat(fd);g.owner_regular(st,128)
  require(g.ident(st)==g.ident(os.stat(name,dir_fd=d,follow_symlinks=False)),'lock identity')
  probe=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
  try:
   require(g.ident(os.fstat(probe))==g.ident(st),'lock replaced')
   try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise Held('missing inherited lock')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  finally:os.close(probe)
def block_external(event,args):
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden')
def child(cfgfd,lockfd):
 require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'isolated child')
 sys.addaudithook(block_external)
 with os.fdopen(cfgfd,'rb') as f:
  require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode),'config pipe');raw=f.read(8193)
 require(len(raw)<=8192,'config size')
 cfg=json.loads(raw)
 require(set(cfg)=={'root','base','policy','pin','helper','parent','uid'} and cfg['uid']==os.getuid() and cfg['parent']==os.getppid(),'parent')
 root,base,policyfile,helper=map(Path,(cfg['root'],cfg['base'],cfg['policy'],cfg['helper']))
 root_check(root,base)
 require(Path.home()==root and policyfile==base/'policy.json' and helper.parent==base/'helpers' and helper.name=='managed_audit_launch_qa.py','config scope')
 require(str(helper)==__file__,'snapshot origin')
 g,mp=load_helpers(helper.parent)
 policy=mp.ManagedPolicy.load(root,policyfile,cfg['pin'],PACKAGE);require(policy.ready(),'policy')
 verified_lock(g,root,lockfd)
 require(policy.managed['luna_auditoria_capacidades.py']==AUDIT,'audit pin')
 with mp.verified_imports(policy) as finder:
  import luna_auditoria_capacidades as a
  require(sha(Path(a.__file__).read_bytes())==AUDIT,'audit source')
  try:importlib.import_module('test_viajes_luna')
  except ImportError:pass
  else:raise Held('verification import in runtime')
  # Keep the actual inherited lock observable until the parent confirms contention.
  (base/'child-entered').write_text('READY')
  end=time.monotonic()+12
  while not (base/'child-release').is_file():
   require(time.monotonic()<end,'release timeout');time.sleep(.02)
  require((base/'child-release').read_text()=='RELEASE','release token')
  require(policy.ready(),'policy changed')
  verified_lock(g,root,lockfd)
  case=next(x for x in a.CASOS if x[0]=='Fecha y hora local')
  require(a.ejecutar(root,casos=[case],notificar=False,_lock_fd=lockfd)=='terminada','audit did not finish')
  d=a.estado(root)
  require(d['fuente']=='control aislado' and d['casos'][0]['estado']=='ok','directed case')
  require(not any(n.startswith('test_') for n in finder.loaded) and policy.ready(),'managed runtime')
  print('ACTUAL_INHERITED_AUDIT_REAL_CLOCK_PASS_CONTROL_ONLY',flush=True)
class Launcher:
 def __init__(self,policy,policyfile,base,helper,helper_pin):
  self.policy=policy;self.base=Path(base);self.root=policy.root;self.helper=Path(helper);self.helper_pin=helper_pin
  root_check(self.root,self.base);require(Path(policyfile)==self.base/'policy.json','policy file')
  self.g,self.mp=load_helpers(self.helper.parent)
  self.cfg={'root':str(self.root),'base':str(self.base),'policy':str(policyfile),'pin':policy.pin,'helper':str(self.helper),'parent':os.getpid(),'uid':os.getuid()}
  self.children=[]
 def spawn(self,argv,**kw):
  require(len(argv)==4 and argv[:3]==[sys.executable,str(self.root/'luna_auditoria_capacidades.py'),'--lock-fd'],'exact command')
  fd=int(argv[3]);require(argv[3]==str(fd) and fd>=3,'audit fd')
  require(kw==dict(cwd=self.root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,pass_fds=(fd,)),'exact call scope')
  self.policy.ready();verified_lock(self.g,self.root,fd)
  snapshot=pinned(self.helper,self.helper_pin)
  r,w=os.pipe()
  try:
   data=json.dumps(self.cfg,separators=(',',':')).encode();require(len(data)<4096 and os.write(w,data)==len(data),'config write')
   os.close(w);w=-1
   with tempfile.TemporaryFile(dir=self.base) as snap:
    snap.write(snapshot);snap.flush();snap.seek(0)
    cmd=[sys.executable,'-I','-S','-B','-c',BOOTSTRAP,str(snap.fileno()),self.helper_pin,str(self.helper),str(r),str(fd)]
    proc=subprocess.Popen(cmd,cwd=self.root,env={'HOME':str(self.root),'TMPDIR':str(self.base),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(r,snap.fileno(),fd),start_new_session=True,text=True)
    self.children.append(proc);return proc
  finally:
   os.close(r)
   if w!=-1:os.close(w)
 def install(self):
  require(any(isinstance(f,self.mp.VerifiedFinder) and f.policy is self.policy for f in sys.meta_path),'operational finder')
  raw,_=self.policy.read_managed(self.root,'luna_auditoria_capacidades.py');require(sha(raw)==AUDIT,'source pin')
  a=importlib.import_module('luna_auditoria_capacidades')
  node=next(x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='lanzar')
  src=textwrap.dedent(''.join(raw.decode().splitlines(keepends=True)[node.lineno-1:node.end_lineno]))
  require(src.count('subprocess.Popen(')==1,'exact launcher anchor')
  ns=dict(a.__dict__);ns['_verified_audit_spawn']=self.spawn
  exec(compile(src.replace('subprocess.Popen(','_verified_audit_spawn('),'<exact-audit-launch-HELD-QA>','exec'),ns)
  a.lanzar=ns['lanzar'];return a
if __name__=='__main__':
 try:
  require(len(sys.argv)==3,'arguments');child(int(sys.argv[1]),int(sys.argv[2]))
 except (Held,OSError,ValueError,AssertionError) as e:
  print('AUDIT_WORKER_HELD',type(e).__name__,str(e)[:120],flush=True);sys.exit(72)
