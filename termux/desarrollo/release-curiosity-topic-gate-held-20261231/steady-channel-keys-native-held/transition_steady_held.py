"""Synthetic-only bridge: issue durable read-only admission after genuine recovery."""
from contextlib import contextmanager
import fcntl,hashlib,hmac,json,os,stat,sys,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
REG='007b8f693d4658e762fa797d547c5e9451345cd2aef1081bfa72b96c54b2779f'
SOURCE='f3345b11af390a549a2abf2384f64a4c7b4eaf8d799d1267b80a72f08bc2a13d'
PACKAGE='dc0c453d9d472bb276e1800e4e33167cb809d1ac8987270d39eb6b724b9aee2c'
SCHEMA='luna-held-transition-steady-v4'
LOCKS=('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock')
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(st):return [st.st_dev,st.st_ino,st.st_uid,stat.S_IMODE(st.st_mode)]
def directory_id(p):
 require(p.is_absolute() and p.resolve(strict=True)==p,'directory scope')
 st=p.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'private directory')
 return identity(st)
def scopes(root,base,bundle,helpers):
 require(root.name.startswith('luna-old-normal-home.') and base.name.startswith('luna-admission-qa.') and bundle.name.startswith('luna-key-recovery-') and root.parent==base.parent==bundle and helpers.name=='final-composed' and helpers.parent not in (root,base,bundle),'fixture-only scope')
 require(os.getuid()>=10000 and hasattr(sys,'getandroidapilevel') and Path(sys.executable).resolve().parent.parent==helpers.parent/'runtime','native fixture runtime')
 return {n:directory_id(p) for n,p in [('root',root),('base',base),('bundle',bundle),('helpers',helpers)]}
def snapshot(p,limit,mode=0o600):
 f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(f);require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==mode and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_size<=limit and identity(st)==identity(p.lstat()),'receipt identity')
  with os.fdopen(f,'rb',closefd=False) as r:raw=r.read(limit+1)
  end=os.fstat(f);require(len(raw)==st.st_size and identity(st)==identity(end)==identity(p.lstat()) and (end.st_mtime_ns,end.st_ctime_ns,end.st_size)==(st.st_mtime_ns,st.st_ctime_ns,st.st_size),'receipt snapshot')
  return raw
 finally:os.close(f)
def file_id(p):
 st=p.lstat();require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_size<=128,'lock file')
 return identity(st)
def runtime_id():
 p=Path(sys.executable).resolve(strict=True)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode) and not a.st_mode&0o022 and 0<a.st_size<=32*1024*1024,'interpreter scope')
  with os.fdopen(fd,'rb',closefd=False) as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
  b=os.fstat(fd);require(identity(a)==identity(b)==identity(p.lstat()) and (a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(b.st_size,b.st_mtime_ns,b.st_ctime_ns),'interpreter changed')
  return {'path':str(p),'id':identity(a),'sha256':digest,'version':list(sys.version_info[:3])}
 finally:os.close(fd)
def registry(helpers):
 p=helpers/'normal_helper_registry_qa.py';raw=snapshot(p,65536);require(sha(raw)==REG,'registry pin')
 reg=types.ModuleType('steady_registry_held');reg.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),reg.__dict__)
 mods=reg.bind_launchers(helpers);require(mods[5].PACKAGE_PIN==PACKAGE and mods[7].MAP_PIN==SOURCE,'registry/source binding')
 return mods[0],mods[1],mods[5],mods[6]
def stable(root,base,bundle,helpers,g,mp,code,ap,profile,policy_pin,plan_sha,wrapper_pin,proof_sha,keyhome,key_start_sha):
 require(keyhome.name.startswith('luna-key-home-') and keyhome.parent==bundle and keyhome not in (root,base,bundle,helpers),'key home scope')
 require(ap.verify_phase(root,profile,'commit'),'profile phase')
 require(sha(snapshot(root/code.TXN/code.PLAN,g.MAX_MANIFEST))==plan_sha,'plan binding')
 pol=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,policy_pin,PACKAGE)
 require(ap.verify_managed_policy(pol) and pol.ready() and pol.managed==profile['managed_new'] and pol.preserved==profile['preserved_top'],'managed policy')
 require(sha(g.json_bytes(ap.catalog()[1]))==SOURCE,'canonical product map')
 mp.verify_roles(pol)
 run=base/'prefix/var/service/luna-actualizaciones/run';down=run.with_name('down')
 require(sha(snapshot(run,8192,0o700))==wrapper_pin and snapshot(down,0)==b'','held wrapper exact or down')
 return {'schema':SCHEMA,'held':True,'package':PACKAGE,'source':SOURCE,'registry':REG,'phase':'commit','profile':profile,'profile_pin':ap.pin(profile),'policy':policy_pin,'plan':plan_sha,'wrapper':wrapper_pin,'reap_proof':proof_sha,'directory':scopes(root,base,bundle,helpers),'gate':file_id(base/'admission'),'telegram_role':file_id(base/'steady-telegram-role'),'maintenance_role':file_id(base/'steady-maintenance-role'),'channel_role':file_id(base/'steady-channel-role'),'keys_role':file_id(base/'steady-keys-role'),'key_home':{'path':str(keyhome),'identity':directory_id(keyhome),'start':key_start_sha},'locks':{n:file_id(root/n) for n in LOCKS},'interpreter':runtime_id(),'seal':sha(g.json_bytes(pol.seal()))}
