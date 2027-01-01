"""Host real OFD inheritance contrast, not runsv or Android evidence."""
import os,sys,stat,subprocess,fcntl,tempfile
from pathlib import Path
here=Path(__file__).parent.resolve();helpers=here.parent/'p1-date-rollover-held/final-output';sys.path[:0]=[str(here),str(helpers)]
import owner_child_lease as q
with tempfile.TemporaryDirectory(prefix='owner-inherited-gate-held-',dir=here) as t:
 base=Path(t);gate=base/'gate';role=base/'role';gate.write_bytes(b'OPENED\n');role.write_bytes(b'');gate.chmod(0o600);role.chmod(0o600)
 g=os.open(gate,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW);r=os.open(role,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  fcntl.flock(g,fcntl.LOCK_SH|fcntl.LOCK_NB);fcntl.flock(r,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert q.lock(g,gate,q.id_tuple(gate.lstat()),os.getpid(),'READ',b'OPENED\n') and q.lock(r,role,q.id_tuple(role.lstat()),os.getpid(),'WRITE')
  cmd='''import os,sys\nfrom pathlib import Path\nsys.path[:0]=sys.argv[1:3]\nimport owner_child_lease as q\ng,r,parent=map(int,sys.argv[3:6]);gate,role=map(Path,sys.argv[6:8]);os.set_inheritable(g,False);os.set_inheritable(r,False)\nassert q.lock(g,gate,q.id_tuple(gate.lstat()),parent,'READ',b'OPENED\\n') and q.lock(r,role,q.id_tuple(role.lstat()),parent,'WRITE')\ntry:q.lock(g,role,q.id_tuple(role.lstat()),parent,'WRITE')\nexcept (ValueError,OSError):pass\nelse:raise AssertionError('swapped FD accepted')\nprint('HOST_CHILD_INHERITED_TWO_ACTUAL_FLOCKS_PASS')'''
  child=subprocess.run([sys.executable,'-I','-S','-B','-c',cmd,str(here),str(helpers),str(g),str(r),str(os.getpid()),str(gate),str(role)],pass_fds=(g,r),capture_output=True,timeout=10)
  assert child.returncode==0,(child.stdout,child.stderr);print(child.stdout.decode().strip())
  assert q.lock(g,gate,q.id_tuple(gate.lstat()),os.getpid(),'READ',b'OPENED\n') and q.lock(r,role,q.id_tuple(role.lstat()),os.getpid(),'WRITE')
 finally:os.close(r);os.close(g)
 print('HOST_PARENT_LOCKS_PERSIST_AFTER_CHILD_REAP_PASS')
