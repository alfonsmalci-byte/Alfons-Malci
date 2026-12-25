"""LAB ONLY: exact native original motor preflight, no installation.
In a fresh x86_64 Android 15 emulator only, temporarily expose already
authenticated staged library bytes at the compiled Termux library path.
No package install or bootstrap file deletion: preserve/restore collisions.
Never run on a physical phone or a real Luna user's HOME.
"""
from pathlib import Path
import contextlib,hashlib,json,os,re,shutil,stat,subprocess,sys,zipfile
assert os.getuid()>=10000 and sys.flags.isolated
source=Path(sys.argv[1]).resolve(strict=True)
base=Path(sys.argv[2]).resolve(strict=True)
assert source==base/"native-entry" and base.name=="luna-qa"
original=Path(os.environ["LUNA_QA_APP_PREFIX"]).resolve(strict=True)
assert original==Path("/data/data/com.termux/files/usr").resolve(strict=True)
assert base.parent==Path("/data/data/com.termux/files/home").resolve(strict=True)
for prop,want in (("ro.kernel.qemu","1"),("ro.build.version.sdk","35"),("ro.product.cpu.abi","x86_64")):
    p=subprocess.run(["/system/bin/getprop",prop],capture_output=True,text=True,timeout=5,check=True)
    assert p.stdout.strip()==want,"not disposable emulator"
home=base/"home";root=home/"luna";prefix=base/"usr"
tmp=prefix/"tmp";tmp.mkdir(mode=0o700,exist_ok=True)
os.environ.update(HOME=str(home),PREFIX=str(prefix),TMPDIR=str(tmp))
bundle=source/"preflight.pyz"
sys.path.insert(0,str(bundle))
from manual_entry_preflight_qa import maps_from_bytes,verified_module
from manual_lifecycle_qa import MOTOR_SHA,JOURNAL,ORIGINAL
from manual_integrated_941_qa import code_map,verify_seal
with zipfile.ZipFile(bundle) as z:
    maps=maps_from_bytes(z.read("manual_1126_installed_maps.json"))
    package=z.read("delta.literal").decode()
assert code_map(root)==maps["old"] and verify_seal(root,maps["old"],"8.0.43")
data={n:(root/n).read_bytes() for n in (".env",".telegram_owner","memoria_telegram.json","memoria.json")}
assert data[".env"]==b"BRAVE_SEARCH_API_KEY=SYNTHETIC_BRAVE_QA\nTELEGRAM_TOKEN=123:SYNTHETIC_TELEGRAM_QA\nGROQ_API_KEY=SYNTHETIC_GROQ_QA\n"
assert data[".telegram_owner"]==b"123\n"
motor=verified_module(root,"luna_actualizador_motor",MOTOR_SHA)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def identity(p):
    if p.is_symlink():return ("link",os.readlink(p))
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid()
    return ("file",stat.S_IMODE(s.st_mode),digest(p))
@contextlib.contextmanager
def loader_fixture():
    # The signed package archive was verified outside the guest. The
    # staged interpreter uses a compiled absolute library path. We do not
    # change the motor's stripped environment or any Luna source.
    lib=prefix/"lib";dest=original/"lib"
    for p in (lib,dest):
        s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode&0o022
    backup=base/"loader-original";backup.mkdir(mode=0o700)
    changed=[];preserved={}
    try:
        for path in sorted(lib.iterdir()):
            if not re.fullmatch(r"lib[A-Za-z0-9._+-]+\.so(?:\.[A-Za-z0-9._+-]+)*",path.name):continue
            resolved=path.resolve(strict=True)
            assert resolved.is_relative_to(lib) and resolved.is_file() and 0<resolved.stat().st_size<=64*1024*1024
            d=dest/path.name;b=backup/path.name
            wanted=digest(resolved)
            if os.path.lexists(d):
                prior=identity(d);preserved[d]=prior
                if prior[0]=="file" and prior[2]==wanted:continue
                os.rename(d,b)
            else:prior=None
            # Record before creation, so a failed copy can preserve original.
            changed.append((d,b,prior,wanted))
            with resolved.open("rb") as inp,d.open("xb") as out:
                shutil.copyfileobj(inp,out,1024*1024)
            d.chmod(stat.S_IMODE(resolved.stat().st_mode))
            assert digest(d)==wanted
        assert (dest/"libpython3.14.so").is_file()
        print("NATIVE_LOADER_SIGNED_FIXTURE_BYTES",len(changed),flush=True)
        yield
    finally:
        for d,b,prior,wanted in reversed(changed):
            if os.path.lexists(d):
                # The sole writer is this disposable fixture. Never remove
                # an unrelated path or overwrite unknown post-test content.
                s=d.lstat()
                if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or digest(d)!=wanted:
                    raise RuntimeError("loader fixture changed; preserve backup")
                d.unlink()
            if prior is not None:
                assert identity(b)==prior
                os.rename(b,d)
                assert identity(d)==prior
        for d,prior in preserved.items():assert identity(d)==prior
        assert not list(backup.iterdir())
        print("NATIVE_LOADER_FIXTURE_RESTORED",flush=True)
env={k:os.environ[k] for k in ("PATH","PREFIX","LANG","LC_ALL") if k in os.environ}
env.update(HOME=str(home),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE="1")
probe='import sys,os,sqlite3,ctypes,fcntl,ssl; print("CHILD",sys.version_info[:3],"OS_LINK",hasattr(os,"link"),"SQLITE",sqlite3.sqlite_version)'
try:
    with loader_fixture():
        p=subprocess.run([sys.executable,"-c",probe],env=env,capture_output=True,text=True,timeout=15)
        print("NATIVE_MOTOR_CHILD_PROBE_1127",p.returncode,p.stdout[-300:],p.stderr[-300:],flush=True)
        assert p.returncode==0,"stripped native child loader still unavailable"
        motor.aplicar(root,package,"8.0.44",verificar=True)
        print("NATIVE_ORIGINAL_MOTOR_DOUBLE_PREFLIGHT_1127_PASS",flush=True)
finally:
    assert code_map(root)==maps["old"] and verify_seal(root,maps["old"],"8.0.43")
    assert all((root/n).read_bytes()==v for n,v in data.items())
    assert not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
    print("NATIVE_VERIFY_ONLY_BASE_PRESERVED",flush=True)
