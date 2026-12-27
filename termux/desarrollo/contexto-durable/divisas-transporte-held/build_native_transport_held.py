"""Materialize the pinned manual entry candidate with both offline OCR assets.
This is QA, not distribution. Reuse the previously verified manual lifecycle.
"""
import base64,difflib,hashlib,io,json,os,runpy,stat,sys,zipfile,subprocess
from pathlib import Path
assert sys.flags.isolated and len(sys.argv)==4
lab=Path(sys.argv[1]).resolve(strict=True)
manifest=Path(sys.argv[2]).resolve(strict=True)
work=Path(sys.argv[3]).resolve(strict=True)
assert Path.home().resolve(strict=True)==lab/"home"
digest=lambda b:hashlib.sha256(b).hexdigest()
def code(p):return {x.name:digest(x.read_bytes()) for x in sorted(p.glob("*.py"))}
m=json.loads(manifest.read_bytes());old=lab/"exact43";new=lab/"quietQA";kit=lab/"manual-kit"
assert digest(manifest.read_bytes())=="396b044d3d92edfe4c3a509538857ff1df52c6acc788477fc8dfd3876758a8ea"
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
assert len(changes)==149 and changes["luna_ocr.py"]["final"]==after["luna_ocr.py"]
assert changes["luna_divisas.py"]["final"]=="e3d3730a187bb3861274b8554e78f4a8469c73ac71096344207761309065e125"
assert changes["luna_cerebro_socket.py"]["final"]=="e192bf1a77485dd9977dc4383a822268c50bed748994f73102ce15c14a9c445b"
assert changes["test_luna_divisas_entrada_qa.py"]["final"]=="56118f27942c5cd39dae1322d3dca459963368b30790391d4e1c4f90c67e2366"
assert msha=="344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716" and dsha=="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
assert changes["luna_entrega_telegram.py"]["final"]==after["luna_entrega_telegram.py"] and changes["telegram_luna.py"]["final"]==after["telegram_luna.py"]
print("OCR_MANUAL_EXACT_MAP_AND_DELTA_PASS",len(before),len(after),msha,dsha,flush=True)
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
phase_pre={n:data[n] for n in ("manual_lifecycle_qa.py","manual_integrated_941_qa.py")}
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
# Exact candidate proven by the offline original-motor conflict contrast.
phase_spec=json.loads("{\"schema\":1,\"manual_sha256\":\"8db8bfbee00285f06abc1d5a262c019323543b8295a68eb9e440e5b8c62953eb\",\"components\":[{\"name\":\"manual_lifecycle_qa.py\",\"base_sha256\":\"347beff76a92d51391e1f14ff4d170d695b0c16dc89216c04872351cd09b35ce\",\"candidate_sha256\":\"e2e4180e2b8c898127964b5852c2beaa3ebea2c4c0d2b12164f9abc0cb65ba95\",\"replacements\":[[\"def __init__(self,motor,root,package,supervisor,checkpoint=lambda stage:None):\",\"def __init__(self,motor,root,package,supervisor,checkpoint=lambda stage:None,*,phase_verifier=None):\"],[\"        self.j=None\\n    def _phase(self):\",\"        self.j=None\\n        if phase_verifier is not None and not callable(phase_verifier):raise RuntimeError(\\\"verificador completo inválido\\\")\\n        self.phase_verifier=phase_verifier\\n    def _require_phase_verifier(self):\\n        if not callable(self.phase_verifier):raise RuntimeError(\\\"verificador completo requerido\\\")\\n    def _verify_complete(self,phase):\\n        self._require_phase_verifier()\\n        if phase not in {\\\"old\\\",\\\"new\\\"} or self.phase_verifier(phase) is not True:raise RuntimeError(\\\"código o sello completo no coincide; recuperación conservada\\\")\\n    def _phase(self):\"],[\"        if self._phase()!=\\\"old\\\":raise RuntimeError(\\\"base no coincide\\\")\",\"        if self._phase()!=\\\"old\\\":raise RuntimeError(\\\"base no coincide\\\")\\n        self._verify_complete(\\\"old\\\")\"],[\"        for n in (WATCHER,*MAINS):\\n\",\"        self._require_phase_verifier()\\n        for n in (WATCHER,*MAINS):\\n\"],[\"        if phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"código parcial: no iniciar\\\")\",\"        if phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"código parcial: no iniciar\\\")\\n        self._verify_complete(phase)\"],[\"            self._call(\\\"up\\\",n)\",\"            self._verify_complete(phase)\\n            self._call(\\\"up\\\",n)\"],[\"            self.checkpoint(\\\"ready:\\\"+n)\\n    @contextlib.contextmanager\",\"            self.checkpoint(\\\"ready:\\\"+n)\\n        # Original motor removes its journal only after this hook returns.\\n        self._verify_complete(phase)\\n    @contextlib.contextmanager\"],[\"        if os.path.lexists(self.original) or phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"transacción sin cerrar\\\")\",\"        if os.path.lexists(self.original) or phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"transacción sin cerrar\\\")\\n        self._verify_complete(phase)\"],[\"                self._marker(n).unlink();sync_dir(self._marker(n).parent)\",\"                self._verify_complete(phase)\\n                got=self._check(n)\\n                if not got[\\\"marker\\\"] or got[\\\"state\\\"]!=\\\"running\\\" or self.j[\\\"ready\\\"].get(n)!=self._ready_record(got,phase):raise RuntimeError(\\\"pausa o recarga cambió \\\"+n)\\n                self._marker(n).unlink();sync_dir(self._marker(n).parent)\"],[\"        if read_private(self.path)!=json.dumps(self.j,sort_keys=True,separators=(\\\",\\\",\\\":\\\")).encode():raise RuntimeError(\\\"registro cambió\\\")\",\"        self._verify_complete(phase)\\n        if os.path.lexists(self.original):raise RuntimeError(\\\"diario original reapareció\\\")\\n        if read_private(self.path)!=json.dumps(self.j,sort_keys=True,separators=(\\\",\\\",\\\":\\\")).encode():raise RuntimeError(\\\"registro cambió\\\")\"],[\"    def recover(self):\\n        self.load()\",\"    def recover(self):\\n        self._require_phase_verifier()\\n        self.load()\"],[\"    def begin(self):\\n\",\"    def begin(self):\\n        self._require_phase_verifier()\\n\"],[\"    def start(self):\\n\",\"    def start(self):\\n        self._require_phase_verifier()\\n\"],[\"    def finish(self):\\n\",\"    def finish(self):\\n        self._require_phase_verifier()\\n\"]]},{\"name\":\"manual_integrated_941_qa.py\",\"base_sha256\":\"3d6dc707adbe6e576fc4731954a70453d21a5570aa337aa9c2b4efd9587ad78a\",\"candidate_sha256\":\"bcb95914f12bfe2bb21e608749e05ad0cf9a0cd5ac6fbc9a58eb04a41c710c40\",\"replacements\":[[\"        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint)\",\"        def verify_complete_phase(phase):\\n            # Descriptor phase alone is insufficient to release services or journals.\\n            # Only use complete raw maps at stable old/new boundaries, never mid-restore.\\n            if phase not in (\\\"old\\\",\\\"new\\\"):return False\\n            expected,version=(old,\\\"8.0.43\\\") if phase==\\\"old\\\" else (new,TARGET)\\n            if code_map(root)!=expected or not verify_seal(root,expected,version) or not verify_optional_previous(root):return False\\n            if boot.inspect()[0] not in (\\\"guarded\\\",\\\"absent\\\"):return False\\n            if phase==\\\"new\\\" and not verify_ocr(root/\\\"ocr-data\\\"):return False\\n            if phase==\\\"new\\\" and vision_selected and not verify_exact_assets(root):return False\\n            return True\\n        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint,phase_verifier=verify_complete_phase)\"]]}]}")
assert phase_spec["schema"]==1 and phase_spec["manual_sha256"]=="8db8bfbee00285f06abc1d5a262c019323543b8295a68eb9e440e5b8c62953eb"
assert {x["name"] for x in phase_spec["components"]}==set(phase_pre) and len(phase_spec["components"])==2
def phase_patch(raw,edits):
    original=raw.decode();s=original
    for old,repl in edits:
        assert s.count(old)==1,(old[:90],s.count(old))
        s=s.replace(old,repl,1)
    restored=s
    for old,repl in reversed(edits):
        assert restored.count(repl)==1,repl[:90]
        restored=restored.replace(repl,old,1)
    assert restored==original
    return s.encode()
