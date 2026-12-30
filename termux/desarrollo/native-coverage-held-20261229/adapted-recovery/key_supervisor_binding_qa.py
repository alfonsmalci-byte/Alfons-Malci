"""Actual signed native runsv owns a known synthetic key watcher; no production."""
import os,sys,stat,subprocess,tempfile,time,select,hashlib,fcntl,hmac,json,shlex,re
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def put(path,raw,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode)
 try:
  with os.fdopen(fd,'wb',closefd=False) as f:f.write(raw);f.flush();os.fsync(fd)
 finally:os.close(fd)
def ident(p):
 s=p.lstat();assert not stat.S_ISLNK(s.st_mode)
 return [s.st_dev,s.st_ino]
def pidfd(pid):
 if hasattr(os,'pidfd_open'):fd=os.pidfd_open(pid,0)
 else:
  import ctypes
  fn=ctypes.CDLL('libc.so',use_errno=True).pidfd_open;fn.argtypes=(ctypes.c_int,ctypes.c_uint);fn.restype=ctypes.c_int
  fd=fn(pid,0);assert fd>=0,ctypes.get_errno()
 assert os.readlink(f'/proc/self/fd/{fd}')=='anon_inode:[pidfd]'
 assert f'Pid:\t{pid}' in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines()
 assert fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC
 return fd
def ready(fd,ms=0):
 p=select.poll();p.register(fd,select.POLLIN)
 r=p.poll(ms);return bool(r and r[0][1]&select.POLLIN and not r[0][1]&(select.POLLERR|select.POLLNVAL))
def proc_receipt(pid,executable,args,parent=None):
 p=Path('/proc')/str(pid);st=(p/'stat').read_bytes().rsplit(b')',1)[1].split()
 assert st[0] not in (b'Z',b'X') and p.stat().st_uid==os.getuid()
 assert (p/'cmdline').read_bytes()==b'\0'.join(os.fsencode(x) for x in args)+b'\0'
 a=(p/'exe').stat();b=executable.stat();assert (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
 if parent is not None:assert int(st[1])==parent
 return {'pid':pid,'start':int(st[19]),'exe':[a.st_dev,a.st_ino],'argv_sha':sha((p/'cmdline').read_bytes()),'uid':os.getuid(),'parent':int(st[1])}
def sv(env,service,verb):
 z=subprocess.run([str(Path(env['PREFIX'])/'bin/sv'),'-w','5',verb,str(service)],env=env,capture_output=True,text=True,timeout=10)
 assert z.returncode==0,(verb,z.stdout,z.stderr)
 return z.stdout
def poll_until(predicate,seconds=25):
 end=time.monotonic()+seconds
 while True:
  v=predicate()
  if v:return v
  assert time.monotonic()<end,'timed out'
  time.sleep(.04)
def snap(home):
 p=home/'.config/luna/estado_keys.json'
 if not p.exists():return None
 return (ident(p),stat.S_IMODE(p.stat().st_mode),sha(p.read_bytes()),p.stat().st_mtime_ns)
