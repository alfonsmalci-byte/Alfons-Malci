"""Private laboratory only: actual gestor CLI behind real shared start admission."""
import os,sys,stat,hashlib,fcntl,json,time
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root,base,home=map(Path,sys.argv[1:4]);dev,ino=map(int,sys.argv[4:6]);mode,pin=sys.argv[6:8]
assert mode in ('old','new') and base.name.startswith('luna-key-supervisor-qa.') and base.resolve()==base
assert root.name.startswith('luna-old-normal-home.') and home.name.startswith('luna-key-home-') and root.resolve()==root and home.resolve()==home
assert Path.home()==home and not (root/'.env').exists()
assert root!=home and stat.S_IMODE(base.stat().st_mode)==0o700
gate=base/'admission'
class Held(Exception):pass
def check(fd):
 a=os.fstat(fd);b=gate.lstat()
 if not (a.st_dev==b.st_dev==dev and a.st_ino==b.st_ino==ino and a.st_uid==b.st_uid==os.getuid() and stat.S_ISREG(a.st_mode) and stat.S_IMODE(a.st_mode)==0o600 and a.st_nlink==1):raise Held('gate inode')
def sha(raw):return hashlib.sha256(raw).hexdigest()
try:
 fd=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  check(fd)
  try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
  except BlockingIOError:raise Held('exclusive closure')
  check(fd)
  if os.pread(fd,8,0)!=b'OPEN\n':raise Held('closed')
  print('KEY_SUPERVISOR_LEASE_ACQUIRED',mode,flush=True)
  # Receipt and pin derived only from reviewed exact source fixture;
  # no product import or credentials before the admission check.
  raw=(base/'source-map.json').read_bytes()
  assert sha(raw)==pin
  expected=json.loads(raw)
  assert len(expected)==115 and mode in ('old','new')
  actual={p.name:sha(p.read_bytes()) for p in root.iterdir() if p.suffix in ('.py','.sh') and p.is_file() and not p.is_symlink()}
  assert actual==expected and (root/'.luna_synthetic_fixture_ONLY').read_bytes()==b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n'
  def deny(event,args):
   if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external forbidden')
  sys.addaudithook(deny)
  sys.path.insert(0,str(root))
  import gestor_keys_luna as k
  assert Path(k.__file__).parent==root and k.STATE_FILE==home/'.config/luna/estado_keys.json'
  assert not k.ENV_FILE.exists()
  if mode=='new':k.main(['correo','fixture@example.invalid'])
  cycles=[];actual_vigilar=k.vigilar;real_sleep=time.sleep
  def observed(*args,**kwargs):
   value=actual_vigilar(*args,**kwargs)
   assert set(value)==set(k.ORDEN) and all(v.estado=='no_configurada' for v in value.values())
   cycles.append(1);return value
  k.vigilar=observed
  class EndCycle(BaseException):pass
  def wait_release():
   until=time.monotonic()+30
   while not (base/'release').is_file():
    assert time.monotonic()<until
    real_sleep(.04)
   assert (base/'release').read_bytes()==b'RELEASE\n'
  def pause(seconds):
   assert seconds==21600 and cycles==[1]
   if mode=='new':
    print('KEY_SUPERVISOR_ACTUAL_SLEEP_WRITTEN',flush=True);wait_release()
   raise EndCycle()
  k.time.sleep=pause
  if mode=='old':
   print('KEY_SUPERVISOR_PREADMITTED_BEFORE_CYCLE',flush=True);wait_release()
  try:k.main(['servicio'])
  except EndCycle:pass
  else:raise AssertionError('no actual sleep boundary')
  assert cycles==[1] and all(v['estado']=='no_configurada' for v in json.loads(k.STATE_FILE.read_bytes()).values())
  check(fd);assert os.pread(fd,8,0)==b'OPEN\n'
  print('KEY_SUPERVISOR_ACTUAL_CYCLE_RETURNED',mode,flush=True)
 finally:os.close(fd)
except (Held,PermissionError,FileNotFoundError) as e:
 print('KEY_SUPERVISOR_ADMISSION_HELD',type(e).__name__,flush=True);sys.exit(2)
