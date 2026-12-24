"""QA of private, opt-in vision asset provisioning for the manual installer.

No auto-run, package manager, credential, provider, or image input.
Only official public static assets with pinned sizes and SHA-256. Do not
redistribute upstream model/runtime. The compiled worker is from our own QA.
An existing asset directory, including unknown or partial contents, is never
replaced. This helper is not a release or evidence of Termux compatibility.
"""
from __future__ import annotations
import base64,ctypes,errno,hashlib,os,shutil,stat,tempfile,time,urllib.request,urllib.parse,zipfile
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Pin:
    url:str
    size:int
    sha:str
HF="https://huggingface.co/onnxmodelzoo/ssd_mobilenet_v1_12-int8/"
REV="929618539097dbeb779c13aed75dfe346d016d48"
ORT="https://repo.maven.apache.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/1.32.0/onnxruntime-android-1.32.0.aar"
NOTICE="https://raw.githubusercontent.com/microsoft/onnxruntime/v1.32.0/"
MODEL=Pin(HF+"resolve/"+REV+"/ssd_mobilenet_v1_12-int8.onnx",9540809,"2b79e6a7fb1ec6a33f332b9b10d82d9de4b7b49dcd26b5946921bb356895c954")
AAR=Pin(ORT,59335382,"8e8dbb412ed4939675a157702f0c1e3621b436a645af7f7244536ac20bfad628")
CARD=Pin(HF+"raw/"+REV+"/README.md",8754,"fd81ba48b2097be6d0db909fb958e1fcabc58bee5f7fff02981a2c17c622e730")
LICENSE=Pin(NOTICE+"LICENSE",1073,"2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c")
THIRDPARTY=Pin(NOTICE+"ThirdPartyNotices.txt",334795,"d8696258afcf9df7827a5e01d6b6d55ee9b461b4e82020f5f48242deb9cc2270")
RUNTIME=Pin("",36307784,"cdb41e8b7d0e3cb5e000c705e9904979c3b11de6e4614d2e4398e04ae8dcb1bb")
WORKER=Pin("",13280,"e37c1e0e08dba0a1b0507ce0c49e87fd4f77368b595b64b9d515d0e2e2336e29")
PINNED={"model.onnx":MODEL,"objeto_worker":WORKER,"libonnxruntime.so":RUNTIME,
        "MODEL-CARD.md":CARD,"ONNXRUNTIME-LICENSE.txt":LICENSE,"ONNXRUNTIME-THIRDPARTY.txt":THIRDPARTY}
ALLOWED={"huggingface.co","us.aws.cdn.hf.co","eu.aws.cdn.hf.co","cas-bridge.xethub.hf.co",
         "repo.maven.apache.org","raw.githubusercontent.com"}
MIN_DISK=160*1024*1024
TARGET=".luna_vision_local"

def trusted(url):
    p=urllib.parse.urlsplit(url)
    return p.scheme=="https" and p.hostname in ALLOWED and p.port in (None,443) and p.username is None and p.password is None

class Redirect(urllib.request.HTTPRedirectHandler):
    max_redirections=5
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not trusted(newurl):raise ValueError("unexpected public download redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def transfer(stream,dest,pin,mode=0o600,deadline=None):
    h=hashlib.sha256();n=0
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as out:
        while True:
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            chunk=stream.read(min(65536,pin.size+1-n))
            if not chunk: break
            n+=len(chunk)
            if n>pin.size:raise ValueError("asset size exceeded")
            h.update(chunk);out.write(chunk)
        if n!=pin.size or h.hexdigest()!=pin.sha:raise ValueError("asset integrity mismatch")
        os.fchmod(out.fileno(),mode)
        out.flush();os.fsync(out.fileno())

def download(pin,dest):
    if not trusted(pin.url):raise ValueError("unexpected public download URL")
    opener=urllib.request.build_opener(Redirect())
    started=time.monotonic()
    with opener.open(urllib.request.Request(pin.url,headers={"Accept-Encoding":"identity","User-Agent":"Luna-static-assets-QA/1"}),timeout=20) as r:
        if r.status!=200 or not trusted(r.geturl()):raise ValueError("unexpected public response")
        if r.headers.get("Content-Encoding","identity").lower()!="identity":raise ValueError("unexpected response encoding")
        length=r.headers.get("Content-Length")
        if length is not None and (not length.isdecimal() or int(length)!=pin.size):raise ValueError("unexpected public content size")
        transfer(r,dest,pin,deadline=started+180)

def verified(path,pin,mode):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,"rb") as f:
            s=os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=mode or s.st_size!=pin.size:return False
            h=hashlib.sha256();n=0
            while True:
                chunk=f.read(min(65536,pin.size+1-n))
                if not chunk:break
                n+=len(chunk)
                if n>pin.size:return False
                h.update(chunk)
            return n==pin.size and h.hexdigest()==pin.sha
    except OSError:return False

