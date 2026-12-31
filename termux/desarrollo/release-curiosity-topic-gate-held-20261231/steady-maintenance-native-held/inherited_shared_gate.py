"""HELD QA only: inspect a known shared flock without converting it."""
import fcntl,os,stat
from pathlib import Path
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def identity(s):
 return [s.st_dev,s.st_ino,s.st_uid,stat.S_IMODE(s.st_mode)]
def lock_receipt(fd,st,owner_pid,mode):
 require(type(owner_pid) is int and owner_pid>0 and mode in ('READ','WRITE'),'lock receipt parameters')
 require(os.getpid()==owner_pid or os.getppid()==owner_pid,'lease owner relation')
 require(fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC,'descriptor must be close-on-exec')
 with open(f'/proc/self/fdinfo/{fd}','rb') as f:raw=f.read(8193)
 require(len(raw)<=8192,'fdinfo bound')
 matches=[]
 for line in raw.decode('ascii').splitlines():
  w=line.split()
  if len(w)!=9 or w[0]!='lock:' or not w[1].endswith(':') or w[2:4]!=['FLOCK','ADVISORY'] or w[7:]!=['0','EOF']:continue
  ma,mi,ino=w[6].split(':')
  if (int(ma,16),int(mi,16),int(ino))==(os.major(st.st_dev),os.minor(st.st_dev),st.st_ino):
   matches.append((w[4],w[5]))
 require(matches==[(mode,str(owner_pid))],'inherited lock descriptor receipt')
 return tuple(matches)
def verify_shared(fd,path,want,owner_pid):
 path=Path(path);require(path.is_absolute() and path.resolve(strict=True)==path,'gate path')
 def check():
  st=os.fstat(fd);z=path.lstat()
  require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1 and st.st_size==5 and identity(st)==identity(z)==want,'gate identity')
  require(os.pread(fd,8,0)==b'OPEN\n','gate closed')
  return lock_receipt(fd,st,owner_pid,'READ')
 before=check()
 other=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  require(identity(os.fstat(other))==want,'independent inode')
  try:fcntl.flock(other,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:pass
  else:raise Held('transition not excluded')
 finally:os.close(other)
 require(check()==before,'lease changed during check')
 return True
