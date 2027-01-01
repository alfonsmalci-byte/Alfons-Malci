"""Owner-layout runsv identity and drain proof for the held manual installer.

Read-only: does not signal, stop, start, write or execute services. It checks
only the four exact service roles, selected HOME/PREFIX values of their
unique runsv processes, and direct Python invocations of their known scripts.
It is not a sandbox against arbitrary same-UID code. No key or owner data is
collected, emitted or persisted. The caller still needs the actual signed
release, boot guard, physical source provenance and exclusive transaction.
"""
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
import fcntl,hashlib,os,re,select,stat
from owner_wrapper_bank import ROLE,FLAGS,inspect_bank
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def ident(s):return (s.st_dev,s.st_ino,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))
def stamp(s):return (*ident(s),s.st_nlink,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
def snapshot(path,limit,mode=None):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and not a.st_mode&0o022 and a.st_size<=limit,'unsupported service metadata')
  if mode is not None:require(stat.S_IMODE(a.st_mode)==mode,'unexpected mode')
  raw=os.read(fd,limit+1);require(len(raw)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(path.lstat()),'metadata changed')
  return raw,stamp(a)
 finally:os.close(fd)
def proc(pid):return Path('/proc')/str(pid)
def proc_stat(pid):
 p=proc(pid);require(p.stat().st_uid==os.getuid(),'foreign UID')
 a=(p/'stat').read_text().rsplit(')',1)[1].split();require(len(a)>=20 and a[19].isdigit() and a[1].isdigit(),'process stat not valid')
 return a[0],(int(a[19]),int(a[1]))
def start(pid):
 state,ticks=proc_stat(pid);require(state!='Z','process not live');return ticks
def pidfd(pid):
 if hasattr(os,'pidfd_open'):fd=os.pidfd_open(pid,0)
 else:
  import ctypes
  fn=ctypes.CDLL('libc.so',use_errno=True).pidfd_open;fn.argtypes=(ctypes.c_int,ctypes.c_uint);fn.restype=ctypes.c_int
  fd=fn(pid,0);require(fd>=0,'pidfd unavailable')
 try:
  require(os.readlink(f'/proc/self/fd/{fd}')=='anon_inode:[pidfd]' and f'Pid:\t{pid}' in Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines() and bool(fcntl.fcntl(fd,fcntl.F_GETFD)&fcntl.FD_CLOEXEC),'pidfd identity')
  return fd
 except BaseException:os.close(fd);raise
def alive(fd):
 p=select.poll();p.register(fd,select.POLLIN);results=p.poll(0)
 if results:require(bool(results[0][1]&select.POLLIN) and not results[0][1]&(select.POLLERR|select.POLLNVAL),'pidfd unavailable')
 return not results
def command(pid):
 with (proc(pid)/'cmdline').open('rb') as f:raw=f.read(16385)
 require(0<len(raw)<=16384 and raw.endswith(b'\0'),'process command not bounded')
 return tuple(os.fsdecode(x) for x in raw[:-1].split(b'\0'))
def process(pid,binary,cwd=None):
 a=start(pid);p=proc(pid)
 require(os.path.samefile(p/'exe',binary),'binary not exact')
 if cwd is not None:require((p/'cwd').resolve(strict=True)==cwd,'supervisor cwd')
 require(start(pid)==a,'process changed');return a

def selected_environment(pid,layout):
 # Read only exact HOME/PREFIX entries for the already authenticated runsv.
 # Unknown values are neither decoded nor stored beyond the bounded stream.
 want={b'HOME':os.fsencode(str(layout.home)),b'PREFIX':os.fsencode(str(layout.prefix))}
 total=0;buf=b'';seen=set()
 with (proc(pid)/'environ').open('rb',buffering=0) as f:
  while True:
   data=f.read(4096)
   if not data:break
   total+=len(data);require(total<=128*1024,'supervisor environment unbounded')
   fields=(buf+data).split(b'\0');buf=fields.pop()
   for field in fields:
    n,sep,value=field.partition(b'=')
    if n in want:
     require(sep and n not in seen and value==want[n],'supervisor environment differs');seen.add(n)
 require(not buf and seen==set(want),'supervisor environment missing')

def exact_supervisors(layout,runsv):
 found={n:[] for n in ROLE};paths={str(layout.prefix/'var/service'/n):n for n in ROLE}
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid!=os.getuid() or (p/'comm').read_text().rstrip('\n')!=runsv.name[:15]:continue
   if not os.path.samefile(p/'exe',runsv):continue
   cwd=str((p/'cwd').resolve(strict=True));n=paths.get(cwd)
   if n:found[n].append(int(p.name))
  except (FileNotFoundError,ProcessLookupError):continue
 require(all(len(v)==1 for v in found.values()),'unique runsv missing')
 return {n:v[0] for n,v in found.items()}