def issue(root,base,bundle,helpers,g,mp,code,ap,profile,policy_pin,plan_sha,wrapper_pin,key,fd,proof,keyhome):
 # Called ONLY by the exact recovery tail after authenticated actual reaps,
 # while the original gate remains exclusively closed and held.
 require(len(key)==32 and proof() is True,'transition proof')
 path=base/'admission';require(file_id(path)==identity(os.fstat(fd)) and os.pread(fd,8,0)==b'CLOSED\n','issuer gate')
 rival=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  try:fcntl.flock(rival,fcntl.LOCK_SH|fcntl.LOCK_NB)
  except BlockingIOError:pass
  else:raise Held('issuer requires exclusive gate')
 finally:os.close(rival)
 reap=snapshot(bundle/'parent-reap.json',g.MAX_MANIFEST);tag=snapshot(bundle/'parent-reap.tag',32)
 require(hmac.compare_digest(tag,hmac.digest(key,reap,'sha256')),'reap HMAC')
 receipt=json.loads(reap,object_pairs_hook=g.unique_pairs)
 require(g.json_bytes(receipt)==reap and receipt['wait_status']=={'channel':0,'keys':0} and receipt['request']['phase']=='commit','reap status')
 start=snapshot(bundle/'key-start.json',g.MAX_MANIFEST);starttag=snapshot(bundle/'key-start.tag',32)
 require(hmac.compare_digest(starttag,hmac.digest(key,start,'sha256')) and sha(start)==receipt['request']['roles']['keys']['start_receipt_sha'],'historic key start')
 starting=json.loads(start,object_pairs_hook=g.unique_pairs)
 require(g.json_bytes(starting)==start and starting['request']['home']==str(keyhome) and starting['request']['root']==str(root),'key home authenticated')
 with g.directory(base) as role_dir:
  g.write_private_new(role_dir,'steady-telegram-role',b'',0o600)
  g.write_private_new(role_dir,'steady-maintenance-role',b'',0o600)
  g.write_private_new(role_dir,'steady-channel-role',b'',0o600)
  g.write_private_new(role_dir,'steady-keys-role',b'',0o600)
 doc=stable(root,base,bundle,helpers,g,mp,code,ap,profile,policy_pin,plan_sha,wrapper_pin,sha(reap),keyhome,sha(start))
 raw=g.json_bytes(doc);require(len(raw)<=g.MAX_MANIFEST and proof() is True,'issuer precondition')
 with g.directory(base) as fd:
  g.write_private_new(fd,'steady.json',raw,0o600)
  g.write_private_new(fd,'steady.tag',hmac.digest(key,b'LUNA-STABLE-HELD-V4\0'+raw,'sha256'),0o600)
 return sha(raw)
