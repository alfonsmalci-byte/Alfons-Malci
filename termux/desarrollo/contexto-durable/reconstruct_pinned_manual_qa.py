"""Reconstruct the already tested QA file against independent immutable pins.
This is offline QA materialization only: never import or execute the generated
candidate, adapt test pins, publish an artifact, or run installation/rollback.
Pins are from the prior native logs and map 09673dde5410120ece767b14f7a3f8f4716c0b7e.
"""
import base64,difflib,hashlib,io,json,os,runpy,stat,sys,zipfile
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==4
lab=Path(sys.argv[1]).resolve(strict=True)
manifest=Path(sys.argv[2]).resolve(strict=True)
work=Path(sys.argv[3]).resolve(strict=True)
assert Path.home().resolve(strict=True)==lab/"home"
digest=lambda b:hashlib.sha256(b).hexdigest()
PIN_SIZE=3068699
PIN_ENTRY="dccd9801cbe8f505673390a78799fd4877a3c2af254bad0d4a3c67da5662b276"
PIN_FLAT="d9763a27f90d6c7f1bccde23c1803898e75bce7ead83dfeb81dc304f22ed9f62"
PIN_DELTA="49f17b1e1a9ed7ad81e021d4d9215e334797994706b7dced5620263614718143"
def verify_entry(raw):
    # These are independently recorded constants; never update from output.
    if type(raw) is not bytes or len(raw)!=PIN_SIZE:
        raise ValueError("entry length does not match prior native evidence")
    if digest(raw)!=PIN_ENTRY:
        raise ValueError("entry SHA256 does not match prior native evidence")
    return raw

def verify_path(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        first=os.fstat(f.fileno())
        if not stat.S_ISREG(first.st_mode) or first.st_nlink!=1 or first.st_uid!=os.getuid() or stat.S_IMODE(first.st_mode)!=0o600 or first.st_size!=PIN_SIZE:
            raise ValueError("entry is not the expected private file")
        raw=f.read(PIN_SIZE+1)
        last=os.fstat(f.fileno())
        signature=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mode,st.st_uid,st.st_nlink,st.st_mtime_ns,st.st_ctime_ns)
        if signature(first)!=signature(last):
            raise ValueError("entry changed during read")
        return verify_entry(raw)

def code(p):return {x.name:digest(x.read_bytes()) for x in sorted(p.glob("*.py"))}
m=json.loads(manifest.read_bytes());old=lab/"exact43";new=lab/"quietQA";kit=lab/"manual-kit"
assert digest(manifest.read_bytes())=="d07303d7d26e95d2388803a7be7fff9da50ef239ddae8208539f6c63621a5292"
assert m["verification"]["delta"]["new"]=="7c63f7e2af6a23a0012bc972200180181ce83d32e2bfa0553d98bab99dfa541a"
before={**m["old"]["product"],**m["old"]["test_fixture"]}
after={**m["new"]["product"],**m["new"]["test_fixture"]}
assert len(before)==112 and len(after)==204 and code(old)==before and code(new)==after
def norm(s):return s.rstrip("\n")+"\n"
def sha(s):return digest(norm(s).encode())
changes={}
for p in sorted(new.glob("*.py")):
    x=old/p.name;b=norm(p.read_text())
    if x.exists():
        a=norm(x.read_text())
        if a==b:continue
        assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
        left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
        edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
        changes[p.name]={"base":sha(a),"final":sha(b),"ediciones":edits}
    else:changes[p.name]={"base":None,"final":sha(b),"nuevo":b}
package=("BASES = "+repr({sha((old/"sabiduria_luna.py").read_text()):changes})+"\n").encode()
raw=(json.dumps({"old":before,"new":after},sort_keys=True,indent=2)+"\n").encode()
dsha=digest(package);msha=digest(raw)
assert len(changes)==148 and changes["luna_ocr.py"]["final"]==after["luna_ocr.py"]
if msha!=PIN_FLAT or dsha!=PIN_DELTA:raise ValueError("independent flat or delta pin mismatch")
assert changes["luna_entrega_telegram.py"]["final"]==after["luna_entrega_telegram.py"] and changes["telegram_luna.py"]["final"]==after["telegram_luna.py"]
print("OCR_MANUAL_EXACT_MAP_AND_DELTA_PASS",len(before),len(after),msha,dsha,flush=True)
for n,h in (("build_manual_single_1127_qa.py","a36ba9425b507cec68921deca782f4bbb822d7da5934fadfa753ed40515e9331"),("build_manual_bundle_qa.py","dc720159f6a43ea2e910573be83fe7a8670a9094498f8e5365a34d1397c229bc")):
    if digest((kit/n).read_bytes())!=h:raise ValueError("trusted builder pin mismatch")