def verify_directory(path):
    try:
        s=path.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:return False
        return all(verified(path/name,pin,0o700 if name=="objeto_worker" else 0o600) for name,pin in PINNED.items())
    except OSError:return False

def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def publish_no_replace(src,dest):
    # Linux/Android bionic renameat2, API >=30. No unsafe fallback if absent.
    # Atomic publication cannot erase even an empty pre-existing directory.
    libc=ctypes.CDLL(None,use_errno=True)
    try:fn=libc.renameat2
    except AttributeError as ex:raise RuntimeError("no atomic no-replace support") from ex
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(src),-100,os.fsencode(dest),1)!=0:
        n=ctypes.get_errno()
        raise OSError(n,os.strerror(n))

def provision(root,worker,*,fetch=download):
    """Call only from an explicitly executed, trusted manual installer.
    QA passes synthetic root and bytes of pinned worker. No code execution.
    If assets exist but differ, preserve every byte and report the blocker.
    """
    import io
    root=Path(root)
    if root.is_symlink() or not root.is_dir() or root.stat().st_uid!=os.getuid():raise ValueError("existing trusted Luna directory required")
    root=root.resolve(strict=True)
    dst=root/TARGET
    if os.path.lexists(dst):
        return "already_verified" if verify_directory(dst) else "existing_assets_preserved"
    if not isinstance(worker,bytes) or len(worker)!=WORKER.size or hashlib.sha256(worker).hexdigest()!=WORKER.sha:raise ValueError("worker integrity mismatch")
    if shutil.disk_usage(root).free<MIN_DISK:raise RuntimeError("insufficient free storage")
    stage=Path(tempfile.mkdtemp(prefix=".luna-vision-stage-",dir=root))
    try:
        transfer(io.BytesIO(worker),stage/"objeto_worker",WORKER,0o700)
        for name,pin in (("model.onnx",MODEL),("ort.aar",AAR),("MODEL-CARD.md",CARD),
                         ("ONNXRUNTIME-LICENSE.txt",LICENSE),("ONNXRUNTIME-THIRDPARTY.txt",THIRDPARTY)):
            fetch(pin,stage/name)
            if not verified(stage/name,pin,0o600):raise ValueError("staged public file integrity mismatch")
        with zipfile.ZipFile(stage/"ort.aar") as z:
            name="jni/arm64-v8a/libonnxruntime.so"
            entries=[x for x in z.infolist() if x.filename==name]
            if len(entries)!=1 or entries[0].file_size!=RUNTIME.size or not stat.S_ISREG((entries[0].external_attr>>16) or stat.S_IFREG):
                # Maven zip may omit POSIX attributes; only the exact pinned
                # archive and one named regular entry are ever accepted.
                raise ValueError("unexpected native runtime entry")
            with z.open(entries[0]) as source:transfer(source,stage/"libonnxruntime.so",RUNTIME)
        (stage/"ort.aar").unlink()  # only our own new, verified staging file
        if not verify_directory(stage):raise ValueError("incomplete staged assets")
        sync_dir(stage)
        try:publish_no_replace(stage,dst)
        except FileExistsError:return "existing_assets_preserved"
        sync_dir(root)
        if not verify_directory(dst):raise ValueError("published assets require review")
        return "prepared_verified"
    finally:
        if stage.exists():shutil.rmtree(stage)