for c in phase_spec["components"]:
    n=c["name"];assert digest(data[n])==c["base_sha256"] and digest(phase_pre[n])==pins[n]
    data[n]=phase_patch(data[n],c["replacements"])
    assert digest(data[n])==c["candidate_sha256"]
    base_inner=digest(phase_pre[n]);new_inner=digest(phase_patch(phase_pre[n],c["replacements"]))
    replace("__main__.py",base_inner,new_inner)
print("MANUAL_FULL_PHASE_COMPONENTS_EXACT_PASS",flush=True)
# Narrow read-only fork/exec ambiguity correction, exact independent candidate.
supervisor_spec=json.loads("{\"schema\":1,\"manual_sha256\":\"b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1\",\"components\":[{\"name\":\"run_script_env_gate_qa.py\",\"base_sha256\":\"de9813fd6881e89b07d90e362c7bc6c9c54b228782b44eefd6d4cee2253fc5d9\",\"candidate_sha256\":\"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367\",\"replacements\":[[\"import os, re, shlex, stat, hashlib\",\"import os, re, shlex, stat, hashlib, time\"],[\"    candidates=[]\\n    for p in Path(\\\"/proc\\\").iterdir():\\n        if not p.name.isdecimal():continue\\n        try:\\n            if p.stat().st_uid!=os.getuid():continue\\n            # comm is cheap and non-secret. Do not attempt privileged\\n            # exe/cwd/environ reads for unrelated same-UID processes.\\n            if (p/\\\"comm\\\").read_text().rstrip(\\\"\\\\n\\\")!=runsv.name[:15]:continue\\n            if (p/\\\"cwd\\\").resolve(strict=True)!=service or (p/\\\"exe\\\").resolve(strict=True)!=runsv:continue\\n            candidates.append(p)\\n        except (FileNotFoundError,ProcessLookupError):continue\\n        except PermissionError:\\n            raise RuntimeError(\\\"supervisor propio no verificable\\\") from None\\n    if len(candidates)!=1:raise RuntimeError(\\\"supervisor no único\\\")\\n    p=candidates[0];pid=int(p.name)\\n    before=process_identity(pid,boot)\\n\",\"    def scan():\\n        candidates=[]\\n        for p in Path(\\\"/proc\\\").iterdir():\\n            if not p.name.isdecimal():continue\\n            try:\\n                if p.stat().st_uid!=os.getuid():continue\\n                # comm is cheap and non-secret. Do not attempt privileged\\n                # exe/cwd/environ reads for unrelated same-UID processes.\\n                if (p/\\\"comm\\\").read_text().rstrip(\\\"\\\\n\\\")!=runsv.name[:15]:continue\\n                if (p/\\\"cwd\\\").resolve(strict=True)!=service or (p/\\\"exe\\\").resolve(strict=True)!=runsv:continue\\n                candidates.append(p)\\n            except (FileNotFoundError,ProcessLookupError):continue\\n            except PermissionError:\\n                raise RuntimeError(\\\"supervisor propio no verificable\\\") from None\\n        return candidates\\n    def fork_pair(candidates):\\n        # A runsv forked child can briefly still have the supervisor's\\n        # comm, cwd and executable before exec. Never accept while that\\n        # ambiguity exists. Only recognize an exact stable parent/child\\n        # relation between two own, matching, live processes.\\n        if len(candidates)!=2:return None\\n        tokens={};parents={}\\n        try:\\n            for p in candidates:\\n                pid=int(p.name)\\n                tokens[p]=process_identity(pid,boot)\\n                if p.stat().st_uid!=os.getuid() or (p/\\\"comm\\\").read_text().rstrip(\\\"\\\\n\\\")!=runsv.name[:15] or (p/\\\"cwd\\\").resolve(strict=True)!=service or (p/\\\"exe\\\").resolve(strict=True)!=runsv:return None\\n                status=(p/\\\"status\\\").read_text()\\n                values=re.findall(r\\\"(?m)^PPid:\\\\s+([0-9]+)$\\\",status)\\n                if len(values)!=1:return None\\n                parents[p]=int(values[0])\\n                if process_identity(pid,boot)!=tokens[p]:return None\\n            links=[(parent,child) for parent in candidates for child in candidates if parent!=child and parents[child]==int(parent.name)]\\n            if len(links)!=1:return None\\n            parent,child=links[0]\\n            if any(process_identity(int(p.name),boot)!=tokens[p] for p in candidates):return None\\n            return parent,tokens[parent],child,tokens[child]\\n        except (FileNotFoundError,ProcessLookupError,PermissionError,RuntimeError,ValueError):return None\\n    candidates=scan()\\n    expected=None\\n    if len(candidates)!=1:\\n        pair=fork_pair(candidates)\\n        if pair is None:raise RuntimeError(\\\"supervisor no único\\\")\\n        parent,token,child,child_token=pair\\n        deadline=time.monotonic()+.2\\n        # No up/down, no hook, no environment read and no acceptance\\n        # until an exact single supervisor is observed again. A foreign,\\n        # missing, changed or persistent pair is a closed failure.\\n        while True:\\n            remaining=deadline-time.monotonic()\\n            if remaining<=0:raise RuntimeError(\\\"supervisor no único\\\")\\n            time.sleep(min(.01,remaining))\\n            candidates=scan()\\n            if time.monotonic()>=deadline:raise RuntimeError(\\\"supervisor no único\\\")\\n            if len(candidates)==1:\\n                if candidates[0]!=parent or process_identity(int(parent.name),boot)!=token:raise RuntimeError(\\\"supervisor no único\\\")\\n                expected=(parent,token)\\n                break\\n            if fork_pair(candidates)!=pair:raise RuntimeError(\\\"supervisor no único\\\")\\n    p=candidates[0];pid=int(p.name)\\n    before=process_identity(pid,boot)\\n    if expected is not None and (p,before)!=expected:raise RuntimeError(\\\"supervisor no único\\\")\\n\"]]}]}")
assert supervisor_spec["schema"]==1 and supervisor_spec["manual_sha256"]=="b5c5ca410f1cdc58d6226bfe923563e5b722e7816ca6ebfa8947027ad5cae1e1" and len(supervisor_spec["components"])==1
c=supervisor_spec["components"][0]
n=c["name"]
assert n=="run_script_env_gate_qa.py" and digest(data[n])==c["base_sha256"] and pins[n]==c["base_sha256"]
data[n]=phase_patch(data[n],c["replacements"])
assert digest(data[n])==c["candidate_sha256"]
replace("__main__.py",c["base_sha256"],c["candidate_sha256"])
print("MANUAL_SUPERVISOR_FORK_GUARD_COMPONENT_EXACT_PASS",flush=True)
# Delivery-scope candidate: core only; no optional ARM worker or vision entry.
for name,pin in [("embedded_vision_phase_qa.py","7e67cb30368e210e2af577c307be35493b47e1eccfc0ff56a8b3421fd9249742"),("objeto_worker_encoded_arm64_qa.b64","8f175c3d911d6a44f2c34bdf3f74fd35d258a3e0a1f92c166a49ab2a6ea30948")]:
    assert digest(data[name])==pin
    del data[name]
