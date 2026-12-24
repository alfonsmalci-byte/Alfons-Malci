"""QA-only exact prior boot-script protection, with explicit confirmation
and recoverable private backup. No unknown boot hooks are executed,
rewritten or deleted. Call only in verified manual installer or fixture.
"""
import os,stat,hashlib,tempfile,json
from pathlib import Path
from boot_hold_guard_qa import guarded,ORIGINAL_SHA
from manual_lifecycle_qa import sync_dir,write_new
NAME="00-luna-telegram"
BACKUP=".luna_boot_guard_qa"
EXPECTED="e090c492ad4f80113a18d70bb0b52e5d02f712adc2fb8ea63239d95971298611"

def trusted_dir(path,private=False):
    st=path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o022 or (private and stat.S_IMODE(st.st_mode)!=0o700):
        raise RuntimeError("directorio de arranque no comprobable")
    return st

def read_script(path,*,private=False):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or s.st_mode&0o022 or s.st_size>65536 or (private and stat.S_IMODE(s.st_mode)!=0o600):
            raise RuntimeError("archivo de arranque no comprobable")
        with os.fdopen(os.dup(fd),"rb") as f:b=f.read(65537)
        v=path.lstat()
        if len(b)!=s.st_size or (v.st_dev,v.st_ino)!=(s.st_dev,s.st_ino):raise RuntimeError("arranque cambió")
        return b,stat.S_IMODE(s.st_mode),(s.st_dev,s.st_ino)
    finally:os.close(fd)

class BootProtection:
    def __init__(self,home,original):
        self.home=Path(home).resolve(strict=True)
        self.termux=self.home/".termux";self.boot=self.termux/"boot"
        self.path=self.boot/NAME;self.backup=self.home/BACKUP
        if not isinstance(original,bytes) or hashlib.sha256(original).hexdigest()!=EXPECTED:raise RuntimeError("plantilla protegida no coincide")
        self.original=original;self.revised=guarded(original)
    def inspect(self):
        trusted_dir(self.home)
        if not os.path.lexists(self.termux):return ("absent",None,None)
        trusted_dir(self.termux)
        if not os.path.lexists(self.boot):return ("absent",None,None)
        trusted_dir(self.boot)
        names=os.listdir(self.boot)
        if not names:return ("absent",None,None)
        # Termux:Boot may execute every script. A previously unknown boot
        # hook can remove holds indirectly, so don't assume it is harmless.
        if names!=[NAME]:raise RuntimeError("hay otros scripts de arranque no comprobados")
        b,mode,identity=read_script(self.path)
        if not mode&stat.S_IXUSR:raise RuntimeError("modo de arranque no comprobable")
        if b==self.original:return ("legacy",mode,identity)
        if b==self.revised:
            self._verify_backup(mode)
            return ("guarded",mode,identity)
        raise RuntimeError("script de arranque distinto; se conservó")
    def _verify_backup(self,mode):
        trusted_dir(self.backup,private=True)
        if set(os.listdir(self.backup))!={"original.sh","manifest.json"}:raise RuntimeError("copia de arranque distinta")
        b,_,_=read_script(self.backup/"original.sh",private=True)
        m,_,_=read_script(self.backup/"manifest.json",private=True)
        if b!=self.original or json.loads(m)!={"sha256":EXPECTED,"mode":mode}:
            raise RuntimeError("respaldo de arranque no comprobable")
    def protect(self,expected,*,confirmed):
        # User confirmation must describe persistent boot change before
        # this function. Independent recheck handles time spent waiting.
        if confirmed is not True:raise RuntimeError("protección de arranque sin confirmación")
        now=self.inspect()
        if now!=expected:raise RuntimeError("arranque cambió mientras esperaba")
        phase,mode,identity=now
        if phase in {"absent","guarded"}:return phase
        if phase!="legacy":raise RuntimeError("arranque desconocido")
        if not os.path.lexists(self.backup):
            self.backup.mkdir(mode=0o700)
            sync_dir(self.home)
            # If interrupted here, partial backup is intentionally retained
            # and next run refuses; do not overwrite unknown data.
            write_new(self.backup/"original.sh",self.original)
            write_new(self.backup/"manifest.json",json.dumps({"sha256":EXPECTED,"mode":mode},sort_keys=True).encode())
        self._verify_backup(mode)
        # Use the parent directory, on the same filesystem but never a
        # path the Boot companion might enumerate/execute mid-write.
        fd,tmp=tempfile.mkstemp(prefix=".luna-guard-",dir=self.termux)
        try:
            with os.fdopen(fd,"wb") as f:
                f.write(self.revised);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
            # No external process is expected to edit the boot script
            # concurrently with the owner. Never overwrite unknown one.
            b,m,i=read_script(self.path)
            if (b,m,i)!=(self.original,mode,identity):raise RuntimeError("arranque cambió durante respaldo")
            if set(os.listdir(self.boot))!={NAME}:raise RuntimeError("arranque cambió durante preparación")
            os.replace(tmp,self.path);sync_dir(self.boot);sync_dir(self.termux)
        finally:
            if os.path.lexists(tmp):os.unlink(tmp)
        if self.inspect()[0]!="guarded":raise RuntimeError("protección de arranque no comprobada")
        return "guarded"
