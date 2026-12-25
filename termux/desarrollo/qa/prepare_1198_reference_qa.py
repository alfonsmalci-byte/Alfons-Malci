"""QA only: derive pinned 1198 delta and run exact original .43 verify-only."""
import difflib,hashlib,json,sys,os,shutil
from pathlib import Path
root=Path(__file__).parent;old=root/"exact43";new=root/"quietQA"
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def code(p):return {x.name:h(x) for x in sorted(p.glob("*.py"))}
mfile=root/"manual_1198_installed_maps.json"
assert h(mfile)=="8acabe94461382d3f495a48cc9ed762c6ad8e43a0046eaa3c266d23fa110ec2d"
m=json.loads(mfile.read_text())
assert code(old)==m["old"] and code(new)==m["new"]
def normal(s):return s.rstrip("\n")+"\n"
def textsha(s):return hashlib.sha256(normal(s).encode()).hexdigest()
changes={}
for p in sorted(new.glob("*.py")):
    x=old/p.name;b=normal(p.read_text())
    if x.exists():
        a=normal(x.read_text())
        if a==b:continue
        assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
        left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
        edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
        changes[p.name]={"base":textsha(a),"final":textsha(b),"ediciones":edits}
    else:changes[p.name]={"base":None,"final":textsha(b),"nuevo":b}
package="BASES = "+repr({textsha((old/"sabiduria_luna.py").read_text()):changes})+"\n"
assert len(changes)==133
print("SAVED_REFERENCE_1198_DELTA",len(changes),hashlib.sha256(package.encode()).hexdigest(),flush=True)
(root/"delta-1198.literal").write_text(package)
# Private disposable synthetic HOME; no real service or network.
home=Path.home().resolve(strict=True)
assert home==root/"home" and not (home/"luna").exists()
dest=home/"luna";shutil.copytree(old,dest,ignore=shutil.ignore_patterns("__pycache__"))
seal=dest/".luna_last_good";seal.mkdir(mode=0o700)
for n in m["old"]:shutil.copy2(dest/n,seal/n)
(seal/"manifest.json").write_text(json.dumps({"version":"8.0.43","files":m["old"]}))
values={".env":b"TELEGRAM_TOKEN=123:SYNTHETIC_TELEGRAM_QA\n",
        ".telegram_owner":b"123\n","memoria_telegram.json":b'{"123":[]}',"memoria.json":b'{"synthetic":"history"}'}
for n,b in values.items():(dest/n).write_bytes(b);(dest/n).chmod(0o600)
sys.path.insert(0,str(root))
from manual_entry_preflight_qa import verified_module,MOTOR_SHA
from manual_integrated_941_qa import verify_seal
from manual_lifecycle_qa import JOURNAL,ORIGINAL
assert code(dest)==m["old"] and verify_seal(dest,m["old"],"8.0.43")
motor=verified_module(dest,"luna_actualizador_motor",MOTOR_SHA)
try:
    motor.aplicar(dest,package,"8.0.44",verificar=True)
    print("SAVED_REFERENCE_1198_ORIGINAL_MOTOR_DOUBLE_PREFLIGHT_PASS",flush=True)
finally:
    assert code(dest)==m["old"] and verify_seal(dest,m["old"],"8.0.43")
    assert all((dest/n).read_bytes()==v for n,v in values.items())
    assert not (dest/JOURNAL).exists() and not (dest/ORIGINAL).exists()
    print("SAVED_REFERENCE_1198_EXACT43_BASE_PRESERVED",flush=True)
