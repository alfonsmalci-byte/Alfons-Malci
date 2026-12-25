"""Optional local object detection candidate; NOT production-ready.
Caller supplies bytes of an authorized received attachment, never a path from
chat. Assets and digests must come from the trusted installer, not the user or
a remote response. No installer/dependency downloads or provider calls here.
"""
from __future__ import annotations
import hashlib, io, json, math, os, re, signal, stat, subprocess, threading, time
from dataclasses import dataclass
from pathlib import Path

MODEL_SHA="2b79e6a7fb1ec6a33f332b9b10d82d9de4b7b49dcd26b5946921bb356895c954"
MODEL_SIZE=9540809
MAX_IMAGE_BYTES=8*1024*1024
MAX_PIXELS=12_000_000
MIN_AVAILABLE_KIB=512*1024
MAX_CHILD_RSS_KIB=384*1024
TIMEOUT_SECONDS=18
LABELS={
    1:"persona",2:"bicicleta",3:"coche",4:"motocicleta",5:"avión",6:"autobús",
    7:"tren",8:"camión",9:"barco",10:"semáforo",11:"boca de incendios",
    13:"señal de stop",14:"parquímetro",15:"banco",16:"pájaro",17:"gato",
    18:"perro",19:"caballo",20:"oveja",21:"vaca",22:"elefante",23:"oso",
    24:"cebra",25:"jirafa",27:"mochila",28:"paraguas",31:"bolso",
    32:"corbata",33:"maleta",34:"frisbi",35:"esquís",36:"tabla de snowboard",
    37:"pelota",38:"cometa",39:"bate de béisbol",40:"guante de béisbol",
    41:"monopatín",42:"tabla de surf",43:"raqueta de tenis",44:"botella",
    46:"copa",47:"taza",48:"tenedor",49:"cuchillo",50:"cuchara",51:"cuenco",
    52:"plátano",53:"manzana",54:"sándwich",55:"naranja",56:"brócoli",
    57:"zanahoria",58:"perrito caliente",59:"pizza",60:"dónut",61:"tarta",
    62:"silla",63:"sofá",64:"planta en maceta",65:"cama",67:"mesa",
    70:"inodoro",72:"televisor",73:"portátil",74:"ratón",75:"mando a distancia",
    76:"teclado",77:"teléfono móvil",78:"microondas",79:"horno",80:"tostadora",
    81:"fregadero",82:"frigorífico",84:"libro",85:"reloj",86:"jarrón",
    87:"tijeras",88:"osito de peluche",89:"secador de pelo",90:"cepillo de dientes"
}
_lock=threading.Lock()
@dataclass(frozen=True)
class Assets:
    directory: Path
    worker_sha: str
    runtime_sha: str
    runtime_name: str="libonnxruntime.so"
@dataclass(frozen=True)
class Result:
    state: str
    labels: tuple[str,...]=()
    def mensaje(self)->str:
        if self.state=="detected":
            return "Posibles objetos detectados localmente: "+", ".join(self.labels)+". Es una detección limitada, no una descripción completa de la foto."
        if self.state=="none":
            return "He recibido la foto, pero no identifico objetos con suficiente seguridad."
        if self.state=="invalid":
            return "No he podido leer esta imagen de forma segura."
        if self.state=="busy":
            return "El detector local está ocupado. No he analizado esta foto."
        return "He recibido la foto, pero el detector local no está disponible o no hay recursos suficientes."

def _available():
    try:
        # Only the public system memory statistic, never other process details.
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    except (OSError,ValueError,IndexError):
        pass
    return 0

def _pinned(path:Path, digest:str, size_max:int, size_exact:int|None=None):
    if not re.fullmatch(r"[a-f0-9]{64}",digest):
        return False
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o022 or not 0<s.st_size<=size_max:
                return False
            if size_exact is not None and s.st_size!=size_exact:
                return False
            h=hashlib.sha256()
            for chunk in iter(lambda:f.read(65536),b""):
                h.update(chunk)
            return h.hexdigest()==digest
    except (OSError,ValueError):
        return False

def _validated(assets:Assets):
    root=assets.directory
    try:
        if not root.is_absolute() or root.resolve()!=root:
            return False
        s=root.stat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
            return False
    except OSError:
        return False
    if assets.runtime_name not in ("libonnxruntime.so","libonnxruntime.so.1"):
        return False
    return (_pinned(root/"model.onnx",MODEL_SHA,MODEL_SIZE,MODEL_SIZE)
            and _pinned(root/"objeto_worker",assets.worker_sha,2*1024*1024)
            and os.access(root/"objeto_worker",os.X_OK)
            and _pinned(root/assets.runtime_name,assets.runtime_sha,64*1024*1024))

