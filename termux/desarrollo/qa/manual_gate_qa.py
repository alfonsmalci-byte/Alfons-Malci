"""QA-only manual gate: exact existing channel lock, no bypass of pauses,
quarantine, resource checks or pending transaction. No executable installer.
"""
from __future__ import annotations
import contextlib,fcntl,hashlib,json,os,stat,shutil
from pathlib import Path
from manual_lifecycle_qa import JOURNAL,ORIGINAL,MOTOR_SHA,CANAL_SHA
RESOURCE_SHA="f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9"
MIN_AVAILABLE=768*1024
MIN_DISK=200*1024*1024
LOCK=".luna_canal.lock"
PAUSE=".luna_pausar_actualizaciones"
STATE="estado_actualizaciones.json"
def safe_root(root):
    root=Path(root)
    if root.is_symlink() or not root.is_dir() or root.stat().st_uid!=os.getuid():raise RuntimeError("instalación existente no verificada")
    return root.resolve(strict=True)
def regular(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022 or not 0<=s.st_size<=limit:raise RuntimeError("archivo local no verificable")
        b=f.read(limit+1)
        if len(b)!=s.st_size:raise RuntimeError("archivo local cambió")
        return b
@contextlib.contextmanager
def channel_lock(root):
    root=safe_root(root);path=root/LOCK
    fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        # Validate before constructing a buffered file object (a FIFO
        # can fail seekability checks even with O_NONBLOCK).
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022:raise RuntimeError("bloqueo del canal inesperado")
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError("canal ocupado; no se modificó Luna") from None
        current=path.lstat()
        if (s.st_ino,s.st_dev)!=(current.st_ino,current.st_dev) or not stat.S_ISREG(current.st_mode):raise RuntimeError("bloqueo sustituido")
        yield root
    finally:os.close(fd)
def gate_locked(root,package,expected,resources,*,recover=False):
    """Call only while channel_lock is held. resources is the exact pinned
    module on production; fixture provides bounded synthetic test object.
    Recheck before confirmation and before real apply. No chargeable route.
    """
    for name,pin in (("luna_actualizador_motor.py",MOTOR_SHA),("luna_canal_entrega.py",CANAL_SHA),("luna_recursos.py",RESOURCE_SHA)):
        if hashlib.sha256(regular(root/name,2*1024*1024)).hexdigest()!=pin:raise RuntimeError("revisión protegida no coincide "+name)
    if hashlib.sha256(package.encode("utf-8")).hexdigest()!=expected:raise RuntimeError("delta no coincide")
    pending=any(os.path.lexists(root/name) for name in (JOURNAL,ORIGINAL))
    if recover:
        if not pending or not os.path.lexists(root/JOURNAL):raise RuntimeError("no existe recuperación manual verificable")
    else:
        if pending:raise RuntimeError("recuperación pendiente")
        if os.path.lexists(root/PAUSE):raise RuntimeError("actualizaciones pausadas; no se elimina la pausa")
        if os.path.lexists(root/STATE):
            try:state=json.loads(regular(root/STATE,128*1024))
            except (ValueError,OSError) as e:raise RuntimeError("estado del canal no verificable") from e
            if not isinstance(state,dict):raise RuntimeError("estado no válido")
            if state.get("bloqueado")==expected:raise RuntimeError("candidato en cuarentena; no se salta")
    available=resources.memoria_kb().get("MemAvailable")
    if type(available) is not int or available<MIN_AVAILABLE:raise RuntimeError("RAM disponible no acreditada o insuficiente")
    ok,_=resources.mantenimiento_disponible()
    if not ok:raise RuntimeError("recursos insuficientes para mantenimiento")
    if shutil.disk_usage(root).free<MIN_DISK:raise RuntimeError("almacenamiento insuficiente")
    return "recover" if recover else "verified_gate"
