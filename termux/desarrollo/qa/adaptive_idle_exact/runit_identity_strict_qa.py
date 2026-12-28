"""QA-only read/act adapter for exact local runit services.
No entry point and no auto-restart. Adapt to the final manual installer
only after physical Termux constraints are checked. Caller supplies its
trusted root and binaries; tests use synthetic HOME and real runit.
"""
from __future__ import annotations
import fcntl,hashlib,os,re,stat,subprocess,time,json
from pathlib import Path
MAINS=("luna-automejora","luna-telegram")
WATCHER="luna-keys"
NAMES=(*MAINS,WATCHER)
SCRIPTS={MAINS[0]:("automejora_luna.py",("--daemon",)),MAINS[1]:("telegram_luna.py",()),WATCHER:("gestor_keys_luna.py",("servicio",))}
FLAGS={"-u","-B","-I","-E","-s"}
class Transient(RuntimeError):pass

def read_regular(path,limit,private=False):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&(0o077 if private else 0o022) or s.st_size>limit:raise RuntimeError("archivo inesperado")
        b=f.read(limit+1)
        if len(b)!=s.st_size:raise RuntimeError("archivo cambió")
        return b

def consumer_lock(path,pid):
    # Read-only verification of the existing Telegram consumer lock; a PID
    # string alone is not readiness. Never truncate/delete the owner's lock.
    # Linux flock blocked + exact PID + same inode: local occupancy only,
    # not proof of getUpdates or an actual reply.
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022 or not 1<=s.st_size<=32:return False
            if f.read(33).strip()!=str(pid).encode():return False
            try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                current=path.lstat()
                return stat.S_ISREG(current.st_mode) and (current.st_dev,current.st_ino)==(s.st_dev,s.st_ino)
            else:
                fcntl.flock(f.fileno(),fcntl.LOCK_UN)
                return False
    except (OSError,ValueError):return False

def process_identity(pid,boot_id):
    p=Path("/proc")/str(pid)
    if p.stat().st_uid!=os.getuid():raise RuntimeError("proceso de otro UID")
    # stat field 22, after stripping parenthesized comm (which can
    # itself contain spaces and parentheses). Boot ID prevents PID or
    # start-tick reuse across reboot from being mistaken for readiness.
    tail=(p/"stat").read_text().rsplit(")",1)[1].split()
    if len(tail)<20 or not tail[19].isdigit() or tail[0]=="Z":raise Transient("proceso no vivo")
    return boot_id+":"+tail[19]

def script_invocation(proc,root):
    """Recognize only direct Python invocation of one of Luna's exact
    root service scripts, not a grep, shell snippet or arbitrary path.
    Return name/args even if unexpected flags so preflight can refuse it.
    """
    with (proc/"cmdline").open("rb") as f:raw=f.read(16385)
    if not raw or len(raw)>16384:return None
    argv=[os.fsdecode(x) for x in raw.split(b"\0") if x]
    if len(argv)<2:return None
    i=1
    while i<len(argv) and argv[i] in FLAGS:i+=1
    if i>=len(argv) or argv[i].startswith("-"):return None
    token=Path(argv[i])
    if token.name not in {v[0] for v in SCRIPTS.values()}:return None
    if not token.is_absolute():token=(proc/"cwd").resolve(strict=True)/token
    token=token.resolve(strict=True)
    for name,(script,_) in SCRIPTS.items():
        if token==root/script:return name,tuple(argv[i+1:])
    return None

