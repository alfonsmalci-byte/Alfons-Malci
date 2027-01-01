"""Actual host rename/exchange and SIGKILL recovery, synthetic boot bytes."""
import fcntl,hashlib,os,signal,sys,tempfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve();sys.path.insert(0,str(Path(sys.argv[1]).resolve()));sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_boot_guard import variants,ORIGINAL_SHA
from boot_admission import inspect
from boot_guard_exchange import *
original=(here/'boot-original.sh').read_bytes();old,prior,new=variants(original)
initial=dict(os.environ)
def refused(fn):
 try:fn()
 except (Held,ValueError,OSError,RuntimeError):return
 raise AssertionError('unsafe case accepted')
for starting in ('legacy','guarded-v1','unknown','partial-backup'):
 with tempfile.TemporaryDirectory(prefix='luna-boot-exchange-qa.') as t:
  base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';boot=home/'.termux/boot'
  for p in (home,prefix,root,boot):p.mkdir(mode=0o700,parents=True,exist_ok=True)
  hook=boot/'00-luna-telegram';raw=prior if starting=='guarded-v1' else old
  if starting=='unknown':raw=old+b'# unknown\n'
  hook.write_bytes(raw);hook.chmod(0o700);inode=hook.lstat().st_ino
  backup=home/'.luna_boot_guard_qa'
  if starting in ('guarded-v1','partial-backup'):
   backup.mkdir(mode=0o700);put(backup/'original.sh',original,0o600)
   if starting=='guarded-v1':put(backup/'manifest.json',canon({'sha256':ORIGINAL_SHA,'mode':0o700}),0o600)
  os.environ.update(HOME=str(home),PREFIX=str(prefix));layout=_inspect(home,prefix)
  gate=root/'admission';gate.write_bytes(b'CLOSED\n');gate.chmod(0o600)
  fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  key=os.urandom(32);kp=sha(key);rp=sha(b'held synthetic release');tx=home/'.termux/.luna-boot-exchange-held'
  args=(layout,original,gate,fd,key,kp,rp)
  try:
   refused(lambda:protect(*args));assert hook.read_bytes()==raw and not tx.exists()
   if starting in ('unknown','partial-backup'):
    refused(lambda:protect(*args,owner_confirmed=True));assert hook.read_bytes()==raw and not tx.exists()
    print('BOOT_GUARD_ACTUAL_'+starting.upper().replace('-','_')+'_HELD',flush=True);continue
   other=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:refused(lambda:protect(layout,original,gate,other,key,kp,rp,owner_confirmed=True));assert not tx.exists()
   finally:os.close(other)
   if starting=='legacy':
    pid=os.fork()
    if pid==0:
     try:protect(*args,owner_confirmed=True,checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL))
     except BaseException:os._exit(5)
     os._exit(6)
    _,status=os.waitpid(pid,0);assert os.WIFSIGNALED(status) and os.WTERMSIG(status)==signal.SIGKILL,status
    assert load(*args)[1]=='new'
    print('BOOT_GUARD_ACTUAL_SIGKILL_AFTER_EXCHANGE_RECOVERABLE',flush=True)
   assert protect(*args,owner_confirmed=True)=='guarded-v2'
   assert inspect(layout,original).phase=='guarded-v2' and hook.read_bytes()==new
   assert (tx/'slot').read_bytes()==raw and (tx/'slot').lstat().st_ino==inode and (backup/'original.sh').read_bytes()==original
   assert set(p.name for p in boot.iterdir())=={hook.name}
   assert protect(*args,owner_confirmed=True)=='guarded-v2'
   refused(lambda:protect(layout,original,gate,fd,key,kp,'0'*64,owner_confirmed=True))
   unexpected=boot/'other';unexpected.write_bytes(b'SYNTHETIC UNKNOWN DO NOT OPEN')
   refused(lambda:protect(*args,owner_confirmed=True));assert unexpected.read_bytes()==b'SYNTHETIC UNKNOWN DO NOT OPEN'
   unexpected.unlink();assert protect(*args,owner_confirmed=True)=='guarded-v2'
   print('BOOT_GUARD_ACTUAL_'+starting.upper().replace('-','_')+'_EXCHANGE_INODE_BACKUP_IDEMPOTENT_PASS',flush=True)
  finally:os.close(fd);os.environ.clear();os.environ.update(initial)
