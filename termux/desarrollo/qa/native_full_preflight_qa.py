"""Original .43 motor VERIFY-ONLY on exact 1126, native app UID lab.
No installation, no owner files, no provider, no real phone. Diagnose
whether child runtime works with the motor's exact stripped environment.
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys,zipfile,traceback
assert os.getuid()>=10000 and sys.flags.isolated
source=Path(sys.argv[1]).resolve(strict=True)
base=Path(sys.argv[2]).resolve(strict=True)
assert source==base/"native-entry" and base.name=="luna-qa"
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
motor=verified_module(root,"luna_actualizador_motor",MOTOR_SHA)
env={k:os.environ[k] for k in ("PATH","PREFIX","LANG","LC_ALL") if k in os.environ}
env.update(HOME=str(home),TMPDIR=str(tmp),PYTHONDONTWRITEBYTECODE="1")
probe='import sys,os,sqlite3,ctypes,fcntl; print("CHILD",sys.version_info[:3],"OS_LINK",hasattr(os,"link"))'
p=subprocess.run([sys.executable,"-c",probe],env=env,capture_output=True,text=True,timeout=15)
print("NATIVE_MOTOR_CHILD_PROBE",p.returncode,p.stdout[-300:],p.stderr[-300:],flush=True)
try:
    if p.returncode:
        # Preserve the exact-failure diagnosis; no production guard modified.
        # Run only the same test body in staged runtime with its required loader
        # environment if the motor's child cannot start in this lab.
        print("NATIVE_MOTOR_STRIPPED_ENV_STAGING_FAILURE",flush=True)
        env.update({k:os.environ[k] for k in ("LD_LIBRARY_PATH","LD_PRELOAD") if k in os.environ})
        child=subprocess.run([sys.executable,"-c",probe],env=env,capture_output=True,text=True,timeout=15)
        assert child.returncode==0,(child.returncode,child.stderr)
        print("NATIVE_STAGED_CHILD_RUNTIME_ONLY",child.stdout.strip(),flush=True)
        # This run is clearly distinguished from original motor verify-only.
        import ast,tempfile,shutil
        motor.BASES=ast.literal_eval(ast.parse(package).body[0].value)
        changes=motor.preparar(root)
        with tempfile.TemporaryDirectory(prefix="native-stage-qa-",dir=tmp) as d:
            path=Path(d)
            for name in maps["old"]:shutil.copy2(root/name,path/name)
            for name,value in changes.items():(path/name).write_text(value)
            env.update(HOME=d,TMPDIR=d)
            result=subprocess.run([sys.executable,"-c",motor.QA],cwd=d,env=env,timeout=240)
            print("NATIVE_STAGED_SUITE_EXIT",result.returncode,flush=True)
            assert result.returncode==0
    else:
        try:
            motor.aplicar(root,package,"8.0.44",verificar=True)
            print("NATIVE_ORIGINAL_MOTOR_DOUBLE_PREFLIGHT_PASS",flush=True)
        except Exception:
            traceback.print_exc()
            raise
finally:
    assert code_map(root)==maps["old"] and verify_seal(root,maps["old"],"8.0.43")
    assert all((root/n).read_bytes()==v for n,v in data.items())
    assert not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
    print("NATIVE_VERIFY_ONLY_BASE_PRESERVED",flush=True)
