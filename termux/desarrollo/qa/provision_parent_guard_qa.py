"""QA of private, opt-in vision asset provisioning for the manual installer.

No auto-run, package manager, credential, provider, or image input.
Only official public static assets with pinned sizes and SHA-256. Do not
redistribute upstream model/runtime. The compiled worker is from our own QA.
An existing asset directory, including unknown or partial contents, is never
replaced. This helper is not a release or evidence of Termux compatibility.
"""
from __future__ import annotations
import base64,ctypes,errno,hashlib,os,shutil,signal,stat,subprocess,sys,tempfile,time,urllib.request,urllib.parse,zipfile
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
DOWNLOAD_PINS={"model.onnx":MODEL,"ort.aar":AAR,"MODEL-CARD.md":CARD,
               "ONNXRUNTIME-LICENSE.txt":LICENSE,"ONNXRUNTIME-THIRDPARTY.txt":THIRDPARTY}
DOWNLOAD_LIMIT=180
KILL_GRACE=2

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
        # read(n) may wait for n bytes despite a socket idle timeout;
        # use read1 for HTTP, check deadline before AND after each read.
        read=stream.read if deadline is None else getattr(stream,"read1",None)
        if not callable(read):raise ValueError("deadline requires read1")
        while True:
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            chunk=read(min(65536,pin.size+1-n))
            if deadline is not None and time.monotonic()>deadline:raise TimeoutError("public download timed out")
            if not chunk: break
            n+=len(chunk)
            if n>pin.size:raise ValueError("asset size exceeded")
            h.update(chunk);out.write(chunk)
        if n!=pin.size or h.hexdigest()!=pin.sha:raise ValueError("asset integrity mismatch")
        os.fchmod(out.fileno(),mode)
        out.flush();os.fsync(out.fileno())

def _download_child(pin,dest):
    if not trusted(pin.url):raise ValueError("unexpected public download URL")
    opener=urllib.request.build_opener(Redirect())
    started=time.monotonic()
    with opener.open(urllib.request.Request(pin.url,headers={"Accept-Encoding":"identity","User-Agent":"Luna-static-assets-QA/1"}),timeout=20) as r:
        if r.status!=200 or not trusted(r.geturl()):raise ValueError("unexpected public response")
        if r.headers.get("Content-Encoding","identity").lower()!="identity":raise ValueError("unexpected response encoding")
        length=r.headers.get("Content-Length")
        if length is not None and (not length.isdecimal() or int(length)!=pin.size):raise ValueError("unexpected public content size")
        transfer(r,dest,pin,deadline=started+DOWNLOAD_LIMIT)

def guarded_process(argv,*,cwd,env,seconds=DOWNLOAD_LIMIT):
    # The parent wall clock covers connection establishment, DNS, HTTP
    # headers, redirects, reads and fsync. Timeout kills only our own child
    # session; never a system process. If kernel I/O is uninterruptible there
    # is still no publication; the cleanup grace is bounded.
    start=time.monotonic()
    child=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                           start_new_session=True)
    try:
        remaining=max(0,seconds-(time.monotonic()-start))
        try:rc=child.wait(timeout=remaining)
        except subprocess.TimeoutExpired as e:raise TimeoutError("public download exceeded supervised deadline") from e
        if rc!=0:raise ValueError("public download did not verify")
    finally:
        if child.poll() is None:
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            try:child.wait(timeout=KILL_GRACE)
            except subprocess.TimeoutExpired:raise TimeoutError("download killed; isolated staging not publishable") from None

def _stage_path(dest):
    dest=Path(dest)
    parent=dest.parent
    if not parent.is_absolute() or parent.resolve(strict=True)!=parent or not parent.name.startswith(".luna-vision-stage-"):
        raise ValueError("unexpected private staging directory")
    s=parent.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:
        raise ValueError("unexpected staging owner or mode")
    if os.path.lexists(dest) or dest.name not in DOWNLOAD_PINS:raise ValueError("unexpected staging file")
    return dest

def bind_parent(expected):
    # The helper is deliberately single-threaded. On Linux/Android
    # PR_SET_PDEATHSIG is tied to the creating parent thread. Check
    # before and after the syscall to close the startup race.
    if type(expected) is not int or expected<=1 or os.getppid()!=expected:
        raise RuntimeError("download parent changed")
    libc=ctypes.CDLL(None,use_errno=True)
    fn=libc.prctl
    fn.argtypes=(ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong)
    fn.restype=ctypes.c_int
    if fn(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=expected:
        raise RuntimeError("download parent could not be bound")

def download(pin,dest):
    import threading
    if threading.current_thread() is not threading.main_thread() or threading.active_count()!=1:
        raise RuntimeError("download requires single-threaded installer")
    dest=_stage_path(dest)
    if DOWNLOAD_PINS[dest.name]!=pin:raise ValueError("unexpected pinned download")
    # Only network/CA and locale configuration, no API credentials or
    # user history are inherited. HTTPS proxy config is used by urllib
    # when needed; no URL/user info is printed.
    allowed={"PATH","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR","HTTP_PROXY","HTTPS_PROXY","NO_PROXY",
             "http_proxy","https_proxy","no_proxy"}
    env={k:os.environ[k] for k in allowed if k in os.environ}
    env.update(HOME=str(dest.parent),TMPDIR=str(dest.parent),PYTHONDONTWRITEBYTECODE="1")
    guarded_process([sys.executable,"-I",str(Path(__file__).resolve()),"--internal-download",str(dest),str(os.getpid())],
                    cwd=dest.parent,env=env)
    if not verified(dest,pin,0o600):raise ValueError("download failed final integrity")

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

def cleanup_stage(stage,identity):
    # Never remove a replacement path or a directory with unrecognized
    # entries. This only removes exact temporary files created by this
    # run. A killed parent leaves a private stage for later review;
    # next invocation does not guess whether an old stage belongs to it.
    try:
        fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    except OSError:return False
    try:
        s=os.fstat(fd)
        if (s.st_dev,s.st_ino)!=identity or s.st_uid!=os.getuid() or stat.S_IMODE(s.st_mode)!=0o700:return False
        names=os.listdir(fd)
        if any(n not in set(PINNED)|{"ort.aar"} for n in names):return False
        for n in names:
            st=os.stat(n,dir_fd=fd,follow_symlinks=False)
            if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:return False
        for n in names:os.unlink(n,dir_fd=fd)
        s=stage.lstat()
        if (s.st_dev,s.st_ino)!=identity:return False
        os.rmdir(stage)
        return True
    except OSError:return False
    finally:os.close(fd)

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
    stat_stage=stage.lstat();identity=(stat_stage.st_dev,stat_stage.st_ino)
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
        cleanup_stage(stage,identity)

if __name__=="__main__":
    # No public installer entry. The guarded parent invokes this fixed
    # internal child for a known pin, only in its private staging directory.
    if len(sys.argv)!=4 or sys.argv[1]!="--internal-download" or not sys.argv[3].isascii() or not sys.argv[3].isdecimal():raise SystemExit(2)
    try:
        bind_parent(int(sys.argv[3]))
        target=_stage_path(Path(sys.argv[2]))
        _download_child(DOWNLOAD_PINS[target.name],target)
    except Exception:raise SystemExit(1) from None