class RunitAdapter:
    Transient=Transient
    def __init__(self,root,services,allowed_root,sv,runsv,python,state_file,*,run_validator=None):
        self.root=Path(root).resolve(strict=True)
        self.services=Path(services).resolve(strict=True)
        self.allowed=Path(allowed_root).resolve(strict=True)
        self.sv=Path(sv).resolve(strict=True);self.runsv=Path(runsv).resolve(strict=True)
        self.python=Path(python).resolve(strict=True)
        self.state_file=Path(state_file)
        self.run_validator=run_validator
        self.boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        if not re.fullmatch(r"[a-f0-9-]{36}",self.boot):raise RuntimeError("identidad de arranque no verificable")
        if not self.services.is_relative_to(self.allowed):raise RuntimeError("directorio de servicios ajeno")
        self.paths={}
        self.started_ns={}
        for n in NAMES:
            p=self.services/n
            if not os.path.lexists(p):continue
            real=p.resolve(strict=True)
            st=real.stat()
            if not real.is_relative_to(self.allowed) or not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022:raise RuntimeError("directorio de servicio ajeno "+n)
            self._run_hash(real,n)
            self.paths[n]=real
    def _run_hash(self,path,name):
        if self.run_validator is not None:
            return self.run_validator(path,name)
        # Fixture-only compatibility; final installer must supply validator.
        return hashlib.sha256(read_regular(path/"run",65536)).hexdigest()
    def raw_status(self,name):
        if name not in NAMES or name not in self.paths:raise RuntimeError("servicio no verificado")
        return subprocess.run([str(self.sv),"status",str(self.paths[name])],capture_output=True,text=True,timeout=10)
    def _active_invocations(self,n):
        found=set()
        for p in Path("/proc").iterdir():
            if not p.name.isdecimal():continue
            try:
                if p.stat().st_uid!=os.getuid():continue
                entry=script_invocation(p,self.root)
                if entry and entry[0]==n:found.add(int(p.name))
            except (FileNotFoundError,ProcessLookupError):continue
            except PermissionError as e:raise RuntimeError("no se pudo descartar un proceso propio") from e
            except OSError as e:
                # A process can exit between stat and cwd/cmdline reads.
                if not p.exists():continue
                raise RuntimeError("proceso propio no verificable") from e
        return found
    def _identity(self,name,pid):
        p=Path("/proc")/str(pid)
        try:
            token=process_identity(pid,self.boot)
            if (p/"exe").resolve(strict=True)!=self.python:raise Transient("ejecutable no coincide")
            invocation=script_invocation(p,self.root)
            permitted={SCRIPTS[name][1]}
            if name==MAINS[0]:permitted.add(("--daemon","--no-notify"));permitted.add(("--no-notify","--daemon"))
            if not invocation or invocation[0]!=name or invocation[1] not in permitted:raise Transient("argumentos de servicio no coinciden")
            pp=re.search(r"(?m)^PPid:\s+(\d+)$",(p/"status").read_text())
            if not pp:raise Transient("supervisor PID no verificable")
            parent=Path("/proc")/pp[1]
            if parent.stat().st_uid!=os.getuid() or (parent/"exe").resolve(strict=True)!=self.runsv or (parent/"cwd").resolve(strict=True)!=self.paths[name]:raise Transient("supervisor no coincide")
            if process_identity(pid,self.boot)!=token:raise Transient("PID cambió")
            return token
        except (FileNotFoundError,ProcessLookupError):raise Transient("proceso cambió") from None
    def observe(self,n):
        if n not in NAMES:raise RuntimeError("servicio desconocido")
        if n not in self.paths:
            if os.path.lexists(self.services/n) or self._active_invocations(n):raise RuntimeError("servicio/proceso no gestionado "+n)
            return {"state":"absent","pid":None,"start_id":None,"marker":False,"run_hash":None}
        path=self.paths[n]
        if (self.services/n).resolve(strict=True)!=path:raise RuntimeError("servicio cambió "+n)
        run_hash=self._run_hash(path,n)
        r=self.raw_status(n)
        if r.returncode:raise Transient("estado runit no disponible")
        line=r.stdout.strip().split(";",1)[0].strip()
        marker=os.path.lexists(path/"down")
        m=re.fullmatch(r"run: "+re.escape(str(path))+r": \(pid ([1-9][0-9]*)\) [0-9]+s(?:, normally down)?",line)
        if m:
            pid=int(m[1]);token=self._identity(n,pid)
            if self._active_invocations(n)!={pid}:raise RuntimeError("consumidor/vigilante no único "+n)
            return {"state":"running","pid":pid,"start_id":token,"marker":marker,"run_hash":run_hash}
        if re.fullmatch(r"down: "+re.escape(str(path))+r": [0-9]+s(?:, normally up)?",line):
            if self._active_invocations(n):raise RuntimeError("proceso fuera de supervisor "+n)
            return {"state":"down","pid":None,"start_id":None,"marker":marker,"run_hash":run_hash}
        raise Transient("servicio pausado o transición")
    def call(self,op,n):
        if op not in {"down","up"}:raise RuntimeError("operación no autorizada")
        prev=self.observe(n)
        if not prev["marker"] or (op=="down" and prev["state"]!="running") or (op=="up" and prev["state"]!="down"):raise RuntimeError("estado no apto para ciclo")
        if op=="up":self.started_ns[n]=time.time_ns()
        return subprocess.run([str(self.sv),op,str(self.paths[n])],capture_output=True,text=True,timeout=20)
    def ready(self,n,old_pid,phase):
        # No model/API test performed by adapter. Telegram requires the existing occupied consumer lock in addition
        # to process identity; automejora stability only. Further Telegram
        # owner acceptance required, neither is proof of a real reply.
        start=self.observe(n)
        if start["state"]!="running" or start["pid"]==old_pid:return False
        end=time.monotonic()+(90 if n in (WATCHER,MAINS[1]) else 6)
        repeats=0
        while time.monotonic()<end:
            try:now=self.observe(n)
            except Transient:return False
            if now["state"]!="running" or now["start_id"]!=start["start_id"]:return False
            if n==WATCHER:
                try:
                    if self.state_file.stat().st_mtime_ns>=self.started_ns[n]:
                        state=json.loads(read_regular(self.state_file,128*1024,private=True))
                        if isinstance(state,dict) and state:return True
                except (OSError,ValueError,RuntimeError,KeyError):pass
            elif n==MAINS[1]:
                if consumer_lock(self.root/".luna_telegram.lock",now["pid"]):return True
            else:
                repeats+=1
                if repeats>=3:return True
            time.sleep(2 if n in MAINS else .5)
        return False