b=runpy.run_path(str(kit/"build_manual_single_1127_qa.py"))
a=runpy.run_path(str(kit/"build_manual_bundle_qa.py"))
assert b["EXPECTED"]==a["PINS"]
data={}
for n,h in b["EXPECTED"].items():
    if n in ("delta.literal","manual_1126_installed_maps.json"):continue
    data[n]=(kit/n).read_bytes();assert digest(data[n])==h,n
data["delta.literal"]=package;data["manual_1126_installed_maps.json"]=raw
def replace(n,old,new):
    old=old.encode();new=new.encode();assert data[n].count(old)==1,(n,old)
    data[n]=data[n].replace(old,new,1)
replace("manual_entry_preflight_qa.py","9eb9f40938e58af23d886e65295fec58f9aec5dace31d7c37abf2e27539d1662",msha)
replace("manual_entry_preflight_qa.py",'len(obj["new"]) != 185','len(obj["new"]) != 204')
replace("manual_integrated_941_qa.py","c4ee674b3a0021d6dc1889cc244f185199d36c7f2b86ae925840345f3566e5fe",dsha)
pins={n:digest(v) for n,v in data.items()}
data["__main__.py"]=a["BOOTSTRAP"].replace("__PINS__",repr(dict(sorted(pins.items())))).encode()
for n,h,out in [
    ("manual_entry_runner_vision_qa.py","77d6b524533416cd22be723848ace829b19943ebd1814825d79f0f2758163529","manual_entry_runner_qa.py"),
    ("embedded_vision_phase_qa.py","7e67cb30368e210e2af577c307be35493b47e1eccfc0ff56a8b3421fd9249742","embedded_vision_phase_qa.py"),
    ("objeto_worker_encoded_arm64_qa.b64","8f175c3d911d6a44f2c34bdf3f74fd35d258a3e0a1f92c166a49ab2a6ea30948","objeto_worker_encoded_arm64_qa.b64")]:
    v=(kit/n).read_bytes();assert digest(v)==h;data[out]=v
replace("manual_integrated_941_qa.py","Se comprobarán activos locales de visión (descarga pública de unos 69 MB si faltan; no confirma inferencia).","Se comprobarán activos locales de visión (descarga pública de hasta 69,3 MB si faltan; usa Wi-Fi si tu tarifa de datos tiene coste; no confirma inferencia).")
# Prefer the already pinned parent-guard primitives; no new downloader.
helper=(work/"provision_ocr_qa.py").read_text()
assert helper.count("from provision_vision_qa import")==1
helper=helper.replace("from provision_vision_qa import","from provision_parent_guard_qa import")
# Validate embedded bytes independently at the entry before any mutation.
helper=helper.replace("def provision_ocr(root,model,license_text):","""def validate_assets(assets):
    import hashlib
    if not isinstance(assets,tuple) or len(assets)!=2:raise ValueError("activos OCR no comprobables")
    for raw,pin in zip(assets,(MODEL,LICENSE)):
        if type(raw) is not bytes or len(raw)!=pin.size or hashlib.sha256(raw).hexdigest()!=pin.sha:
            raise ValueError("activos OCR no comprobables")

def provision_ocr(root,model,license_text):
    validate_assets((model,license_text))""")
