"""Verify owner-layout existing inherited transition and maintenance OFDs (HELD QA)."""
import os,stat,fcntl,sys,hashlib
from pathlib import Path
import owner_steady_commit as s
from owner_runsv_proof_held import snapshot
import inherited_shared_gate as inherited
PIN='aeb1777df92686423b2166bf0c33e342f3825f8afa2600ab5de8f16a85543cd9'
class Held(ValueError):pass
def require(ok,msg):
 if not ok:raise Held(msg)
def id_tuple(st):return [st.st_dev,st.st_ino,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode)]
def lock(fd,path,want,parent,mode,payload=None):
 require(fd>=3 and path.resolve(strict=True)==path,'inherited path')
 def verify():
  st=os.fstat(fd);z=path.lstat();require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and id_tuple(st)==id_tuple(z)==want,'inherited inode')
  if payload is not None:require(st.st_size==len(payload) and os.pread(fd,len(payload)+1,0)==payload,'gate not open')
  return inherited.lock_receipt(fd,st,parent,mode)
 old=verify();probe=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  require(id_tuple(os.fstat(probe))==want,'probe inode changed')
  try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:pass
  else:raise Held('transition or role is not held')
 finally:os.close(probe)
 require(verify()==old,'inherited lock changed');return True

def verify(layout,runsv,python,gate,gatefd,rolefd,original,key,keypin,releasepin,parent):
 require(os.getpid()==parent or os.getppid()==parent,'actual maintenance parent')
 require(gatefd!=rolefd and hashlib.sha256(Path(inherited.__file__).read_bytes()).hexdigest()==PIN,'inherited helper pin')
 # Require inherited flock receipt before any re-acquiring shared_gate call.
 gateid=id_tuple(gate.lstat());rolepath=s.release(layout)/'roles'/'maintenance';roleid=id_tuple(rolepath.lstat())
 lock(gatefd,gate,gateid,parent,'READ',b'OPENED\n');lock(rolefd,rolepath,roleid,parent,'WRITE')
 doc,policy=s.steady_bank(layout,runsv,python,gate,gatefd,original,key,keypin,releasepin,'maintenance',consumer_pid=None if os.getpid()==parent else parent)
 require(doc['gate']==gateid and doc['roles']['maintenance']==roleid,'authenticated inherited role')
 lock(gatefd,gate,doc['gate'],parent,'READ',b'OPENED\n');lock(rolefd,rolepath,doc['roles']['maintenance'],parent,'WRITE')
 return doc,policy
