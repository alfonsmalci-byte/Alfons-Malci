"""Private AF_UNIX HTTP for a known local child, no TCP fallback.
A private per-request directory plus SO_PEERCRED validation on the actual
connected stream happens BEFORE the HTTP header or message is written.
The same-UID threat is limited to different process IDs; a compromised UID
or compromised inference binary is outside this boundary.
"""
from pathlib import Path
import ctypes,http.client,json,os,secrets,signal,socket,stat,struct,tempfile

class LocalSocketError(ValueError):pass
MAX_BYTES=1024*1024

def private_dir(path):
    try:s=Path(path).lstat()
    except OSError as exc:raise LocalSocketError("Directorio local no comprobable.") from exc
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise LocalSocketError("Directorio local no privado.")
    return s

class Session:
    def __init__(self,parent):
        private_dir(parent)
        self.parent=Path(parent).resolve(strict=True)
        private_dir(self.parent)
    def __enter__(self):
        self.tmp=tempfile.TemporaryDirectory(prefix=".infer-",dir=self.parent)
        self.root=Path(self.tmp.name)
        try:
            private_dir(self.root)
            self.socket=self.root/"luna.sock"
            if len(os.fsencode(self.socket))>=104:raise LocalSocketError("Ruta de socket demasiado larga.")
            self.keyfile=self.root/"api_key"
            self.key=secrets.token_hex(32)
            fd=os.open(self.keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(fd,"w",encoding="ascii") as f:f.write(self.key+"\n");f.flush();os.fsync(f.fileno())
            return self
        except BaseException:
            self.tmp.cleanup();raise
    def __exit__(self,typ,value,tb):
        # Caller must have reaped its exclusively-owned child first.
        self.tmp.cleanup()

class LocalHTTP(http.client.HTTPConnection):
    def __init__(self,path,pid,timeout):
        if type(pid) is not int or pid<=0:raise LocalSocketError("Proceso local no comprobable.")
        super().__init__("localhost",timeout=timeout)
        self.path=Path(path)
        if not self.path.is_absolute() or self.path.suffix!=".sock":raise LocalSocketError("Ruta de socket local no comprobable.")
        self.pid=pid
    def connect(self):
        if self._tunnel_host is not None:raise LocalSocketError("No se permiten túneles.")
        if not hasattr(socket,"AF_UNIX") or not hasattr(socket,"SO_PEERCRED"):
            raise LocalSocketError("No puedo autenticar el proceso local.")
        parent=private_dir(self.path.parent)
        try:
            entry=self.path.lstat()
            if not stat.S_ISSOCK(entry.st_mode) or entry.st_uid!=os.getuid() or entry.st_nlink!=1:
                raise LocalSocketError("Socket local no comprobable.")
        except OSError as exc:raise LocalSocketError("Socket local no disponible.") from exc
        s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        try:
            s.settimeout(self.timeout)
            s.connect(os.fspath(self.path))
            raw=s.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,struct.calcsize("3i"))
            actual_pid,uid,_=struct.unpack("3i",raw)
            if actual_pid!=self.pid or uid!=os.getuid():
                raise LocalSocketError("El proceso conectado no es el que inicié.")
            now=private_dir(self.path.parent)
            current=self.path.lstat()
            if (now.st_dev,now.st_ino)!=(parent.st_dev,parent.st_ino) or (current.st_dev,current.st_ino)!=(entry.st_dev,entry.st_ino):
                raise LocalSocketError("La ruta local cambió.")
            self.sock=s
        except (OSError,ValueError,struct.error):
            s.close();raise
        except BaseException:
            s.close();raise

def request(path,pid,key,route,body=None,timeout=5):
    if route not in ("/v1/models","/v1/chat/completions") or (route=="/v1/models")!=(body is None):
        raise LocalSocketError("Ruta local no permitida.")
    if not isinstance(key,str) or len(key)!=64 or any(c not in "0123456789abcdef" for c in key):
        raise LocalSocketError("Clave de sesión local no comprobable.")
    conn=LocalHTTP(path,pid,timeout)
    try:
        # Force the exact connection check first. No HTTP, auth or message
        # bytes are sent to an unverified peer, including during readiness.
        conn.connect()
        conn.request("GET" if body is None else "POST",route,
                     body=None if body is None else json.dumps(body,ensure_ascii=False,allow_nan=False).encode(),
                     headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","Connection":"close"})
        r=conn.getresponse()
        if r.status!=200:raise LocalSocketError("El motor local no confirmó la solicitud.")
        data=r.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:raise LocalSocketError("Respuesta local demasiado grande.")
        obj=json.loads(data)
        if not isinstance(obj,dict):raise LocalSocketError("Formato local inválido.")
        return obj
    except (OSError,http.client.HTTPException,ValueError,UnicodeError,RecursionError) as exc:
        if isinstance(exc,LocalSocketError):raise
        raise LocalSocketError("No confirmé respuesta del proceso local.") from None
    finally:conn.close()

def arm_parent_death(expected_parent):
    """Call in child before exec, not via a threaded preexec_fn."""
    if type(expected_parent) is not int or expected_parent<=1 or os.getppid()!=expected_parent:
        raise LocalSocketError("El proceso propietario cambió.")
    try:
        fn=ctypes.CDLL(None,use_errno=True).prctl
        fn.argtypes=(ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong)
        fn.restype=ctypes.c_int
        if fn(1,signal.SIGTERM,0,0,0)!=0 or os.getppid()!=expected_parent:
            raise LocalSocketError("No confirmé el cierre al perder al propietario.")
    except (AttributeError,OSError) as exc:raise LocalSocketError("No confirmé el cierre al perder al propietario.") from exc
