"""Held QA only: actual existing product entry, synthetic local transport."""
import sys,os,stat,hashlib,types,json,time,subprocess
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root,base,bundle,here,service=map(Path,sys.argv[1:6])
keypin,receiptpin,helperpin=sys.argv[6:9]
assert len(sys.argv)==9 and not (root/'.env').exists()
assert service.parent==base and service.name in ('steady-channel','steady-channel-rival','steady-keys','steady-keys-rival')
channel=service.name.startswith('steady-channel');keywatch=not channel
assert (Path.home()==root)==channel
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

 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise sm.Held('network or child forbidden')
 sys.addaudithook(deny)
 with sm.lease(root,base,bundle,here,key,keypin,receiptpin,channel=channel,keywatch=keywatch) as (doc,mp,code,ap,check):
  policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,doc['policy'],code.PACKAGE_PIN)
  assert ap.verify_managed_policy(policy)
  cycle=int(sm.snapshot(base/'steady-cycle',1).decode());assert cycle in (1,2)
  role='CHANNEL' if channel else 'KEYS'
  print('STEADY_'+role+'_ADMITTED_BEFORE_PRODUCT',cycle,flush=True)
  real_sleep=time.sleep
  def wait():
   check()
   print('STEADY_'+role+'_ACTUAL_LEASE',cycle,flush=True)
   deadline=time.monotonic()+120;release=service/'release'
   while not release.exists():
    sm.require(time.monotonic()<deadline,'release timeout');real_sleep(.025)
   sm.require(sm.snapshot(release,8)==b'RELEASE\n','release marker');check()
  class EndCycle(BaseException):pass
  with mp.verified_imports(policy) as finder:
   if channel:
    import luna_canal_observador as c
    assert Path(c.__file__).parent==root and sha(Path(c.__file__).read_bytes())=='65af4b4a2965cd8f742f314dd8b77062d5e1e8e7717bd92a006fc694157205a3'
    assert c.version_local(root)=='8.0.44'
    calls=[];returns=[];actual=c.revisar
    def read(url,limit):
     assert url==c.CATALOGO and limit==131072;calls.append(1);wait()
     entries=[{'desde':'8.0.44','version':'8.0.45','commit':'a'*40,'sha256':'b'*64}] if cycle==1 else []
     return json.dumps({'canal':'luna-termux-1','schema':1,'versiones':entries}).encode()
    def forbidden(*a,**kw):raise AssertionError('no download/install/notice')
    def review(r):
     assert Path(r)==root
     result=actual(r,leer=read,instalar=forbidden,avisar=forbidden,recursos=lambda:(True,{}))
     returns.append(result);return result
    expected='disponible_sin_verificar' if cycle==1 else 'actual'
    def pause(seconds):
     assert seconds==900 and calls==[1] and returns==[expected]
     raise EndCycle
    c.revisar=review;c.time.sleep=pause;sys.argv=[str(c.__file__),'--daemon']
    try:c.main()
    except EndCycle:pass
    else:raise AssertionError('observer daemon did not reach actual interval')
    state=c.estado(root);assert state['version']=='8.0.44' and state['estado']==expected and state['aviso_pendiente']==''
    print('STEADY_CHANNEL_PRODUCT_FINISHED',cycle,expected,flush=True)
   else:
    import gestor_keys_luna as k
    assert Path(k.__file__).parent==root and k.STATE_FILE==Path.home()/'.config/luna/estado_keys.json' and not k.ENV_FILE.exists()
    assert sha(Path(k.__file__).read_bytes())==policy.managed['gestor_keys_luna.py']
    observed=[];actual=k.vigilar
    def watch(*a,**kw):
     assert kw=={'notificar':True}
     result=actual(*a,**kw)
     assert set(result)==set(k.ORDEN) and all(v.estado=='no_configurada' and not v.configurada for v in result.values())
     observed.append(1);return result
    def pause(seconds):
     assert seconds==21600 and observed==[1];wait();raise EndCycle
    k.vigilar=watch;k.time.sleep=pause
    try:k.main(['servicio'])
    except EndCycle:pass
    else:raise AssertionError('key daemon did not reach actual interval')
    assert all(v['estado']=='no_configurada' for v in json.loads(k.STATE_FILE.read_bytes()).values())
    print('STEADY_KEYS_PRODUCT_FINISHED',cycle,flush=True)
   assert not set(finder.loaded)&set(policy.preserved)
  check()
except (sm.Held,PermissionError,FileNotFoundError) as err:
 print('STEADY_'+('CHANNEL' if channel else 'KEYS')+'_HELD',str(err),flush=True);sys.exit(2)
