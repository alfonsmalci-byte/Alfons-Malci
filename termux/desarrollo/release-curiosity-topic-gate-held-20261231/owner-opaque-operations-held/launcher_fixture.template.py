"""Actual four-role opaque-aware fixture; no external transport or real owner state."""
import hashlib,os,sys,time,types,stat
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==3 and sys.argv[1]=='--role'
role=sys.argv[2];home=Path.home();prefix=Path(os.environ['PREFIX'])
assert home.parent.name.startswith('luna-runsv-bank-native-held.')
helpers=Path(__HELPERS__)
assert hashlib.sha256((helpers/'owner_opaque_steady_held.py').read_bytes()).hexdigest()==__HELPER_SHA__
sys.path.insert(0,str(helpers))
# Authenticate the single reviewed helper registry BEFORE owner_steady imports
# g/mp; otherwise the managed worker correctly rejects unowned preloads.
p=helpers/'normal_helper_registry_qa.py';fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
try:
 a=os.fstat(fd);z=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and not a.st_mode&0o022 and a.st_size<=65536
 stamp=lambda x:(x.st_dev,x.st_ino,x.st_uid,x.st_gid,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
 assert len(raw)==a.st_size and stamp(a)==stamp(z)==stamp(os.fstat(fd))==stamp(p.lstat()) and hashlib.sha256(raw).hexdigest()=='cc4dd2edddb536d1102fbe6e6abe9de29f0c4bd669e23398c1159592028cd12a'
finally:os.close(fd)
registry=types.ModuleType('owner_reviewed_helper_registry');registry.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),registry.__dict__)
mods=registry.bind_launchers(helpers);assert len(mods)==11
from owner_runtime_layout import _inspect
import owner_opaque_steady_held as s
layout=_inspect(home,prefix);release=home/'.luna-release';gate=layout.root/'admission';key=(release/'authority.key').read_bytes()
assert len(key)==32 and hashlib.sha256(key).hexdigest()==__KEYPIN__
runsv=helpers.parent/'runtime/bin/runsv';python=Path(sys.executable).resolve(strict=True);original=(helpers/'boot-original.sh').read_bytes()
def no_opaque(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  name=os.path.basename(os.fsdecode(args[0]));assert not (name.startswith('opaque_') and name.endswith(('.py','.sh','.txt','.md'))),'OPAQUE_OPEN_FORBIDDEN'
sys.addaudithook(no_opaque)
with s.lease(layout,runsv,python,gate,original,key,__KEYPIN__,__RELEASEPIN__,role,with_fds=True) as (policy,check,fds):
 assert policy.ready() and check()
 print('OWNER_STEADY_ACTUAL_ROLE_LEASE '+role,flush=True)
 if role=='telegram':
  import owner_telegram_fixture as t
  t.run(policy,check,release)
 elif role in ('channel','keys'):
  import owner_channel_keys_fixture as k
  k.run(policy,check,release,role)
 elif role=='maintenance':
  import owner_maintenance_fixture as m
  m.run(policy,check,release,(layout,runsv,python,gate,*fds,original,key,__KEYPIN__,__RELEASEPIN__))
 else:raise AssertionError('role')
 end=time.monotonic()+80;marker=release/('qa-'+role+'-release')
 while not marker.exists():
  if time.monotonic()>end:raise ValueError('fixture release timeout')
  time.sleep(.05)
 assert marker.read_bytes()==b'RELEASE\n' and check()
 print('OWNER_STEADY_ACTUAL_ROLE_REAP_READY '+role,flush=True)