def _read_image(data:bytes):
    from PIL import Image,ImageOps
    with Image.open(io.BytesIO(data),formats=["JPEG","PNG","WEBP"]) as img:
        if getattr(img,"n_frames",1)!=1 or not 0<img.width*img.height<=MAX_PIXELS:
            raise ValueError("image bounds")
        if img.format=="JPEG": img.draft("RGB",(640,640))
        safe=ImageOps.exif_transpose(img)
        safe.thumbnail((640,640))
        safe=safe.convert("RGB")
        return safe.width,safe.height,safe.tobytes()

def _stop(p):
    try:
        if p.poll() is None: os.killpg(p.pid,signal.SIGKILL)
    except OSError:
        try:p.kill()
        except OSError:pass

def _monitor(p,done,unsafe):
    misses=0
    while not done.wait(.05):
        if p.poll() is not None: return
        try:
            lines=Path(f"/proc/{p.pid}/status").read_text().splitlines()
            rss=next(int(s.split()[1]) for s in lines if s.startswith("VmRSS:"))
            misses=0
            if not 0<=rss<=MAX_CHILD_RSS_KIB:
                unsafe.set();_stop(p);return
        except (OSError,ValueError,IndexError,StopIteration):
            # /proc status may be transient during exec/exit; do not falsely
            # label successful completion a resource failure on one miss.
            if p.poll() is not None or done.is_set():return
            misses+=1
            if misses>=3:
                unsafe.set();_stop(p);return

def _parse(out:bytes):
    if not out or len(out)>8192: return Result("unavailable")
    parsed=json.loads(out)
    if type(parsed) is not dict or set(parsed)!={"possible_objects"}: return Result("unavailable")
    objs=parsed["possible_objects"]
    if type(objs) is not list or len(objs)>len(LABELS): return Result("unavailable")
    labels={}
    for o in objs:
        if type(o) is not dict or set(o)!={"class_id","score"}: return Result("unavailable")
        cid,score=o["class_id"],o["score"]
        if type(cid) is not int or cid not in LABELS or cid in labels or type(score) not in (int,float) or not math.isfinite(score) or not .85<=score<=1:
            return Result("unavailable")
        labels[cid]=float(score)
    return Result("detected",tuple(LABELS[c] for c in sorted(labels,key=labels.get,reverse=True)[:5])) if labels else Result("none")

def detectar(data:bytes,assets:Assets):
    if type(data) is not bytes or not 0<len(data)<=MAX_IMAGE_BYTES:
        return Result("invalid")
    if not _lock.acquire(blocking=False):return Result("busy")
    try:
        if _available()<MIN_AVAILABLE_KIB or not _validated(assets):return Result("unavailable")
        try:w,h,rgb=_read_image(data)
        except ImportError:return Result("unavailable")
        except Exception:return Result("invalid")
        if _available()<MIN_AVAILABLE_KIB or not 0<w<=640 or not 0<h<=640 or len(rgb)!=w*h*3:
            return Result("unavailable")
        root=assets.directory
        try:
            p=subprocess.Popen([str(root/"objeto_worker"),str(root/"model.onnx"),str(w),str(h)],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                env={"PATH":"/system/bin:/usr/bin:/bin","HOME":str(root),"LD_LIBRARY_PATH":str(root)},
                cwd=root,start_new_session=True)
        except OSError:return Result("unavailable")
        done=threading.Event();unsafe=threading.Event()
        mon=threading.Thread(target=_monitor,args=(p,done,unsafe),daemon=True);mon.start()
        try:
            out,_=p.communicate(rgb,timeout=TIMEOUT_SECONDS)
        except (OSError,subprocess.TimeoutExpired):
            _stop(p)
            try:p.communicate(timeout=3)
            except (OSError,subprocess.TimeoutExpired):pass
            return Result("unavailable")
        finally:
            done.set();mon.join(timeout=.25)
        if p.returncode!=0 or unsafe.is_set():return Result("unavailable")
        try:return _parse(out)
        except (ValueError,TypeError,OverflowError):return Result("unavailable")
    finally:
        _lock.release()
