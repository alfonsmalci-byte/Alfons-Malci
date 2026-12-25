"""QA only: advance the proven single-file vision entry to the exact 1205 map.
No release, phone, owner data, external downloads or installation.
"""
import ast,base64,difflib,hashlib,io,json,os,re,runpy,shutil,stat,subprocess,sys,zipfile
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==3
root=Path(sys.argv[1]).resolve(strict=True)
base=Path(sys.argv[2]).resolve(strict=True)
old=root/"exact43";new=root/"quietQA"
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
M1205="f22e1c67f30efb95ad436a08c955066a9d04ba05f50b8d98e208728e8b8016ad"
M1127="9eb9f40938e58af23d886e65295fec58f9aec5dace31d7c37abf2e27539d1662"
D1127="c4ee674b3a0021d6dc1889cc244f185199d36c7f2b86ae925840345f3566e5fe"
BASE_SHA="af0b6009d377e783a98e39c6b8bc0c194f366dea69475e58dbdf6fad63a39948"
assert h(base)==BASE_SHA and base.stat().st_size==353544
mfile=root/"manual_1205_installed_maps.json";assert h(mfile)==M1205
raw=mfile.read_bytes();m=json.loads(raw)
def code(p):return {x.name:h(x) for x in sorted(p.glob("*.py"))}
assert code(old)==m["old"] and code(new)==m["new"] and len(m["new"])==196
def normal(s):return s.rstrip("\n")+"\n"
def textsha(s):return hashlib.sha256(normal(s).encode()).hexdigest()
changes={}
assert set(m["old"])<=set(m["new"])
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
delta_sha=hashlib.sha256(package.encode()).hexdigest()
assert len(changes)==sum(m["old"].get(n)!=v for n,v in m["new"].items())
print("MANUAL_1205_DELTA",len(changes),delta_sha,flush=True)
# Exact original .43 double verify-only; synthetic state, no services/provider.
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
    # Independent byte comparison of exact candidate materialized by actual motor.
    motor.BASES=ast.literal_eval(package.split("=",1)[1].strip())
    reconstructed=dict(m["old"])
    for n,v in motor.preparar(dest).items():reconstructed[n]=hashlib.sha256(v.encode()).hexdigest()
    assert reconstructed==m["new"]
    print("MANUAL_1205_ORIGINAL_MOTOR_DOUBLE_VERIFY_AND_EXACT_TARGET_PASS",flush=True)
finally:
    assert code(dest)==m["old"] and verify_seal(dest,m["old"],"8.0.43")
    assert all((dest/n).read_bytes()==v for n,v in values.items())
    assert not (dest/JOURNAL).exists() and not (dest/ORIGINAL).exists()
    print("MANUAL_1205_EXACT43_BASE_PRESERVED",flush=True)
# Only integrate pin/map/delta changes into the previously verified 1127
# one-file entry; all other source, including vision guard, remains identical.
scope=runpy.run_path(str(base));old_data=scope["verified_payload"]()
assert hashlib.sha256(old_data["delta.literal"]).hexdigest()==D1127
assert hashlib.sha256(old_data["manual_1126_installed_maps.json"]).hexdigest()==M1127
data=dict(old_data);data["delta.literal"]=package.encode();data["manual_1126_installed_maps.json"]=raw
for n,oldpin,newpin in [("manual_integrated_941_qa.py",D1127,delta_sha),("manual_entry_preflight_qa.py",M1127,M1205)]:
    assert data[n].count(oldpin.encode())==1
    data[n]=data[n].replace(oldpin.encode(),newpin.encode())
# The previous strict cardinality is part of the production gate, not a
# generic bound. Update it to the independently verified exact 1205 map.
key="manual_entry_preflight_qa.py"
old_count=b'len(obj["new"]) != 185';new_count=b'len(obj["new"]) != 196'
assert data[key].count(old_count)==1
data[key]=data[key].replace(old_count,new_count)
changed={n for n in data if data[n]!=old_data[n]}
assert changed=={"delta.literal","manual_1126_installed_maps.json","manual_integrated_941_qa.py","manual_entry_preflight_qa.py"}
for n,b in data.items():
    if n.endswith(".py"):compile(b,n,"exec")
base_text=base.read_text()
def render():
    pins={n:hashlib.sha256(b).hexdigest() for n,b in data.items()}
    encoded=io.BytesIO()
    with zipfile.ZipFile(encoded,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(data.items()):
            info=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b,compresslevel=9)
    body=encoded.getvalue()
    assert len(body)<=2*1024*1024 and sum(map(len,data.values()))<=3*1024*1024 and max(map(len,data.values()))<=2*1024*1024
    script=base_text
    for name,val in [("PINS",dict(sorted(pins.items()))),("PAYLOAD_SHA",hashlib.sha256(body).hexdigest()),("PAYLOAD",base64.b64encode(body).decode("ascii"))]:
        script,count=re.subn(r"^"+name+r" = .*$",lambda _:name+" = "+repr(val),script,flags=re.M)
        assert count==1
    compile(script,"<manual-1205-vision-qa>","exec")
    return script.encode()
a=render();assert a==render()
target=root/"manual-1205-vision-QA.py"
fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as f:f.write(a);f.flush();os.fsync(f.fileno())
assert target.stat().st_mode&0o777==0o600
new_scope=runpy.run_path(str(target));assert new_scope["verified_payload"]()==data
# Test the actual imported map parser independently of the environment gate.
# A package verifier alone could pass despite a stale count in the entry.
parser_test=r"""
import hashlib,runpy,sys
scope=runpy.run_path(sys.argv[1]);data=scope["verified_payload"]()
sys.meta_path.insert(0,scope["VerifiedModules"](data))
from manual_entry_preflight_qa import maps_from_bytes
raw=data["manual_1126_installed_maps.json"]
maps=maps_from_bytes(raw)
assert len(maps["old"])==112 and len(maps["new"])==196
try:maps_from_bytes(raw+b" ")
except RuntimeError:pass
else:raise AssertionError("map parser accepted mutation")
print("MANUAL_1205_ACTUAL_MAP_PARSER_EXACT_COUNT_PASS")
"""
p=subprocess.run([sys.executable,"-I","-c",parser_test,str(target)],capture_output=True,text=True,timeout=20)
assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
print(p.stdout.strip(),flush=True)
# Test outer verified snapshot and host gate on actual one-file entry.
for mode in ("--verificar-paquete","--check","--abrir","--abrir-vision"):
    p=subprocess.run([sys.executable,"-I",str(target),mode],input="INSTALAR\n",text=True,capture_output=True,timeout=20)
    if mode=="--verificar-paquete":assert p.returncode==0 and p.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR"
    else:assert p.returncode==1 and "comprobación no superada" in p.stdout
# Inner hash tamper rejected; outer hash still required before executing.
bad=dict(new_scope);bad["verified_payload"].__globals__["PAYLOAD_SHA"]="0"*64
try:bad["verified_payload"]()
except RuntimeError:pass
else:raise AssertionError("tamper accepted")
assert code(dest)==m["old"] and all((dest/n).read_bytes()==v for n,v in values.items())
print("MANUAL_1205_VISION_SINGLE_REPRODUCIBLE",len(a),h(target),flush=True)
print("MANUAL_1205_VISION_HOST_MUTATION_REFUSED_AND_TAMPER_REJECTED",flush=True)
print("MANUAL_1205_VISION_BUNDLE_QA_PASS",flush=True)