# Clean only the owned temporary inode and known regular files, never a
# replacement directory or newly appeared unrelated content.
helper=helper.replace("    try:\n        for name,raw", "    ident=stage.stat()\n    try:\n        for name,raw")
helper=helper.replace("        if stage.exists():shutil.rmtree(stage)", """        try:fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        except OSError:fd=None
        if fd is not None:
            try:
                st=os.fstat(fd)
                if (st.st_dev,st.st_ino)==(ident.st_dev,ident.st_ino) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700:
                    names=os.listdir(fd)
                    if set(names)<=set(FILES) and all(stat.S_ISREG((f:=os.stat(n,dir_fd=fd,follow_symlinks=False)).st_mode) and f.st_uid==os.getuid() and f.st_nlink==1 for n in names):
                        for n in names:os.unlink(n,dir_fd=fd)
                        st=stage.lstat()
                        if (st.st_dev,st.st_ino)==(ident.st_dev,ident.st_ino):stage.rmdir()
            finally:os.close(fd)""")
data["provision_ocr_qa.py"]=helper.encode()
assets={"ocr-eng.traineddata":("eng.traineddata",4113088,"7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"),"ocr-LICENSE.txt":("LICENSE.txt",11358,"cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")}
for name,(f,n,h) in assets.items():
    v=(lab/"public-ocr"/f).read_bytes();assert len(v)==n and digest(v)==h
    data[name]=v
runner="manual_entry_runner_qa.py"
replace(runner,"from manual_integrated_941_qa import integrated","from manual_integrated_941_qa import integrated\nfrom provision_ocr_qa import validate_assets")
replace(runner,"vision_selected=False,worker=None,fetch=None):","vision_selected=False,worker=None,fetch=None,ocr_assets=None):\n    validate_assets(ocr_assets)")
replace(runner,"worker=worker,fetch=fetch,ask=ask,screen=screen,entry_guard=guard)","worker=worker,fetch=fetch,ask=ask,screen=screen,entry_guard=guard,ocr_assets=ocr_assets)")
entry="manual_integrated_941_qa.py"
replace(entry,"TARGET=\"8.0.44\"","TARGET=\"8.0.44\"\nfrom provision_ocr_qa import provision_ocr,check as verify_ocr,validate_assets")
# The generated 1127 function has a later entry_guard parameter; preserve it.
s=data[entry].decode()
start=s.index("def integrated(");end=s.index("\n",start)
signature=s[start:end]
assert signature.endswith("):") and "entry_guard=" in signature
replace(entry,signature,signature[:-2]+",ocr_assets=None):")
replace(entry,"    if type(vision_selected) is not bool:","    validate_assets(ocr_assets)\n    if type(vision_selected) is not bool:")
replace(entry,'                if phase=="new" and vision_selected and not verify_exact_assets(root):return "unknown"','                if phase=="new" and not verify_ocr(root/"ocr-data"):return "unknown"\n                if phase=="new" and vision_selected and not verify_exact_assets(root):return "unknown"')
replace(entry,"            motor.aplicar(root,package,TARGET,verificar=True)","            if os.path.lexists(root/\"ocr-data\") and not verify_ocr(root/\"ocr-data\"):raise RuntimeError(\"activos OCR ajenos conservados\")\n            if not verify_ocr(root/\"ocr-data\") and shutil.disk_usage(root).free<16*1024*1024:raise RuntimeError(\"espacio OCR insuficiente\")\n            motor.aplicar(root,package,TARGET,verificar=True)")
# Preflight is strictly read-only. This is the confirmed install callback, before lifecycle.apply.
replace(entry,"            accept_provision(result,vision_selected,lambda:verify_exact_assets(root))","            accept_provision(result,vision_selected,lambda:verify_exact_assets(root))\n            ocr_result=provision_ocr(root,*ocr_assets)\n            if ocr_result not in (\"prepared_verified\",\"already_verified\") or not verify_ocr(root/\"ocr-data\"):raise RuntimeError(\"activos OCR no verificados\")")
replace(entry,'        if boot_initial[0]=="legacy":','        detail+=" OCR local incluido en el instalador; sin descarga durante instalación."\n        if boot_initial[0]=="legacy":')
# Recovery uses the same embedded bytes, but does not publish or overwrite
# assets; old code ignores the verified separate cache.
for n,v in data.items():
    if n.endswith(".py"):compile(v,n,"exec")
pins={n:digest(v) for n,v in data.items()}
buf=io.BytesIO()
with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for n,v in sorted(data.items()):
        i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16;i.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(i,v,compresslevel=9)
