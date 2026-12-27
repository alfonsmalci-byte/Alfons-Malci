"""Differential synthetic decoder boundary only; no release or product delta."""
import hashlib, json, os, re, subprocess, sys, threading, time
from pathlib import Path
assert os.getuid() >= 10000 and sys.version_info[:3]==(3,14,11)
stage=Path(sys.argv[1])
p=stage/"luna_ocr_exif_held.py"
assert hashlib.sha256(p.read_bytes()).hexdigest()=="ebd9d219ef8254f035b80173dbd1a398392f145c01c22edf39ff8fc3c48a85d8"
sys.path.insert(0,str(stage))
import luna_ocr_exif_held as e
base=e._CHILDCODE
assert hashlib.sha256(base.encode()).hexdigest()=="30539c1d1ca117c83aa2dde4abd9412e7135186c0178ec5394b022ef6a07b453"
assert "resource.RLIMIT_AS,(256*1024*1024,256*1024*1024)" in base and "resource.RLIMIT_CPU,(2,2)" in base
prefix=Path(os.environ["PREFIX"]).resolve()
library=e._library(prefix/"bin/tesseract")
assert library and library.parent==prefix/"lib"
env={"PATH":"/usr/bin:/bin:/system/bin","LANG":"C.UTF-8",
     "LD_LIBRARY_PATH":str(library.parent),"OMP_THREAD_LIMIT":"1","OMP_NUM_THREADS":"1"}
def mark(s,needle,label):
    assert s.count(needle)==1,needle
    # Fixed marker; no data, path, input content or error strings.
    return s.replace(needle,"os.write(2,b'MARK_"+label+"\\n')\n"+needle,1)
diagnostic=base.replace("import ctypes as c,resource,sys","import ctypes as c,resource,sys,os",1)
for needle,label in [
    ("resource.setrlimit(resource.RLIMIT_CORE", "PRE_LIMIT"),
    ("resource.setrlimit(resource.RLIMIT_AS", "CPU_LIMIT_OK"),
    ("path,orient,w,h=sys.argv", "AS_LIMIT_OK"),
    ("raw=sys.stdin.buffer.read", "PRE_READ"),
    ("lib=c.CDLL(path)", "READ_OK"),
    ("P=c.c_void_p", "CDLL_OK"),
    ("buf=c.create_string_buffer", "ABI_OK"),
]:
    diagnostic=mark(diagnostic,needle,label)
# First phase never decodes an image. Stop after the ABI resolutions.
stop="buf=c.create_string_buffer"
pre=diagnostic[:diagnostic.index(stop)]+"raise SystemExit(0)\n"
print("EXIF_DIFF_BASE",hashlib.sha256(base.encode()).hexdigest(),"UID",os.getuid(),"LIB",library.name,flush=True)
def run(case,code,data,plan):
    r,w=os.pipe();capture=bytearray();total=[0]
    def drain():
        try:
            while True:
                b=os.read(r,4096)
                if not b:break
                total[0]+=len(b)
                if len(capture)<8192:capture.extend(b[:8192-len(capture)])
        finally:os.close(r)
    t=threading.Thread(target=drain,daemon=True);t.start()
    start=time.monotonic()
    child=subprocess.Popen([sys.executable,"-I","-B","-c",code,str(library),*map(str,plan)],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=w,env=env)
    os.close(w)
    print("EXIF_DIFF_PID",case,child.pid,flush=True)
    timeout=False
    try:out,_=child.communicate(input=data,timeout=4)
    except subprocess.TimeoutExpired:
        timeout=True;child.kill();out,_=child.communicate(timeout=1)
    t.join(timeout=1);assert not t.is_alive()
    markers=re.findall(rb"(?m)^MARK_([A-Z_]+)$",capture)
    result={"case":case,"pid":child.pid,"rc":child.returncode,"timeout":timeout,
      "elapsed_ms":round((time.monotonic()-start)*1000),"stdout_bytes":len(out),"stderr_bytes":total[0],
      "markers":[m.decode("ascii") for m in markers],
      "as_bytes":256*1024*1024,"cpu_s":2,"timeout_s":4,
      "child_sha256":hashlib.sha256(code.encode()).hexdigest()}
    print("EXIF_DIFF_BOUNDARY",json.dumps(result,sort_keys=True),flush=True)
    return result,out
first,_=run("ABI",pre,b"synthetic",(2,1,1))
if first["rc"]==0 and first["markers"]==["PRE_LIMIT","CPU_LIMIT_OK","AS_LIMIT_OK","PRE_READ","READ_OK","CDLL_OK","ABI_OK"]:
    # Only now decode a verified, synthetic input, with fixed markers around
    # each native decoder boundary. No further attempts on failure.
    q=stage/"2.jpg";data=q.read_bytes()
    assert hashlib.sha256(data).hexdigest()=="cb1e080e357a0e25a3592def8901f5bfbe973585043e5d150eeec5b9fb4f18ce"
    plan=e._plan(data);assert plan==(2,640,210)
    diagnostic=diagnostic.replace("buf=c.create_string_buffer(raw);pix=read(buf,len(raw))",
      "buf=c.create_string_buffer(raw)\nos.write(2,b'MARK_BUFFER_OK\\n')\npix=read(buf,len(raw))\nos.write(2,b'MARK_PIXREAD_RETURN\\n')",1)
    diagnostic=diagnostic.replace(" if orient in (2,5): swap(lr(None,pix))",
      " if orient in (2,5):\n  os.write(2,b'MARK_PRE_FLIP\\n')\n  swap(lr(None,pix))\n  os.write(2,b'MARK_FLIP_OK\\n')",1)
    diagnostic=diagnostic.replace(" sys.stdout.buffer.write(c.string_at(out,size.value))",
      " os.write(2,b'MARK_PNG_OK\\n')\n sys.stdout.buffer.write(c.string_at(out,size.value))\n os.write(2,b'MARK_STDOUT_OK\\n')",1)
    second,out=run("DECODE",diagnostic,data,plan)
    print("EXIF_DIFF_PNG",second["rc"]==0 and out.startswith(b"\x89PNG\r\n\x1a\n") and len(out)<=5*1024*1024,flush=True)
else:
    print("EXIF_DIFF_NO_IMAGE_DECODER_INVOKED",flush=True)
assert hashlib.sha256(p.read_bytes()).hexdigest()=="ebd9d219ef8254f035b80173dbd1a398392f145c01c22edf39ff8fc3c48a85d8"
print("EXIF_DIFF_NO_PRODUCT_DELTA_NO_MANUAL_NO_RELEASE",flush=True)