@contextmanager
def lease(root,base,bundle,helpers,key,keypin,receipt_pin,*,telegram=False,maintenance=False,channel=False,keywatch=False,with_fds=False):
 require(sum(map(bool,(telegram,maintenance,channel,keywatch)))<=1,'exclusive role selection')
 require(type(key) is bytes and len(key)==32 and sha(key)==keypin,'independent synthetic key')
 scope=scopes(root,base,bundle,helpers);g,mp,code,ap=registry(helpers)
 raw=snapshot(base/'steady.json',g.MAX_MANIFEST);tag=snapshot(base/'steady.tag',32)
 require(sha(raw)==receipt_pin and len(tag)==32 and hmac.compare_digest(tag,hmac.digest(key,b'LUNA-STABLE-HELD-V4\0'+raw,'sha256')),'durable receipt custody')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(g.json_bytes(doc)==raw and doc['schema']==SCHEMA and doc['held'] is True and doc['directory']==scope,'steady document scope')
 reap=snapshot(bundle/'parent-reap.json',g.MAX_MANIFEST);rt=snapshot(bundle/'parent-reap.tag',32)
 require(sha(reap)==doc['reap_proof'] and hmac.compare_digest(rt,hmac.digest(key,reap,'sha256')),'historical reap evidence')
 start=snapshot(bundle/'key-start.json',g.MAX_MANIFEST);starttag=snapshot(bundle/'key-start.tag',32)
 require(hmac.compare_digest(starttag,hmac.digest(key,start,'sha256')) and sha(start)==doc['key_home']['start'],'historic key start')
 starting=json.loads(start,object_pairs_hook=g.unique_pairs);keyhome=Path(doc['key_home']['path'])
 require(starting['request']['home']==str(keyhome) and starting['request']['root']==str(root),'key home receipt')
 # Historical evidence is authenticated; no current recovery PID required.
 path=base/'admission';fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 role=None
 try:
  require(file_id(path)==identity(os.fstat(fd))==doc['gate'],'gate identity')
  try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('transition owns gate') from None
  def check():
   require(os.pread(fd,8,0)==b'OPEN\n' and identity(os.fstat(fd))==file_id(path)==doc['gate'],'gate closed or replaced')
   require(snapshot(base/'steady.json',g.MAX_MANIFEST)==raw and snapshot(base/'steady.tag',32)==tag and snapshot(bundle/'parent-reap.json',g.MAX_MANIFEST)==reap and snapshot(bundle/'parent-reap.tag',32)==rt and snapshot(bundle/'key-start.json',g.MAX_MANIFEST)==start and snapshot(bundle/'key-start.tag',32)==starttag,'receipt changed')
   require(stable(root,base,bundle,helpers,g,mp,code,ap,doc['profile'],doc['policy'],doc['plan'],doc['wrapper'],sha(reap),keyhome,sha(start))==doc,'steady closure changed')
  check()
  if telegram or maintenance or channel or keywatch:
   role_name='telegram' if telegram else 'maintenance' if maintenance else 'channel' if channel else 'keys'
   rolepath=base/('steady-'+role_name+'-role')
   role=os.open(rolepath,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
   require(file_id(rolepath)==identity(os.fstat(role))==doc[role_name+'_role'],'consumer role identity')
   try:fcntl.flock(role,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:raise Held('consumer role busy before product') from None
   # The three managed code roles also have product-defined root locks.
   # The legacy key watcher has no singleton root lock; the signed historic
   # key role reaps plus exclusive steady role prevent a managed duplicate.
   if not keywatch:
    lock_name='.luna_telegram.lock' if telegram else '.luna_automejora.lock' if maintenance else '.luna_canal.lock'
    lp=root/lock_name;lf=os.open(lp,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
     require(file_id(lp)==identity(os.fstat(lf))==doc['locks'][lock_name],'legacy lock identity')
     try:fcntl.flock(lf,fcntl.LOCK_EX|fcntl.LOCK_NB)
     except BlockingIOError:raise Held('legacy consumer busy before product') from None
    finally:os.close(lf)
   else:require(Path.home()==keyhome and keyhome!=root,'external key HOME')
  check()
  yield (doc,mp,code,ap,check,fd,role) if with_fds else (doc,mp,code,ap,check)
  check()
 finally:
  if role is not None:os.close(role)
  os.close(fd)
def admit(root,base,bundle,helpers,key,keypin,receipt_pin):
 with lease(root,base,bundle,helpers,key,keypin,receipt_pin) as (doc,_,_,_,check):
  return len(doc['profile']['managed_new']),len(doc['profile']['preserved_top'])
if __name__=='__main__':
 require(len(sys.argv)==7,'probe args')
 key=sys.stdin.buffer.read(33)
 def deny(event,args):
  if event=='open' and isinstance(args[0],(str,bytes,Path)):
   name=os.fsdecode(args[0]).rsplit('/',1)[-1]
   if name in {'.env','.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json','recuerdos_luna.json'}:raise Held('mutable data opened')
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise Held('external operation')
 sys.addaudithook(deny)
 try:
  count,extra=admit(*map(Path,sys.argv[1:5]),key,sys.argv[5],sys.argv[6])
  print('STEADY_NATIVE_REAL_TRANSITION_FRESH_READONLY_PASS',count,extra,flush=True)
 except (Held,PermissionError,OSError,RuntimeError,ValueError,TypeError,KeyError) as err:
  print('STEADY_NATIVE_REFUSED',type(err).__name__,str(err) if type(err) is Held else 'guard',flush=True);sys.exit(2)