body=buf.getvalue()
assert len(body)<=3*1024*1024
with zipfile.ZipFile(io.BytesIO(body)) as z:
    entries=z.infolist()
    overhead=len(body)-sum(i.compress_size for i in entries)
    assert 0<=overhead and sum(i.compress_size for i in entries if i.filename not in assets)+overhead<=2*1024*1024
    assert all(i.create_system==3 and stat.S_ISREG(i.external_attr>>16) and stat.S_IMODE(i.external_attr>>16)==0o600 and i.compress_type==zipfile.ZIP_DEFLATED for i in entries)
assert sum(len(v) for n,v in data.items() if n not in assets)<=3*1024*1024
assert max(len(v) for n,v in data.items() if n not in assets)<=2*1024*1024
template=b["TEMPLATE"]
def t(old,new):
    global template
    assert template.count(old)==1,old
    template=template.replace(old,new,1)
t('("--verificar-paquete","--check","--abrir")','("--verificar-paquete","--check","--abrir","--abrir-vision")')
t("result=run_checked(l,package,maps,boot)","from embedded_vision_phase_qa import options\n        result=run_checked(l,package,maps,boot,ocr_assets=(data[\"ocr-eng.traineddata\"],data[\"ocr-LICENSE.txt\"]),**options(mode,data))")
t("len(raw) <= 2*1024*1024","len(raw) <= 3*1024*1024")
t("    raw = base64.b64decode(PAYLOAD, validate=True)",'    if type(PAYLOAD) is not str or not 1<=len(PAYLOAD)<=4194304:\n        raise RuntimeError("Base64 fuera de límite")\n    raw = base64.b64decode(PAYLOAD, validate=True)')
t('if any(i.file_size>2*1024*1024 or i.is_dir() or i.flag_bits&1 for i in entries) or sum(i.file_size for i in entries)>3*1024*1024:', '''sizes={"ocr-eng.traineddata":4113088,"ocr-LICENSE.txt":11358}
        if any(i.create_system!=3 or not stat.S_ISREG(i.external_attr>>16) or stat.S_IMODE(i.external_attr>>16)!=0o600 or i.compress_type!=zipfile.ZIP_DEFLATED for i in entries):
            raise RuntimeError("metadatos no reconocidos")
        overhead=len(raw)-sum(i.compress_size for i in entries)
        if overhead<0 or sum(i.compress_size for i in entries if i.filename not in sizes)+overhead>2*1024*1024:
            raise RuntimeError("código comprimido fuera de límite")
        if any((i.file_size!=sizes[i.filename] if i.filename in sizes else i.file_size>2*1024*1024) or i.is_dir() or i.flag_bits&1 for i in entries) or sum(i.file_size for i in entries if i.filename not in sizes)>3*1024*1024:''')
script=template.replace("__PINS__",repr(dict(sorted(pins.items())))).replace("__PAYLOAD_SHA__",repr(digest(body))).replace("__PAYLOAD__",repr(base64.b64encode(body).decode("ascii"))).encode()
# Do not compile, import, or execute the generated payload. The earlier real
# native lifecycle already covered those *identical* bytes. Verify now first.
verify_entry(script)
rejected=[]
for label,bad in (("same-size-wrong-sha",bytes([script[0]^1])+script[1:]),("short",script[:-1]),("long",script+b"x")):
    try:verify_entry(bad)
    except ValueError:rejected.append(label)
    else:raise AssertionError("altered candidate admitted")
assert len(rejected)==3
target=lab/"current-manual-QA.py"
fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
with os.fdopen(fd,"wb") as f:
    f.write(script);f.flush();os.fsync(f.fileno())
assert verify_path(target)==script
# Exact code remains unchanged; do not generate or update test pins.
assert code(old)==before and code(new)==after
print("INDEPENDENT_QA_MANUAL_RECONSTRUCTION_PASS",PIN_SIZE,PIN_ENTRY,PIN_FLAT,PIN_DELTA,flush=True)
print("QA_ENTRY_TAMPER_REJECTED_BEFORE_EXECUTION",",".join(rejected),flush=True)
print("QA_ENTRY_PRIVATE_FILE_0600_NO_EXECUTION_NO_ARTIFACT",flush=True)
