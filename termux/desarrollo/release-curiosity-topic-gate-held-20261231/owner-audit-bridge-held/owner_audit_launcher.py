"""HELD QA: actual audit coordinator child with inherited owner gate+role+audit locks."""
import os,sys,stat,hashlib,json,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).parent.resolve()
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as mp
import adaptive_code_transaction_qa as code
import owner_joint_transaction as j
import owner_steady_commit as s
from owner_runtime_layout import _inspect
import owner_child_lease as lease
import managed_audit_launch_qa as au
import steady_audit_launcher as prior
AUDIT_HELPER_PIN='8175a2846a0ba78775b064e2604766301b4124f64705ff56d0347676ac220e8c'
PRIOR_PIN='82d5d27d326a33d6dee2222506df75406421353798c62a89ca7032197b95b79b'
MARK=b'OWNER_ACTUAL_AUDIT_CHILD_WITH_INHERITED_GATES_PASS\n'
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def helpers():
 require(sha(Path(au.__file__).read_bytes())==AUDIT_HELPER_PIN and sha(Path(prior.__file__).read_bytes())==PRIOR_PIN,'reviewed audit helpers')
 for n,pin in au.HELPERS.items():
  m=sys.modules[n];require(Path(m.__file__).parent==HERE and sha(Path(m.__file__).read_bytes())==pin,'reviewed helper bytes')
def runtime_lib(p):
 lib=p.parent.parent/'lib';st=lib.stat();require(lib.resolve(strict=True)==lib and st.st_uid==os.getuid() and stat.S_ISDIR(st.st_mode) and not st.st_mode&0o022,'runtime lib scope')
 return {'path':str(lib),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid,'mode':stat.S_IMODE(st.st_mode)}
def child(cfgfd,gatefd,rolefd,lockfd):
 require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android','isolated native audit')
 with os.fdopen(cfgfd,'rb') as f:
  require(stat.S_ISFIFO(os.fstat(f.fileno()).st_mode),'config pipe');raw=f.read(8193)
 require(len(raw)<=8192,'config size');cfg=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(set(cfg)=={'home','prefix','root','base','policy','pin','releasepin','helper','parent','uid','python','keypin','runtime_lib'} and cfg['uid']==os.getuid() and cfg['parent']==os.getppid(),'child config')
 home,prefix,root,base,pf,helper,python=map(Path,(cfg['home'],cfg['prefix'],cfg['root'],cfg['base'],cfg['policy'],cfg['helper'],cfg['python']))
 require(home.parent.name.startswith('luna-runsv-bank-native-held.') and root==home/'luna' and base==home/'.luna-release/maintenance-work' and pf==root/code.TXN/code.POLICY and helper==Path(__file__) and python==Path(sys.executable).resolve(),'child scope')
 require(runtime_lib(python)==cfg['runtime_lib'],'child runtime');layout=_inspect(home,prefix);release=home/'.luna-release';gate=root/'admission';key=j.read(release/'authority.key',32);require(len(key)==32 and sha(key)==cfg['keypin'],'fixture authority')
 for fd in (gatefd,rolefd,lockfd):os.set_inheritable(fd,False)
 original=(HERE/'boot-original.sh').read_bytes();runsv=HERE.parent/'runtime/bin/runsv';helpers();sys.addaudithook(au.block_external)
 def check():
  doc,pol=lease.verify(layout,runsv,python,gate,gatefd,rolefd,original,key,cfg['keypin'],cfg['releasepin'],cfg['parent']);require(pol.pin==cfg['pin'],'child policy');return pol
 policy=check();au.verified_lock(g,root,lockfd)
 with mp.verified_imports(policy) as finder:
  import luna_auditoria_capacidades as a
  require(policy.managed['luna_auditoria_capacidades.py']==au.AUDIT and sha(Path(a.__file__).read_bytes())==au.AUDIT,'audit source')
  case=next(x for x in a.CASOS if x[0]=='Fecha y hora local')
  require(a.ejecutar(root,casos=[case],notificar=False,_lock_fd=lockfd)=='terminada','audit did not finish')
  result=a.estado(root);require(result['fuente']=='control aislado' and result['casos'][0]['estado']=='ok','directed clock case')
  require(check().pin==policy.pin and not any(n.startswith('test_') for n in finder.loaded) and not set(finder.loaded)&set(policy.preserved),'child closure')
 print(MARK.decode().rstrip(),flush=True)
