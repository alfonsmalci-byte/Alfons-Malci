"""Held QA only: actual existing product entry, synthetic local transport."""
import sys,os,stat,hashlib,types,json,time,subprocess
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root,base,bundle,here,service=map(Path,sys.argv[1:6])
keypin,receiptpin,helperpin=sys.argv[6:9]
assert len(sys.argv)==9 and Path.home()==root and not (root/'.env').exists()
assert service.parent==base and service.name in ('steady-maintenance','steady-maintenance-rival')
def sha(b):return hashlib.sha256(b).hexdigest()
# Same immutable QA helper read via verified bootstrap; no ambient product imports.
p=here/'transition_steady_held.py'
fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
try:
 st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1 and st.st_size<=65536
 with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
 end=os.fstat(fd);assert len(raw)==st.st_size and sha(raw)==helperpin and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns)
finally:os.close(fd)
sm=types.ModuleType('steady_normal_helper');sm.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),sm.__dict__)
try:
 sm.scopes(root,base,bundle,here)
 # Recover only the existing synthetic encrypted fixture key, not from home.
 ident=Path(sm.snapshot(bundle/'synthetic-identity-ref',4096).decode())
 sm.require(ident.name=='identity.txt' and ident.parent.name.startswith('luna-recovery-identity-qa.') and ident.parent.parent==bundle.parent,'identity scope')
 sm.directory_id(ident.parent);sm.require(0<len(sm.snapshot(ident,4096))<=4096,'identity fixture')
 prefix=here.parent/'runtime';age=prefix/'bin/age'
 sm.require(Path(os.environ['PREFIX'])==prefix and Path(sys.executable).resolve().parent==prefix/'bin','runtime')
 enc=sm.snapshot(bundle/'synthetic-recovery.age',8192)
 child=subprocess.run([str(age),'-d','-i',str(ident)],input=enc,capture_output=True,timeout=20,env=dict(os.environ))
 sm.require(child.returncode==0 and len(child.stdout)==32 and sha(child.stdout)==keypin,'synthetic key custody')
 key=child.stdout;del child
 with sm.lease(root,base,bundle,here,key,keypin,receiptpin,maintenance=True,with_fds=True) as (doc,mp,code,ap,check,gatefd,rolefd):
  policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,doc['policy'],code.PACKAGE_PIN)
  assert ap.verify_managed_policy(policy)
  entry=here/'steady_maintenance_entry.py';entry_raw=sm.snapshot(entry,65536)
  sm.require(sha(entry_raw)=='7024908c5908df6bea4120bf186cd0c1988d5384c8917ce72a274537d93b9063','maintenance entry pin')
  print('STEADY_MAINTENANCE_ADMITTED_BEFORE_PRODUCT',flush=True)
  def pause():
   check()
   print('STEADY_MAINTENANCE_ACTUAL_QA_HOLDS_LEASE',flush=True)
   deadline=time.monotonic()+90;release=service/'release'
   while not release.exists():
    sm.require(time.monotonic()<deadline,'release timeout');time.sleep(.025)
   sm.require(sm.snapshot(release,8)==b'RELEASE\n','release marker');check()
  sys.argv=[str(entry),doc['policy'],str(base)]
  entry_main=types.ModuleType('__main__')
  entry_main.__dict__.update(__file__=str(entry),__package__='',__spec__=None,__cached__=None,__loader__=None,QA_PAUSE=pause,QA_POLICY=policy,QA_NORMAL_RELEASE=(receiptpin,gatefd,rolefd,bundle,sm,key,keypin))
  former=sys.modules.get('__main__')
  try:
   sys.modules['__main__']=entry_main
   exec(compile(entry_raw,str(entry),'exec',dont_inherit=True),entry_main.__dict__)
  finally:
   if former is None:sys.modules.pop('__main__',None)
   else:sys.modules['__main__']=former
  check()
  print('STEADY_MAINTENANCE_PRODUCT_FINISHED',flush=True)
except (sm.Held,PermissionError,FileNotFoundError) as err:
 print('STEADY_MAINTENANCE_HELD',str(err),flush=True);sys.exit(2)
