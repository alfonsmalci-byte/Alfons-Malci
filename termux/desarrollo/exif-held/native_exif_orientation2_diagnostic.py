"""Only synthetic orientation2 diagnostic, exact unchanged decoder child/limits.
Bounded stderr reader; output categories and counts only, never raw metadata.
"""
import hashlib,json,os,signal,subprocess,sys,threading,time
from pathlib import Path
stage=Path(sys.argv[1]);root=stage/"source";fixtures=stage/"fixtures"
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((stage/"held-map.json").read_bytes());expected={**m["new"]["product"],**m["new"]["test_fixture"]}
actual=lambda:{p.name:h(p) for p in root.glob("*.py")}
assert len(expected)==205 and actual()==expected and os.getuid()>=10000
assert h(root/"luna_ocr_exif.py")=="ebd9d219ef8254f035b80173dbd1a398392f145c01c22edf39ff8fc3c48a85d8"
fi=json.loads((fixtures/"fixture.json").read_bytes());data=(fixtures/"2.jpg").read_bytes()
assert h(fixtures/"2.jpg")==fi["sha256"]["2.jpg"]
sys.path.insert(0,str(root))
import luna_ocr as o
import luna_ocr_exif as e
binary=o.shutil.which("tesseract");assert binary
library=e._library(binary);assert library is not None
prefix=Path(os.environ["PREFIX"]).resolve();assert library.parent==prefix/"lib" and Path(binary).resolve().parent==prefix/"bin"
plan=e._plan(data);assert plan==(2,640,210)
o.exigir_ram(512,"OCR")
assert "resource.RLIMIT_AS,(256*1024*1024,256*1024*1024)" in e._CHILDCODE
assert "resource.RLIMIT_CPU,(2,2)" in e._CHILDCODE
env={"PATH":"/usr/bin:/bin:/system/bin","LANG":"C.UTF-8",
     "LD_LIBRARY_PATH":str(library.parent),"OMP_THREAD_LIMIT":"1","OMP_NUM_THREADS":"1"}
args=[sys.executable,"-I","-B","-c",e._CHILDCODE,str(library),*map(str,plan)]
print("EXIF_DIAG_EXACT_CHILD_AND_INPUT",hashlib.sha256(e._CHILDCODE.encode()).hexdigest(),h(fixtures/"2.jpg"),len(data),os.getuid(),sys.version_info[:3],library.name,flush=True)
rd,wr=os.pipe();capture=bytearray();total=[0]
def drain():
 try:
  while True:
   b=os.read(rd,4096)
   if not b:break
   total[0]+=len(b)
   if len(capture)<8192:capture.extend(b[:8192-len(capture)])
 finally:os.close(rd)
thread=threading.Thread(target=drain,daemon=True);thread.start()
started=time.monotonic();timed_out=False;rc=None;out=b"";launch_errno=None
try:
 child=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=wr,env=env)
except OSError as ex:
 launch_errno=ex.errno;os.close(wr);thread.join(timeout=1)
else:
 os.close(wr)
 try:out,_=child.communicate(input=data,timeout=4)
 except subprocess.TimeoutExpired:
  timed_out=True;child.kill();out,_=child.communicate(timeout=1)
 rc=child.returncode
 thread.join(timeout=1)
assert not thread.is_alive()
msg=bytes(capture).lower()
categories=[]
for label,patterns in {
 "SCUDO":(b"scudo error",b"scudo fatal",b"scudo:"),
 "ALLOCATOR":(b"internal map failure",b"cannot allocate memory",b"out of memory",b"memoryerror",b"failed to allocate"),
 "LINKER":(b"cannot link executable",b"dlopen failed",b"library not found",b"cannot locate symbol",b"undefined symbol"),
 "PYTHON_RUNTIME":(b"modulenotfounderror",b"importerror",b"failed to initialize python",b"fatal python error"),
 "RESOURCE_LIMIT":(b"setrlimit",b"resource limit",b"cpu time limit",b"rlimit"),
 "JPEG_DECODER":(b"pixreadmem",b"jpeg",b"leptonica"),
}.items():
 if any(p in msg for p in patterns):categories.append(label)
if not categories:categories.append("UNCLASSIFIED_OR_EMPTY")
out_png=out.startswith(b"\x89PNG\r\n\x1a\n") and len(out)<=5*1024*1024
print("EXIF_DIAG_ORIENTATION2_RESULT",json.dumps({"rc":rc,"signal":(-rc if isinstance(rc,int) and rc<0 else None),"launch_errno":launch_errno,"timeout":timed_out,"elapsed_ms":round((time.monotonic()-started)*1000),"stderr_total_bytes":total[0],"stderr_captured_bytes":len(capture),"stderr_categories":categories,"stdout_bytes":len(out),"stdout_png":out_png},sort_keys=True),flush=True)
assert actual()==expected and h(fixtures/"2.jpg")==fi["sha256"]["2.jpg"]
print("EXIF_DIAG_UNCHANGED_SOURCE_AND_RESOURCE_LIMITS_NO_MANUAL_NO_RELEASE",flush=True)