assert len(data)==19
print("MANUAL_CORE_ONLY_REMOVE_UNQUALIFIED_VISION_PASS",flush=True)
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
t("result=run_checked(l,package,maps,boot)","result=run_checked(l,package,maps,boot,ocr_assets=(data[\"ocr-eng.traineddata\"],data[\"ocr-LICENSE.txt\"]),vision_selected=False)")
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
# Independent root pin from previous exact envelope + new source deltas; fail before any candidate execution.
assert len(body)==2290585 and digest(body)=="5b6c7366e1e1c88e15a660de17ec38a6dac435bb59c6446458cda6d3606723dd"
assert len(script)==3061161 and digest(script)=="ede5a6d54900e9285a1100cac99a1bd25492774f3b3708bab754756856deeb63"
print("FINAL_MANUAL_INDEPENDENT_BYTE_PIN_PASS",len(script),digest(script),flush=True)
assert len(script)<=4*1024*1024
assert digest(script)!="76c23705f5b7fd9500f35116b7a754e0c02a4ef128dfc6a12134444954a39af1"
# New deterministic QA bundle: get its first digest from these exact inputs,
# preserve embedded validation and both actual native lifecycle gates.
compile(script,"<current-qa-ocr-entry>","exec")
target=lab/"current-manual-QA.py"
fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as f:f.write(script);f.flush();os.fsync(f.fileno())
(lab/"current-manual-QA.sha256").write_text(digest(script)+"\n")
assert digest(target.read_bytes())==(lab/"current-manual-QA.sha256").read_text().strip()
scope=runpy.run_path(str(target));assert scope["verified_payload"]()==data
# Test the immutable archive and exact member sizes; no user data or network.
q=subprocess.run([sys.executable,"-I",str(target),"--verificar-paquete"],capture_output=True,text=True,timeout=20)
assert q.returncode==0 and q.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR"
q=subprocess.run([sys.executable,"-I",str(target),"--abrir-vision"],capture_output=True,text=True,timeout=20)
assert q.returncode==2 and q.stdout.strip()=="QA: opción no reconocida. No se instaló nada." and not q.stderr
print("CORE_ONLY_VISION_MODE_REJECTED_PASS",flush=True)
q=subprocess.run([sys.executable,"-I",str(target),"--check"],capture_output=True,text=True,timeout=20)
assert q.returncode==1 and "comprobación no superada" in q.stdout
print("OCR_MANUAL_OFFLINE_BUNDLE_VERIFIED",len(script),digest(script),flush=True)
# Adapt exact native acceptance fixtures; preserve their original gates.
oldpins=("40a79323b1b4580ca823e16af0aa7ce3da10ea834289403e002b325bb0883a33","f22e1c67f30efb95ad436a08c955066a9d04ba05f50b8d98e208728e8b8016ad","b0dff20a1d47c845d860999d2dab4024bb3431c9dddc9e3f47394bc8bd0832f0")
newpins=(digest(script),msha,dsha)
for n,h in [("native_single_canonical_1205_qa.py","06c5c1ffb9333964932eb3f26f9b337a1f1a6a6e427ee2fe1a5359454ed05806"),("native_rollback_entry_1205_qa.py","180af94fc7ed150f4655aca55f8820312b95d9cf97d8b6d87045fb94b924ac3d")]:
    f=kit/n;src=f.read_bytes();assert digest(src)==h
    for oldpin,newpin in zip(oldpins,newpins):
        assert oldpin.encode() in src;src=src.replace(oldpin.encode(),newpin.encode())
    s=src.decode()
    def once(a,b):
        global s
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    if n.startswith("native_single"):
        once('            if rc!=0:\n                print("NATIVE_SINGLE_1205_TERMINAL",rc,screen,flush=True)','            if rc!=0 or code_map(root)!=maps["new"] or not verify_seal(root,maps["new"],"8.0.44"):\n                print("NATIVE_SINGLE_1205_TERMINAL",rc,screen,flush=True)')
        once("            # Selection of optional vision must not provision assets on cancellation.\n            rc,screen=terminal(\"CANCELAR\",\"--abrir-vision\")\n            assert rc==0 and \"69,3 MB\" in screen,(rc,screen)","            # Core-only scope rejects the removed mode without prompting or writing.\n            q=subprocess.run(cmd+[\"--abrir-vision\"],env=env_clean,capture_output=True,text=True,timeout=15)\n            assert q.returncode==2 and q.stdout.strip()==\"QA: opción no reconocida. No se instaló nada.\" and not q.stderr,(q.returncode,q.stdout,q.stderr)\n            assert not (root/\".luna_vision_local\").exists() and not (root/\"ocr-data\").exists()\n            assert code_map(root)==maps[\"old\"] and verify_seal(root,maps[\"old\"],\"8.0.43\")\n            assert b.inspect()[0]==\"legacy\" and not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()\n            assert old_adapter.observe(\"luna-automejora\")[\"start_id\"]==old_pid\n            assert cursor()==499 and all(p.read_bytes()==v for p,v in preserved.items())\n            print(\"NATIVE_CORE_ONLY_REMOVED_VISION_REJECTED_PASS\",flush=True)\n            # Ordinary interactive cancellation still must preserve the same state.\n            rc,screen=terminal(\"CANCELAR\")\n            assert rc==0 and \"Cancelado. No se modificó Luna.\" in screen,(rc,screen)")
        once('("python3.14","python3","python","sv","runsv")','("python3.14","python3","python","sv","runsv","tesseract")')
        once('        print("NATIVE_SINGLE_1205_CANONICAL_RUNTIME_PASS",flush=True)','        t=subprocess.run([str(original/"bin/tesseract"),"--list-langs"],env=env,capture_output=True,text=True,timeout=25)\n        assert t.returncode==0 and "eng" in t.stdout.splitlines(),(t.returncode,t.stdout,t.stderr)\n        print("NATIVE_REAL_TESSERACT_RUNTIME_LANGS_PASS",flush=True)\n        print("NATIVE_SINGLE_1205_CANONICAL_RUNTIME_PASS",flush=True)')
        once('created=[];stdlib=original/"lib/python3.14"','created=[];stdlib=original/"lib/python3.14";tessdata=original/"share/tessdata"\n    assert not os.path.lexists(tessdata)')
        once('        source_std=staged/"lib/python3.14"','        shutil.copytree(staged/"share/tessdata",tessdata)\n        assert digest(tessdata/"eng.traineddata")=="daa0c97d651c19fba3b25e81317cd697e9908c8208090c94c3905381c23fc047"\n        source_std=staged/"lib/python3.14"')
        once('        if stdlib.is_dir() and not stdlib.is_symlink():shutil.rmtree(stdlib)','        if tessdata.is_dir() and not tessdata.is_symlink():shutil.rmtree(tessdata)\n        if stdlib.is_dir() and not stdlib.is_symlink():shutil.rmtree(stdlib)')
        once('            assert not (root/".luna_vision_local").exists()\n            assert code_map(root)==maps["old"]','            assert not (root/".luna_vision_local").exists() and not (root/"ocr-data").exists()\n            assert code_map(root)==maps["old"]')
        once('            assert not (root/".luna_vision_local").exists()\n            new_adapter=','''            assert not (root/".luna_vision_local").exists()
            from provision_ocr_qa import check as verify_ocr
            assert verify_ocr(root/"ocr-data")
            # Real native OCR and rational calculator from the installed .44.
            probe = r"""import sys,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import luna_auditoria_capacidades as a
import luna_ocr as o
from luna_herramientas_v10 import calcular
from unittest.mock import patch
assert hashlib.sha256(a.imagen_ocr_prueba()).hexdigest()=="a4403c41d1f94f4767a50bea834da2ca15e522b83f744986c4eac4e23735b1a4"
assert calcular("(1/3)*3")=="1"
with patch.object(o.subprocess,"run",wraps=o.subprocess.run) as called:
    for modo in ("auto","linea"):
        assert "reconoció LUNA" in a._ocr_prueba(modo)
    assert sum("--tessdata-dir" in x.args[0] and "--oem" in x.args[0] for x in called.call_args_list)==2
print("NATIVE_REAL_TESSERACT_AND_RATIONAL_CALC_PASS")
# Verify new product guard in the actual Termux UID/runtimes. A variable
# raster with a legitimate symbol must still reach real Tesseract.
pnm=lambda v:b"P5\\n32 32\\n255\\n"+bytes([v])*1024
color=b"P6\\n32 32\\n255\\n"+bytes([100,20,45])*1024
for sample in (pnm(0),pnm(255),color):
    with patch.object(o.subprocess,"run",wraps=o.subprocess.run) as called:
        try:o.ocr_imagen(sample,modo="linea",idioma="eng")
        except ValueError as ex:assert "imagen uniforme" in str(ex)
        else:raise AssertionError("uniform image accepted")
        assert not any("--psm" in call.args[0] for call in called.call_args_list)
pixels=bytearray(b"\\xff"*(128*96))
for y in range(63,66):
    pixels[y*128+20:y*128+111]=b"\\x00"*91
symbol=b"P5\\n128 96\\n255\\n"+bytes(pixels)
assert not o._imagen_uniforme(symbol)
with patch.object(o.subprocess,"run",wraps=o.subprocess.run) as called:
    try:o.ocr_imagen(symbol,modo="linea",idioma="eng")
    except ValueError as ex:assert "imagen uniforme" not in str(ex)
    assert any("--psm" in call.args[0] for call in called.call_args_list)
print("NATIVE_OCR_UNIFORM_AND_SYMBOL_PASS")
"""
            q=subprocess.run([str(prefix/"bin/python"),"-I","-c",probe,str(root)],env=env_clean,capture_output=True,text=True,timeout=45)
            assert q.returncode==0 and "NATIVE_REAL_TESSERACT_AND_RATIONAL_CALC_PASS" in q.stdout and "NATIVE_OCR_UNIFORM_AND_SYMBOL_PASS" in q.stdout,(q.stdout,q.stderr)
            print(q.stdout.strip(),flush=True)
            new_adapter=''')
        once('                if all(t in text for t in ("último cálculo guardado","Faltan 6 €","56 €")):kind="budget_follow"','                if text=="Resultado local: 1":kind="math_fraction_1"\n                if all(t in text for t in ("último cálculo guardado","Faltan 6 €","56 €")):kind="budget_follow"')
        once('            assert all(p.read_bytes()==v for p,v in preserved.items())\n            print("NATIVE_SINGLE_1205_ACTUAL_CONTEXT_CORRECTION_THREE_PASS",flush=True)','            assert all(p.read_bytes()==v for p,v in preserved.items())\n            print("NATIVE_SINGLE_1205_ACTUAL_CONTEXT_CORRECTION_THREE_PASS",flush=True)\n            send_rows([row(505,"/calcular (1/3)*3")])\n            wait(lambda:cursor()==506 and records().count("math_fraction_1")==1,timeout=45)\n            print("NATIVE_ACTUAL_TELEGRAM_HANDLER_RATIONAL_1_PASS",flush=True)')
    else:
        once('entry.run_checked(l,package,maps,boot,ask=lambda _:"INSTALAR",screen=io.StringIO())','entry.run_checked(l,package,maps,boot,ask=lambda _:"INSTALAR",screen=io.StringIO(),ocr_assets=(payload["ocr-eng.traineddata"],payload["ocr-LICENSE.txt"]))')
        once('result=run_checked(l,package,map_bytes,boot,ask=lambda _:"RECUPERAR",screen=screen)','result=run_checked(l,package,map_bytes,boot,ask=lambda _:"RECUPERAR",screen=screen,ocr_assets=(payload["ocr-eng.traineddata"],payload["ocr-LICENSE.txt"]))')
        once('        assert code_map(root)==maps["new"] and b.inspect()[0]=="guarded"','        from provision_ocr_qa import check as verify_ocr\n        assert verify_ocr(root/"ocr-data")\n        assert code_map(root)==maps["new"] and b.inspect()[0]=="guarded"')
        once('        print("NATIVE_ROLLBACK_1205_ORIGINAL_RESTORED_SEAL_MODEL_PASS",flush=True)','        assert verify_ocr(root/"ocr-data")\n        print("NATIVE_ROLLBACK_OCR_CACHE_PRESERVED_PASS",flush=True)\n        print("NATIVE_ROLLBACK_1205_ORIGINAL_RESTORED_SEAL_MODEL_PASS",flush=True)')
    compile(s,n,"exec")
    if n.startswith("native_single"):
        import ast
        probes=[x.value.value for x in ast.walk(ast.parse(s)) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="probe" for y in x.targets) and isinstance(x.value,ast.Constant)]
        assert len(probes)==1 and isinstance(probes[0],str) and chr(0) not in probes[0]
        compile(probes[0],"<native-probe>", "exec")
        print("OCR_UNIFORM_NATIVE_PROBE_ARGV_STATIC_PASS",flush=True)
    (lab/n).write_text(s)
    print("OCR_NATIVE_FIXTURE_PIN",n,digest(s.encode()),flush=True)
assert code(old)==before and code(new)==after