class Launcher:
 def __init__(self,policy,base,layout,runsv,python,gate,gatefd,rolefd,original,key,keypin,releasepin,helper_pin):
  self.policy=policy;self.root=policy.root;self.base=Path(base);self.mp=mp;self.layout=layout;self.runsv=runsv;self.gate=gate;self.gatefd=gatefd;self.rolefd=rolefd;self.original=original;self.key=key;self.keypin=keypin;self.releasepin=releasepin;self.python=python;self.helper=Path(__file__);self.helper_pin=helper_pin;self.children=[]
  helpers();au.pinned(self.helper,helper_pin)
  self.cfg={'home':str(layout.home),'prefix':str(layout.prefix),'root':str(layout.root),'base':str(base),'policy':str(layout.root/code.TXN/code.POLICY),'pin':policy.pin,'releasepin':releasepin,'helper':str(self.helper),'parent':os.getpid(),'uid':os.getuid(),'python':str(python),'keypin':keypin,'runtime_lib':runtime_lib(python)}
  self.verify()
 def verify(self):
  d,p=lease.verify(self.layout,self.runsv,self.python,self.gate,self.gatefd,self.rolefd,self.original,self.key,self.keypin,self.releasepin,os.getpid());require(p.pin==self.policy.pin,'parent policy');return True
 def spawn(self,argv,**kw):
  require(not self.children and len(argv)==4 and argv[:3]==[sys.executable,str(self.root/'luna_auditoria_capacidades.py'),'--lock-fd'],'exact command')
  fd=int(argv[3]);require(argv[3]==str(fd) and fd>=3 and fd not in (self.gatefd,self.rolefd),'audit fd')
  require(kw==dict(cwd=self.root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,pass_fds=(fd,)),'exact call scope')
  self.verify();au.verified_lock(g,self.root,fd);snapshot=au.pinned(self.helper,self.helper_pin);r,w=os.pipe()
  try:
   data=j.canon(self.cfg);require(len(data)<4096 and os.write(w,data)==len(data),'config write');os.close(w);w=-1
   lib=Path(self.cfg['runtime_lib']['path']);env={'HOME':str(self.layout.home),'PREFIX':str(self.layout.prefix),'TMPDIR':str(self.base),'LANG':'C.UTF-8','PATH':str(lib.parent/'bin')+':/system/bin','LD_LIBRARY_PATH':str(lib)+':/data/data/com.termux/files/usr/lib'}
   with tempfile.TemporaryFile(dir=self.base) as snap:
    snap.write(snapshot);snap.flush();snap.seek(0)
    cmd=[str(self.python),'-I','-S','-B','-c',au.BOOTSTRAP,str(snap.fileno()),self.helper_pin,str(self.helper),str(r),str(self.gatefd),str(self.rolefd),str(fd)]
    proc=subprocess.Popen(cmd,cwd=self.root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(r,snap.fileno(),self.gatefd,self.rolefd,fd),start_new_session=True)
    self.children.append(proc);return proc
  finally:
   os.close(r)
   if w!=-1:os.close(w)
 def install(self):return au.Launcher.install(self)
 def finish(self):
  require(len(self.children)==1,'one launched audit');rc,out,err=prior.collect_bounded(self.children[0],timeout=30)
  require(rc==0 and out==MARK and not err,'directed audit result '+str(rc)+repr(err[-500:])+repr(out[-500:]));self.verify();return 0
 def close(self):
  for p in self.children:
   if p.poll() is None:p.kill()
   p.wait(timeout=5)
   for stream in (p.stdout,p.stderr):
    if stream is not None and not stream.closed:stream.close()
if __name__=='__main__':
 require(len(sys.argv)==5,'arguments');child(*map(int,sys.argv[1:]))
