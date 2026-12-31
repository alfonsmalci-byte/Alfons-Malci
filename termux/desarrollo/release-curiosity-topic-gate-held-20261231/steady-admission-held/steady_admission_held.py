"""Research fixture only: durable read-only admission after restart, never live service."""
import contextlib,fcntl,hashlib,hmac,json,os,stat,sys,time,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
REGISTRY='007b8f693d4658e762fa797d547c5e9451345cd2aef1081bfa72b96c54b2779f'
SOURCE='f3345b11af390a549a2abf2384f64a4c7b4eaf8d799d1267b80a72f08bc2a13d'
PACKAGE='dc0c453d9d472bb276e1800e4e33167cb809d1ac8987270d39eb6b724b9aee2c'
SCHEMA='luna-held-steady-admission-v1'
LOCKS=('.luna_canal.lock','.luna_automejora.lock','.luna_telegram.lock','.luna_auditoria.lock')
ROLES={'telegram','maintenance','channel','keys'}
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(st):return [st.st_dev,st.st_ino,st.st_uid,stat.S_IMODE(st.st_mode)]
def directory_id(p):
 require(p.is_absolute() and p.resolve(strict=True)==p,'directory scope')
 st=p.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'private directory')
 return identity(st)
def scopes(root,base,helpers):
 # Explicitly NEVER production paths. No install or service side effects.
 require(root.name=='root' and base.name=='authority' and helpers.name=='helpers' and root.parent==base.parent==helpers.parent and root.parent.name.startswith('luna-steady-qa.'),'fixture-only scope')
 return {n:directory_id(p) for n,p in [('root',root),('base',base),('helpers',helpers)]}
def snapshot(p,limit,mode=0o600):
 f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(f);require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==mode and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_size<=limit and identity(st)==identity(p.lstat()),'receipt identity')
  with os.fdopen(f,'rb',closefd=False) as r:raw=r.read(limit+1)
  end=os.fstat(f);require(len(raw)==st.st_size and identity(st)==identity(end)==identity(p.lstat()) and (end.st_mtime_ns,end.st_ctime_ns,end.st_size)==(st.st_mtime_ns,st.st_ctime_ns,st.st_size),'receipt snapshot')
  return raw
 finally:os.close(f)
def registry(helpers):
 p=helpers/'normal_helper_registry_qa.py';raw=snapshot(p,65536)
 require(sha(raw)==REGISTRY,'registry pin')
 reg=types.ModuleType('steady_registry_held');reg.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),reg.__dict__)
 mods=reg.bind_launchers(helpers)
 require(mods[5].PACKAGE_PIN==PACKAGE and mods[7].MAP_PIN==SOURCE,'registry/source binding')
 return mods
def file_identity(p):
 st=p.lstat();require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and st.st_nlink==1 and st.st_size<=128,'lock file')
 return identity(st)
def runtime_identity():
 path=Path(sys.executable).resolve(strict=True)
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);require(stat.S_ISREG(before.st_mode) and before.st_nlink>=1 and not before.st_mode&0o022 and 0<before.st_size<=32*1024*1024,'interpreter scope')
  with os.fdopen(fd,'rb',closefd=False) as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
  after=os.fstat(fd);require(identity(before)==identity(after)==identity(path.lstat()) and (before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_size,after.st_mtime_ns,after.st_ctime_ns),'interpreter replaced')
  return {'path':str(path),'identity':identity(before),'sha256':digest,'version':list(sys.version_info[:3])}
 finally:os.close(fd)
def stable_document(root,base,helpers,mods,policy_pin):
 g,mp=mods[:2];pol=mp.ManagedPolicy.load(root,base/'policy.json',policy_pin,PACKAGE)
 require(pol.ready() and sha(g.json_bytes(pol.managed))==SOURCE,'exact product and seals')
 mp.verify_roles(pol)
 return {'schema':SCHEMA,'held':True,'package':PACKAGE,'source':SOURCE,'registry':REGISTRY,'policy':policy_pin,
         'directory':scopes(root,base,helpers),'interpreter':runtime_identity(),'gate':file_identity(base/'gate'),
         'locks':{n:file_identity(root/n) for n in LOCKS},'seal':sha(g.json_bytes(pol.seal())),
         'roles':sorted(ROLES)}
@contextlib.contextmanager
def admit(root,base,helpers,role,key,keypin):
 root,base,helpers=map(Path,(root,base,helpers))
 require(role in ROLES and type(key) is bytes and len(key)==32 and sha(key)==keypin,'independent synthetic key or role')
 scope=scopes(root,base,helpers)
 mods=registry(helpers);g=mods[0]
 raw=snapshot(base/'steady.json',65536);tag=snapshot(base/'steady.tag',32)
 require(len(tag)==32 and hmac.compare_digest(tag,hmac.digest(key,raw,'sha256')),'steady HMAC')
 doc=json.loads(raw,object_pairs_hook=g.unique_pairs)
 require(g.json_bytes(doc)==raw,'canonical steady receipt')
 require(type(doc) is dict and doc.get('schema')==SCHEMA and doc.get('held') is True,'held receipt schema')
 require(doc.get('directory')==scope,'held receipt directories')
 require(role in doc.get('roles',[]),'held receipt roles')
 # Shared transition gate must outlive the entire read-only admitted lease.
 path=base/'gate';fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  require(file_identity(path)==identity(os.fstat(fd))==doc['gate'],'gate identity')
  try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('transition owns gate') from None
  def check():
   require(os.pread(fd,9,0)==b'OPEN\n' and identity(os.fstat(fd))==file_identity(path)==doc['gate'],'gate closed or replaced')
   require(snapshot(base/'steady.json',65536)==raw and snapshot(base/'steady.tag',32)==tag,'receipt replaced')
   require(stable_document(root,base,helpers,mods,doc['policy'])==doc,'release closure changed')
   return True
  check();yield check;check()
 finally:os.close(fd)
if __name__=='__main__':
 # Fresh process probe. No actual user secret, source content, paths or private
 # history printed. Input key 32 bytes only from synthetic pipe.
 require(len(sys.argv)==6 or (len(sys.argv)==7 and sys.argv[6]=='--hold-synthetic'),'arguments')
 key=sys.stdin.buffer.read(33)
 def deny(event,args):
  if event=='open' and isinstance(args[0],(str,bytes,Path)):
   name=os.fsdecode(args[0]).rsplit('/',1)[-1]
   if name in {'.env','.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json','recuerdos_luna.json'}:raise Held('mutable owner data opened')
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise Held('external operation')
 sys.addaudithook(deny)
 try:
  with admit(*sys.argv[1:4],sys.argv[4],key,sys.argv[5]) as check:
   assert check()
   if len(sys.argv)==7:
    release=Path(sys.argv[2])/'release-qa'
    require(not os.path.lexists(release),'stale synthetic release')
    print('HELD_STEADY_SHARED_LEASE_READY',sys.argv[4],flush=True)
    end=time.monotonic()+15
    while not os.path.lexists(release):
     require(time.monotonic()<end,'synthetic lease timeout');time.sleep(.025)
    require(snapshot(release,16)==b'RELEASE\n','synthetic release marker')
   assert check();print('HELD_STEADY_READONLY_FRESH_PASS',sys.argv[4],flush=True)
 except (Held,PermissionError,OSError,RuntimeError,ValueError,TypeError,KeyError) as e:
  print('HELD_STEADY_REFUSED',type(e).__name__,str(e) if type(e) is Held else 'guard',flush=True);sys.exit(2)
