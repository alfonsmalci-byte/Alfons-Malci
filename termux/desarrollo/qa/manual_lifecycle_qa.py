"""QA ONLY: extend original .43 transaction lifecycle without replacing motor.
No runnable production entry, no channel changes. Caller must supply the
exact pinned motor, package and a verified local runit supervisor. All
operations below are for the isolated laboratory until audited on Termux.
"""
from __future__ import annotations
import ast,contextlib,hashlib,json,os,re,secrets,stat,tempfile,time
from pathlib import Path
MAINS=("luna-automejora","luna-telegram")
WATCHER="luna-keys"
NAMES=(*MAINS,WATCHER)
MOTOR_SHA="2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e"
CANAL_SHA="000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31"
JOURNAL=".luna_manual_lifecycle_qa.json"
ORIGINAL=".luna_transaccion_actualizacion.json"
MAX_JOURNAL=128*1024

def digest(data):return hashlib.sha256(data).hexdigest()
def sha(path):return digest(path.read_bytes())
def sync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def read_private(path,maxsize=MAX_JOURNAL):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>maxsize:raise RuntimeError("archivo privado inesperado")
        data=f.read(maxsize+1)
        if len(data)!=s.st_size:raise RuntimeError("archivo privado cambió")
        return data
def write_new(p,data):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
    sync_dir(p.parent)
def replace_private(p,data):
    # Only replace our existing, validated private journal. Any other
    # actor modifying it outside the cooperating channel lock is a blocker.
    read_private(p)
    fd,tmp=tempfile.mkstemp(prefix=".luna-manual-journal-",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p);sync_dir(p.parent)
    finally:
        if os.path.lexists(tmp):os.unlink(tmp)

def parse_package(motor,root,package):
    if sha(root/"luna_actualizador_motor.py")!=MOTOR_SHA or sha(root/"luna_canal_entrega.py")!=CANAL_SHA:raise RuntimeError("motor/canal distintos")
    tree=ast.parse(package)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.Assign) or len(tree.body[0].targets)!=1 or not isinstance(tree.body[0].targets[0],ast.Name) or tree.body[0].targets[0].id!="BASES":raise RuntimeError("delta no literal")
    bases=ast.literal_eval(tree.body[0].value)
    if not isinstance(bases,dict) or len(bases)!=1:raise RuntimeError("base distinta")
    old_desc=next(iter(bases.values()))
    if not isinstance(old_desc,dict) or not old_desc:raise RuntimeError("delta vacío")
    for n,d in old_desc.items():
        if not isinstance(n,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*\.py",n) or n in {"luna_actualizador_motor.py","luna_canal_entrega.py"}:raise RuntimeError("archivo protegido o inválido")
        for h in (d["base"],d["final"]):
            if h is not None and (not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h)):raise RuntimeError("huella inválida")
    return old_desc