def active_invocations(layout,python):
 found={n:[] for n in ROLE};scripts={str(layout.root/v[0]):n for n,v in ROLE.items()}
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   c=(p/'comm').read_text().rstrip('\n')
   if not (c.startswith('python') or c==python.name[:15]):continue
   if not os.path.samefile(p/'exe',python):continue
   args=command(int(p.name));i=1
   while i<len(args) and args[i] in FLAGS:i+=1
   if i>=len(args) or args[i].startswith('-'):continue
   path=Path(args[i])
   if path.name not in {v[0] for v in ROLE.values()}:continue
   if not path.is_absolute():path=(p/'cwd').resolve(strict=True)/path
   n=scripts.get(str(path.resolve(strict=True)))
   if n:found[n].append((int(p.name),args[i+1:]))
  except (FileNotFoundError,ProcessLookupError):continue
 return found

def status(layout,name):
 raw,_=snapshot(layout.prefix/'var/service'/name/'supervise/status',20)
 require(len(raw)==20,'runit status size')
 return int.from_bytes(raw[12:16],'little')
def marker(layout,n):
 p=layout.prefix/'var/service'/n/'down'
 if not os.path.lexists(p):return False
 require(snapshot(p,0,0o600)[0]==b'','down marker differs');return True

def closed_gate(layout,p,gate_fd):
 require(layout.check(),'owner layout changed');p=Path(p)
 require(p.parent==layout.root,'gate outside trusted layout')
 a=os.fstat(gate_fd);b=p.lstat();require(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and ident(a)==ident(b) and os.pread(gate_fd,8,0)==b'CLOSED\n','gate not closed')
 other=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  # Test an independent file description: no transition if the caller
  # merely claims to own the exclusive gate or holds a shared lease.
  try:fcntl.flock(other,fcntl.LOCK_SH|fcntl.LOCK_NB)
  except BlockingIOError:pass
  else:raise Held('exclusive transition gate not held')
 finally:os.close(other)
 try:fcntl.flock(gate_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise Held('exclusive transition belongs to another holder') from None

def shared_gate(layout,p,gate_fd):
 # Fixed 7-byte state, as CLOSED\n: one pwrite under exclusive lock.
 require(layout.check(),'owner layout changed');p=Path(p)
 require(p.parent==layout.root,'gate outside trusted layout')
 a=os.fstat(gate_fd);z=p.lstat()
 require(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and ident(a)==ident(z) and a.st_size==7,'steady gate identity')
 require(os.pread(gate_fd,8,0)==b'OPENED\n','steady gate not open')
 try:fcntl.flock(gate_fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
 except BlockingIOError:raise Held('transition owns gate') from None
 require(ident(os.fstat(gate_fd))==ident(p.lstat()) and os.pread(gate_fd,8,0)==b'OPENED\n','steady gate not open')
 return [a.st_dev,a.st_ino,a.st_uid,a.st_gid,stat.S_IMODE(a.st_mode)]

def quiet_bank(layout,runsv,python,launcher_pin,gate_path,gate_fd,pins):
 """Fresh read-only proof after previous authenticated child reaps.
 The current supervisor may have restarted while the gate stayed CLOSED.
 No stale PID or previous fixture flag can grant this proof.
 """
 closed_gate(layout,gate_path,gate_fd)
 runsv=Path(runsv).resolve(strict=True);python=Path(python).resolve(strict=True)
 ids=exact_supervisors(layout,runsv)
 require(not any(active_invocations(layout,python).values()),'consumer still active')
 with ExitStack() as stack:
  witnesses={}
  for n,pid in ids.items():
   fd=pidfd(pid);stack.callback(os.close,fd);cwd=layout.prefix/'var/service'/n
   a=process(pid,runsv,cwd);selected_environment(pid,layout)
   require(alive(fd) and process(pid,runsv,cwd)==a and status(layout,n)==0 and marker(layout,n),'service not durably quiet')
   witnesses[n]=(fd,a)
  rows=inspect_bank(layout,python,{n:layout.identities for n in ROLE},launcher_pin,transition_pins=pins)
  require(all(r.originally_disabled for r in rows) and exact_supervisors(layout,runsv)==ids and not any(active_invocations(layout,python).values()),'quiet bank changed')
  for n,pid in ids.items():
   fd,a=witnesses[n];require(alive(fd) and process(pid,runsv,layout.prefix/'var/service'/n)==a and status(layout,n)==0 and marker(layout,n),'service changed')
  closed_gate(layout,gate_path,gate_fd)
  return rows

@dataclass(frozen=True)
class ProcessProof:
 name:str
 supervisor:int
 supervisor_start:tuple
 child:int
 child_start:tuple|None
 disabled:bool
 run_sha:str

class Observation:
 def __init__(self,layout,runsv,python,launcher_pin,*,gate_path,gate_fd):
  self.layout=layout;self.runsv=Path(runsv).resolve(strict=True);self.python=Path(python).resolve(strict=True);self.launcher_pin=launcher_pin
  self.gate_path=Path(gate_path);self.gate_fd=gate_fd;self.stack=ExitStack();self.fds={};self.children={};self.child_starts={}
  try:
   self.gate();self.boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();require(re.fullmatch(r'[a-f0-9-]{36}',self.boot) is not None,'boot identity')
   self.supervisors=exact_supervisors(layout,self.runsv);found=active_invocations(layout,self.python)
   for n,pid in self.supervisors.items():
    cwd=layout.prefix/'var/service'/n;fd=pidfd(pid);self.stack.callback(os.close,fd);self.fds[n]=fd
    a=process(pid,self.runsv,cwd);selected_environment(pid,layout);require(alive(fd) and process(pid,self.runsv,cwd)==a,'supervisor identity changed')
    child=status(layout,n);child_start=None
    if child:
     require(len(found[n])==1 and found[n][0][0]==child,'direct consumer not unique')
     opts={ROLE[n][1]}
     if n=='luna-automejora':opts|={('--daemon','--no-notify'),('--no-notify','--daemon')}
     require(found[n][0][1] in opts,'consumer arguments differ')
     cf=pidfd(child);self.stack.callback(os.close,cf);child_start=process(child,self.python)
     require(child_start[1]==pid and alive(cf),'consumer parent changed');self.children[n]=cf;self.child_starts[n]=(child,child_start)
    else:require(not found[n],'consumer outside supervisor')
    self.fds[n]=(fd,a)
   # These environment proofs are derived here, not accepted from caller input.
   self.bank=inspect_bank(layout,self.python,{n:layout.identities for n in ROLE},launcher_pin)
   self.proofs=tuple(ProcessProof(r.name,self.supervisors[r.name],self.fds[r.name][1],self.child_starts.get(r.name,(0,None))[0],self.child_starts.get(r.name,(0,None))[1],r.originally_disabled,r.old_run_sha) for r in self.bank)
   require(all(bool(p.child)==(p.name in self.children) for p in self.proofs),'initial status changed')
   self.check_before()
  except BaseException:self.stack.close();raise
 def __enter__(self):return self
 def __exit__(self,*_):self.stack.close()
 def gate(self):return closed_gate(self.layout,self.gate_path,self.gate_fd)
 def supervisors_unchanged(self):
  self.gate();require(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==self.boot,'boot changed');require(exact_supervisors(self.layout,self.runsv)==self.supervisors,'supervisor set changed')
  for n,pid in self.supervisors.items():
   fd,a=self.fds[n];require(alive(fd) and process(pid,self.runsv,self.layout.prefix/'var/service'/n)==a,'supervisor identity changed')
   selected_environment(pid,self.layout)
 def check_before(self):
  self.supervisors_unchanged();require(inspect_bank(self.layout,self.python,{n:self.layout.identities for n in ROLE},self.launcher_pin)==self.bank,'wrapper bank changed')
  found=active_invocations(self.layout,self.python)
  for p in self.proofs:
   require(status(self.layout,p.name)==p.child,'child status changed')
   if p.child:
    require(alive(self.children[p.name]) and process(p.child,self.python)==p.child_start and len(found[p.name])==1 and found[p.name][0][0]==p.child,'consumer identity changed')
   else:require(not found[p.name],'consumer outside supervisor')
  return True
 def check_drained(self):
  self.supervisors_unchanged();found=active_invocations(self.layout,self.python)
  rows=inspect_bank(self.layout,self.python,{n:self.layout.identities for n in ROLE},self.launcher_pin)
  for p,old,new in zip(self.proofs,self.bank,rows):
   require(old.name==new.name==p.name and old.directory==new.directory and old.run_identity==new.run_identity and old.old_run_sha==new.old_run_sha and old.planned_run_sha==new.planned_run_sha and old.log_sha==new.log_sha,'wrapper changed during drain')
   require(new.originally_disabled and marker(self.layout,p.name) and status(self.layout,p.name)==0 and not found[p.name],'role not persistently down')
   if p.child:
    require(not alive(self.children[p.name]),'original child not exited')
    try:_,a=proc_stat(p.child)
    except (FileNotFoundError,ProcessLookupError):pass
    else:require(a[0]!=p.child_start[0],'original process not reaped')
  self.supervisors_unchanged();require(not any(active_invocations(self.layout,self.python).values()),'consumer appeared after drain')
  return True
