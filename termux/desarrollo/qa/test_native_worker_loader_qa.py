"""QA only: isolated actual signed Termux interpreter startup diagnostic."""
import os,stat,subprocess,sys,tempfile
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode
assert Path("/system/bin/getprop").is_file() and os.getuid()>=10000
assert os.environ.get("LUNA_QA_NATIVE_NO_EGRESS")=="1"
python=Path(sys.executable).resolve(strict=True)
prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
lib=prefix/"lib"
assert python.parent.parent==prefix and lib.resolve(strict=True)==lib
for p in (prefix,python,lib):
    s=p.stat();assert s.st_uid==os.getuid() and not s.st_mode&0o022
assert stat.S_ISDIR(lib.stat().st_mode) and stat.S_ISREG(python.stat().st_mode)
env={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LC_ALL","SSL_CERT_FILE","SSL_CERT_DIR") if k in os.environ}
code='import sys,sqlite3,ctypes,fcntl; assert sys.flags.isolated and sys.version_info[:3]==(3,14,11); print("PYTHON_CHILD_OK")'
def diagnostic(name,e,root):
    with tempfile.TemporaryFile(dir=root) as out,tempfile.TemporaryFile(dir=root) as err:
        r=subprocess.run([str(python),"-I","-B","-c",code],cwd=root,env=e,stdout=out,stderr=err,timeout=10)
        out.seek(0);err.seek(0);stdout=out.read(1025);stderr=err.read(1025)
    assert len(stdout)<=1024 and len(stderr)<=1024
    low=stderr.lower()
    category=("LINKER_LIBRARY_NOT_FOUND" if b"library" in low and b"not found" in low else
              "LINKER_EXECUTABLE" if b"cannot link executable" in low else
              "PYTHON_STARTUP" if b"python" in low and (b"fatal" in low or b"error" in low) else
              "OTHER_STDERR" if stderr else "NO_STDERR")
    print(name,"exit",r.returncode,"category",category,"stdout_ok",stdout.strip()==b"PYTHON_CHILD_OK")
    return r.returncode==0 and stdout.strip()==b"PYTHON_CHILD_OK",category
with tempfile.TemporaryDirectory(prefix="luna-qa-runtime-probe-") as root:
    env["HOME"]=root
    a,cat=diagnostic("SANITIZED_ORIGINAL",env,root)
    b,cat2=diagnostic("EXACT_PREFIX_LIB",{**env,"LD_LIBRARY_PATH":str(lib)},root)
    print("NATIVE_LOADER_DIAGNOSTIC", "BASELINE_OK" if a else "BASELINE_BLOCKED", "PREFIX_LIB_OK" if b else "PREFIX_LIB_BLOCKED",cat,cat2)