class Lifecycle:
    """Supervisor interface: observe(name)->dict state/pid/start_id/run_hash/marker,
    call(op,name)->CompletedProcess (real sv), ready(name,old_pid)->bool.
    The interface must independently validate process identities, run hashes
    and unmanaged duplicates; no raw output or credential passed here.
    Caller holds the original channel lock throughout.
    """
    def __init__(self,motor,root,package,supervisor,checkpoint=lambda stage:None):
        self.motor=motor;self.root=Path(root).resolve(strict=True)
        self.package=package;self.supervisor=supervisor;self.checkpoint=checkpoint
        self.desc=parse_package(motor,self.root,package);self.path=self.root/JOURNAL
        self.original=self.root/ORIGINAL
        self.j=None
    def _phase(self):
        def match(which):
            for name,d in self.desc.items():
                p=self.root/name
                if p.is_symlink():return False
                expected=d[which]
                if expected is None:
                    if os.path.lexists(p):return False
                elif not p.is_file() or self.motor.huella(p.read_text(encoding="utf-8"))!=expected:return False
            return True
        old,new=match("base"),match("final")
        if old==new:return "mixed"
        return "old" if old else "new"
    def _save(self,new=False):
        data=json.dumps(self.j,sort_keys=True,separators=(",",":")).encode()
        if len(data)>MAX_JOURNAL:raise RuntimeError("registro excesivo")
        (write_new if new else replace_private)(self.path,data)
    def _token(self,n):
        return ("luna-manual-qa:"+self.j["token"]+":"+n+"\n").encode()
    def _marker(self,n):
        return self.supervisor.paths[n]/"down"
    def _check(self,n):
        initial=self.j["services"][n]
        got=self.supervisor.observe(n)
        if got["run_hash"]!=initial["run_hash"]:raise RuntimeError("servicio cambió "+n)
        if initial["state"]!="running":
            if got["state"]!=initial["state"] or got["marker"]!=initial["marker"]:raise RuntimeError("servicio parado/ausente cambió "+n)
            return got
        if got["marker"]:
            if read_private(self._marker(n),512)!=self._token(n):raise RuntimeError("pausa ajena "+n)
        return got
    def begin(self):
        if os.path.lexists(self.path) or os.path.lexists(self.original):raise RuntimeError("recuperación pendiente")
        if self._phase()!="old":raise RuntimeError("base no coincide")
        # Must hold original channel lock outside; motor still performs its
        # own full preflight and original automejora lock, backup and seal.
        states={n:self.supervisor.observe(n) for n in NAMES}
        if any(states[n]["state"]!="running" or states[n]["marker"] for n in MAINS):raise RuntimeError("servicio principal parado; no se modificó nada")
        watcher=states[WATCHER]
        if watcher["state"]=="running" and watcher["marker"]:raise RuntimeError("vigilante pausado")
        self.j={"schema":1,"package":digest(self.package.encode()),"token":secrets.token_hex(16),"services":states,"ready":{}}
        self._save(new=True)
        self.checkpoint("journal")
    def load(self):
        self.j=json.loads(read_private(self.path))
        j=self.j
        if set(j)!={"schema","package","token","services","ready"} or j["schema"]!=1 or j["package"]!=digest(self.package.encode()) or not re.fullmatch(r"[0-9a-f]{32}",j["token"]):raise RuntimeError("registro no coincide")
        if set(j["services"])!=set(NAMES) or not isinstance(j["ready"],dict):raise RuntimeError("registro inválido")
        for n,s in j["services"].items():
            if set(s)!={"state","pid","start_id","marker","run_hash"} or s["state"] not in {"running","down","absent"} or type(s["marker"]) is not bool:raise RuntimeError("estado inválido")
            if n in MAINS and (s["state"]!="running" or s["marker"]):raise RuntimeError("estado inicial principal inválido")
            if s["state"]=="running" and (type(s["pid"]) is not int or s["pid"]<1 or s["marker"] or not isinstance(s["start_id"],str) or not re.fullmatch(r"[a-f0-9-]{36}:[0-9]+",s["start_id"])):raise RuntimeError("estado inicial no autorizado")
        for n,ready in j["ready"].items():
            if n not in NAMES or not isinstance(ready,dict) or set(ready)!={"pid","start_id","phase"} or type(ready["pid"]) is not int or not isinstance(ready["start_id"],str) or not re.fullmatch(r"[a-f0-9-]{36}:[0-9]+",ready["start_id"]) or ready["phase"] not in {"old","new"}:raise RuntimeError("prueba de arranque inválida")
        for n in NAMES:self._check(n)
    def _ready_record(self,got,phase):
        return {"pid":got["pid"],"start_id":got["start_id"],"phase":phase}
    def _hold(self,n):
        got=self._check(n)
        if self.j["services"][n]["state"]!="running":return
        if not got["marker"]:
            # If it stopped before we acquired our marker, honor that
            # independent stop. Never create an excuse to start it.
            if got["state"]!="running":raise RuntimeError("parada nueva "+n)
            write_new(self._marker(n),self._token(n))
            self.checkpoint("hold:"+n)
        self._check(n)
    def _call(self,op,n):
        got=self._check(n)
        if self.j["services"][n]["state"]!="running" or not got["marker"]:raise RuntimeError("sin pausa propia "+n)
        result=self.supervisor.call(op,n)
        if result.returncode:raise RuntimeError("runit rechazó "+op+" "+n)
    def _wait(self,n,expected,timeout=12):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            try:
                got=self._check(n)
                if got["state"]==expected:return got
            except self.supervisor.Transient:pass
            time.sleep(.1)
        raise RuntimeError("estado no confirmado "+n)
    def stop(self):
        # Original motor calls this *after* original backup/journal. Hold
        # persists on runsv restart/reboot. Interruptions retain the journal.
        for n in (WATCHER,*MAINS):
            self._hold(n)
            if self.j["services"][n]["state"]!="running":continue
            got=self._check(n)
            if got["state"]=="running":self._call("down",n)
            self._wait(n,"down")
            self.j["ready"].pop(n,None);self._save()
            self.checkpoint("down:"+n)
    def start(self):
        phase=self._phase()
        if phase not in {"old","new"}:raise RuntimeError("código parcial: no iniciar")
        for n in (*reversed(MAINS),WATCHER):
            got=self._check(n)
            if self.j["services"][n]["state"]!="running":continue
            if not got["marker"]:
                # Original service was untouched or hold already cleared;
                # no restart of a voluntarily stopped service.
                if got["state"]!="running":raise RuntimeError("parada ajena "+n)
                if phase=="new" and self.j["ready"].get(n)!=self._ready_record(got,phase):raise RuntimeError("recarga nueva no acreditada "+n)
                continue
            before=got["pid"]
            prior=self.j["ready"].get(n)
            if got["state"]=="running" and prior==self._ready_record(got,phase):continue
            # If resumed after arbitrary interruption, code already on disk
            # is not evidence that surviving process loaded it: reload.
            if got["state"]=="running":
                self._call("down",n);self._wait(n,"down")
            self._call("up",n)
            active=self._wait(n,"running")
            if not self.supervisor.ready(n,self.j["services"][n]["pid"],phase):raise RuntimeError("servicio no acreditó arranque "+n)
            if self._check(n)["start_id"]!=active["start_id"]:raise RuntimeError("PID cambió en verificación "+n)
            self.j["ready"][n]=self._ready_record(active,phase);self._save()
            self.checkpoint("ready:"+n)
    @contextlib.contextmanager
    def hooks(self):
        original=(self.motor.detener,self.motor.iniciar,self.motor.servicio)
        self.motor.detener=self.stop;self.motor.iniciar=self.start
        # Read-only status queries from original motor use actual sv.
        # The only mutating calls occur inside stop/start above.
        def service(op,n):
            if op!="status" or n not in MAINS:raise RuntimeError("operación fuera de ciclo")
            return self.supervisor.raw_status(n)
        self.motor.servicio=service
        try:yield
        finally:self.motor.detener,self.motor.iniciar,self.motor.servicio=original
    def finish(self):
        phase=self._phase()
        if os.path.lexists(self.original) or phase not in {"old","new"}:raise RuntimeError("transacción sin cerrar")
        for n in NAMES:
            got=self._check(n)
            if self.j["services"][n]["state"]!="running":continue
            if got["state"]!="running":raise RuntimeError("servicio no recuperado "+n)
            if phase=="new" and self.j["ready"].get(n)!=self._ready_record(got,phase):raise RuntimeError("recarga nueva no acreditada "+n)
            if got["marker"]:
                if self.j["ready"].get(n)!=self._ready_record(got,phase):raise RuntimeError("recarga no acreditada "+n)
                self._marker(n).unlink();sync_dir(self._marker(n).parent)
                self.checkpoint("released:"+n)
        if read_private(self.path)!=json.dumps(self.j,sort_keys=True,separators=(",",":")).encode():raise RuntimeError("registro cambió")
        self.path.unlink();sync_dir(self.root)
        return phase
    def apply(self,target="8.0.44"):
        self.begin()
        try:
            with self.hooks():self.motor.aplicar(self.root,self.package,target)
        except Exception:
            # Original motor already attempted rollback. If complete,
            # restore/verify only our own holds and do not hide failure.
            if not os.path.lexists(self.original) and self._phase()=="old":
                self.start();self.finish()
            raise
        return self.finish()
    def recover(self):
        self.load()
        if os.path.lexists(self.original):
            with self.hooks():self.motor.recuperar_pendiente(self.root)
        # With no original journal, old or new code must match every
        # descriptor. Never try to reconstruct a mixed state ourselves.
        self.start()
        return self.finish()
