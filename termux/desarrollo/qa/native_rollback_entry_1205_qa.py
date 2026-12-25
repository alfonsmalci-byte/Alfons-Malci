"""Actual signed-package Python/runit under a disposable Termux app UID.
Exact .43 source, synthetic Telegram HTTP transport and fixture data.
Actual native interrupted lifecycle, synthetic app and data only; no physical phone.
Signed loader fixture isolated to the disposable emulator, restored afterwards.
"""
import contextlib,fcntl,hashlib,io,json,os,re,runpy,shutil,signal,stat,subprocess,sys,time
from pathlib import Path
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
bundle=source/"single.py"
assert bundle.is_file() and hashlib.sha256(bundle.read_bytes()).hexdigest()=="40a79323b1b4580ca823e16af0aa7ce3da10ea834289403e002b325bb0883a33"
r=subprocess.run([sys.executable,"-I",str(bundle),"--verificar-paquete"],capture_output=True,text=True,timeout=15)
assert r.returncode==0 and r.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR"
print("NATIVE_ROLLBACK_1205_VERIFIED_SNAPSHOT_PASS",flush=True)
r=subprocess.run([sys.executable,"-I",str(bundle),"--check"],capture_output=True,text=True,timeout=15)
assert r.returncode==1 and "comprobación no superada" in r.stdout
print("NATIVE_ENTRY_STAGED_PREFIX_NOT_PRODUCTION_PASS",flush=True)
scope=runpy.run_path(str(bundle));payload=scope["verified_payload"]()
sys.meta_path.insert(0,scope["VerifiedModules"](payload))
from manual_entry_preflight_qa import layout,adapter_for,preflight,inspect_locked,existing_lock,maps_from_bytes
from manual_gate_qa import LOCK
from manual_entry_runner_qa import run_checked
from manual_lifecycle_qa import JOURNAL,ORIGINAL
from boot_guard_install_qa import BootProtection
from manual_integrated_941_qa import code_map,verify_seal
from runit_identity_strict_qa import consumer_lock
map_bytes=payload["manual_1126_installed_maps.json"]
package=payload["delta.literal"].decode()
boot=payload["old_boot_qa.sh"]
assert hashlib.sha256(map_bytes).hexdigest()=="f22e1c67f30efb95ad436a08c955066a9d04ba05f50b8d98e208728e8b8016ad"
assert hashlib.sha256(package.encode()).hexdigest()=="b0dff20a1d47c845d860999d2dab4024bb3431c9dddc9e3f47394bc8bd0832f0"
maps=maps_from_bytes(map_bytes)
home=base/"home";home.mkdir(mode=0o700)
prefix=base/"usr"
root=home/"luna";shutil.copytree(source/"exact43",root,ignore=shutil.ignore_patterns("__pycache__"))
assert code_map(root)==maps["old"]
seal=root/".luna_last_good";seal.mkdir(mode=0o700)
for n in maps["old"]:shutil.copy2(root/n,seal/n)
(seal/"manifest.json").write_text(json.dumps({"version":"8.0.43","files":maps["old"]}))
assert verify_seal(root,maps["old"],"8.0.43")
values={".env":"BRAVE_SEARCH_API_KEY=SYNTHETIC_BRAVE_QA\nTELEGRAM_TOKEN=123:SYNTHETIC_TELEGRAM_QA\nGROQ_API_KEY=SYNTHETIC_GROQ_QA\n", ".telegram_owner":"123\n","memoria_telegram.json":'{"123":[]}',"memoria.json":'{"synthetic":"history"}'}
for n,v in values.items():
    p=root/n;p.write_text(v);p.chmod(0o600)
(root/LOCK).touch(mode=0o600)
hook=base/"hook";hook.mkdir(mode=0o700)
(hook/"sitecustomize.py").write_text(r'''
import io,json,os,socket,sys,time,urllib.parse,urllib.request
from pathlib import Path
def deny(*a,**k):raise OSError("QA: no external network")
socket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=deny
root=Path(sys.argv[0]).resolve().parent
lab=root.parent.parent
def event(kind):
    fd=os.open(lab/"events.jsonl",os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
    try:os.write(fd,(json.dumps({"event":kind})+"\n").encode())
    finally:os.close(fd)
def body_of(req):
    if req.data and not req.data.startswith(b"{"):
        x={k:v[-1] for k,v in urllib.parse.parse_qs(req.data.decode()).items()}
        if "offset" in x:x["offset"]=int(x["offset"])
        return x
    return json.loads(req.data or b"{}")
class Reply(io.BytesIO):
    status=200
    def getcode(self):return self.status
def synthetic(req,*a,**k):
    u=urllib.parse.urlsplit(req.full_url)
    if u.hostname=="api.telegram.org":
        m=u.path.rsplit("/",1)[-1]
        if m=="getMe":return Reply(b'{"ok":true,"result":{"id":123,"is_bot":true,"username":"qa_bot"}}')
        if m=="getUpdates":
            time.sleep(.2)
            reqs=lab/"requests.json"; a=lab/"ack.json"
            rows=json.loads(reqs.read_text()) if reqs.is_file() else []
            ack=set(json.loads(a.read_text())) if a.is_file() else set()
            offset=body_of(req).get("offset")
            if offset is not None:
                after=ack|{r["update_id"] for r in rows if r["update_id"]<offset}
                if after!=ack:
                    t=a.with_suffix(".tmp");t.write_text(json.dumps(sorted(after)));os.replace(t,a);ack=after
            return Reply(json.dumps({"ok":True,"result":[r for r in rows if r["update_id"] not in ack]}).encode())
        if m=="sendMessage":
            text=body_of(req).get("text","")
            kind="version_old" if "Núcleo Sabiduría instalado: 8.0.43" in text else "version_new" if "Núcleo Sabiduría instalado: 8.0.44" in text else "math_87" if text=="Cálculo local: 87" else "notice"
            event(kind)
            return Reply(b'{"ok":true,"result":{"message_id":1,"chat":{"id":123}}}')
        if m=="getMyCommands":return Reply(b'{"ok":true,"result":[]}')
        if m in ("deleteWebhook","setMyCommands","sendChatAction","sendMessage"):return Reply(b'{"ok":true,"result":true}')
    if u.hostname=="api.search.brave.com" and u.path=="/res/v1/web/search":return Reply(b"{}")
    if u.hostname=="api.groq.com" and u.path=="/openai/v1/models":return Reply(b"{}")
    raise AssertionError("unexpected synthetic request")
class Opener:
    def open(self,req,*a,**k):return synthetic(req,*a,**k)
urllib.request.urlopen=synthetic
urllib.request.build_opener=lambda *a,**k:Opener()
''')
services=prefix/"var/service";services.mkdir(parents=True,mode=0o700,exist_ok=True)
os.environ["HOME"]=str(home);os.environ["PREFIX"]=str(prefix)
env=dict(os.environ,HOME=str(home),PREFIX=str(prefix),PYTHONPATH=str(hook),PYTHONDONTWRITEBYTECODE="1",LUNA_AUTOMEJORA_INTERVAL="60")
sup={}
def start(name, script, args):
    p=services/name;p.mkdir(mode=0o700)
    run=p/"run"
    run.write_text("#!"+str(prefix/"bin/sh")+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" -u "$HOME/luna/'+script+'"'+args+'\n')
    run.chmod(0o700)
    sup[name]=subprocess.Popen([str(prefix/"bin/runsv"),str(p)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def wait(fn,timeout=75):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (OSError,ValueError,RuntimeError,KeyError):pass
        time.sleep(.25)
    raise RuntimeError("native fixture not ready")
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
tmp=prefix/"tmp";tmp.mkdir(mode=0o700,exist_ok=True)
os.environ["TMPDIR"]=str(tmp)
lock=(root/".luna_automejora.lock").open("a+");fcntl.flock(lock,fcntl.LOCK_EX)
try:
    start("luna-telegram","telegram_luna.py"," 2>&1")
    start("luna-automejora","automejora_luna.py"," --daemon --no-notify")
    start("luna-keys","gestor_keys_luna.py"," servicio")
    def ready():
        l=layout(home,prefix,executable=sys.executable)
        supv=adapter_for(l)
        states={n:supv.observe(n) for n in sup}
        return l if all(s["state"]=="running" and not s["marker"] for s in states.values()) and consumer_lock(root/".luna_telegram.lock",states["luna-telegram"]["pid"]) and l.state.is_file() else None
    l=wait(ready)
    before={n:(root/n).read_bytes() for n in values}
    assert preflight(l,package,map_bytes,boot)=="BASE_43_COMPROBADA"
    assert code_map(root)==maps["old"] and all((root/n).read_bytes()==v for n,v in before.items())
    print("NATIVE_ENTRY_EXACT43_REAL_RUNIT_GATE_PASS",flush=True)
    # Negative cases are only synthetic fixture files, restored locally.
    with existing_lock(root):
        try:preflight(l,package,map_bytes,boot)
        except BlockingIOError:pass
        else:raise AssertionError("busy lock accepted")
    p=root/"unexpected.py";p.write_text("raise AssertionError('not executed')")
    try:
        try:preflight(l,package,map_bytes,boot)
        except RuntimeError:pass
        else:raise AssertionError("unknown code accepted")
    finally:p.unlink()
    assert preflight(l,package,map_bytes,boot)=="BASE_43_COMPROBADA"
    assert all((root/n).read_bytes()==v for n,v in before.items())
    print("NATIVE_ENTRY_READONLY_REJECTION_AND_PRESERVATION_PASS",flush=True)
    # Complete update only in this disposable app; real code, real runit,
    # synthetic Telegram transport and files, actual original motor.
    def records():
        p=base/"events.jsonl"
        try:return [json.loads(x)["event"] for x in p.read_text().splitlines()]
        except (OSError,ValueError):return []
    def send_rows(rows):
        p=base/"requests.json";t=p.with_suffix(".tmp")
        t.write_text(json.dumps(rows));os.replace(t,p)
    def row(i,text):
        return {"update_id":i,"message":{"message_id":i,"date":1790000000+i,"chat":{"id":123,"type":"private"},"from":{"id":123,"is_bot":False},"text":text}}
    def cursor():
        try:return int((root/"memoria_telegram_offset.json").read_text())
        except (OSError,ValueError):return -1
    send_rows([row(498,"/version")])
    wait(lambda:cursor()==499 and records().count("version_old")==1,timeout=25)
    with loader_fixture():
        env_clean={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LC_ALL") if k in os.environ}
        env_clean["PYTHONDONTWRITEBYTECODE"]="1"
        seed = r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_cognicion import PlanesLocales
from luna_objetivos import Objetivos
from luna_herramientas_v10 import Herramientas
from luna_cerebro_local import fijar_modo,_seleccionar,carpeta,MODELOS
from luna_curiosidad import Curiosidad
root=Path(sys.argv[1])
PlanesLocales(root).crear("Old native fixture plan | calcular 3*4")
Objetivos(root).crear("calcular 2+3")
Herramientas(root).comando("/tarea","old native task")
Curiosidad(root).agregar("pausa")
fijar_modo("nube");_seleccionar("4b")
p=carpeta()/MODELOS["4b"];p.write_bytes(b"synthetic durable model, never executable");p.chmod(0o600)
"""
        q=subprocess.run([sys.executable,"-I","-c",seed,str(root)],env=env_clean,capture_output=True,text=True,timeout=30)
        assert q.returncode==0,(q.returncode,q.stderr)
        model=home/".luna-local/Qwen3-4B-Instruct-2507-Q3_K_M.gguf"
        assert model.is_file()
        preserved={p:p.read_bytes() for p in (root/".env",root/".telegram_owner",root/"memoria.json",model,home/".luna-local/modo",home/".luna-local/modelo")}
        b=BootProtection(home,boot);b.boot.mkdir(parents=True,mode=0o700);b.path.write_bytes(boot);b.path.chmod(0o700)
        assert b.inspect()[0]=="legacy"
        old_adapter=adapter_for(l);old_pid=old_adapter.observe("luna-automejora")["start_id"]
        # The fixture initially held this lock only to prevent unrelated QA
        # while checking source identity. The real motor must acquire it.
        fcntl.flock(lock,fcntl.LOCK_UN)
        # Crash only the disposable installer child, after the exact
        # original motor has written new code and restarted all held services.
        worker=r"""
import hashlib,os,sys,runpy,io
from pathlib import Path
assert os.getuid()>=10000 and sys.flags.isolated
bundle=Path(sys.argv[1]).resolve(strict=True)
base=Path(sys.argv[2]).resolve(strict=True)
assert bundle==base/"native-entry/single.py" and base.name=="luna-qa"
assert hashlib.sha256(bundle.read_bytes()).hexdigest()=="40a79323b1b4580ca823e16af0aa7ce3da10ea834289403e002b325bb0883a33"
assert base.parent==Path("/data/data/com.termux/files/home").resolve(strict=True)
scope=runpy.run_path(str(bundle));payload=scope["verified_payload"]()
sys.meta_path.insert(0,scope["VerifiedModules"](payload))
import manual_entry_runner_qa as entry
from manual_entry_preflight_qa import layout
package=payload["delta.literal"].decode()
maps=payload["manual_1126_installed_maps.json"]
boot=payload["old_boot_qa.sh"]
original=entry.integrated
def checkpoint(stage):
    if stage=="ready:luna-keys":
        # UI redirects stdout/stderr into a private log. Record the
        # reached checkpoint independently, before the deliberate death.
        marker=base/"fixture-checkpoint"
        fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as f:
            f.write(b"ready:luna-keys\n");f.flush();os.fsync(f.fileno())
        fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
        os._exit(79)
def with_checkpoint(*args,**kwargs):
    return original(*args,**kwargs,checkpoint=checkpoint)
entry.integrated=with_checkpoint
l=layout(base/"home",base/"usr",executable=sys.executable)
print(entry.run_checked(l,package,maps,boot,ask=lambda _:"INSTALAR",screen=io.StringIO()),flush=True)
raise AssertionError("checkpoint not reached")
"""
        q=subprocess.run([sys.executable,"-I","-c",worker,str(bundle),str(base)],env=env_clean,capture_output=True,text=True,timeout=240)
        if q.returncode!=79:
            print("NATIVE_ROLLBACK_CHILD",q.returncode,q.stdout,q.stderr,flush=True)
            for log in sorted((home/".luna_instalador_logs_qa").glob("*.log")):
                print(log.name,"\n".join(log.read_text(errors="replace").splitlines()[-25:]),flush=True)
            raise AssertionError("native interruption did not reach checkpoint")
        marker=base/"fixture-checkpoint"
        st=marker.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_mode&0o777==0o600
        assert marker.read_bytes()==b"ready:luna-keys\n"
        print("NATIVE_ROLLBACK_1205_CHILD_CHECKPOINT",flush=True)
        assert (root/JOURNAL).is_file() and (root/ORIGINAL).is_file()
        assert code_map(root)==maps["new"] and b.inspect()[0]=="guarded"
        held=adapter_for(l)
        assert all((p/"down").is_file() for p in held.paths.values())
        assert cursor()==499 and all(p.read_bytes()==v for p,v in preserved.items())
        # New Telegram manages its process lock but must not acknowledge
        # messages during the interrupted installation. Queue a new update.
        send_rows([row(499,"/version")])
        time.sleep(3)
        assert cursor()==499 and records().count("version_new")==0
        assert 499 not in json.loads((base/"ack.json").read_text())
        assert preflight(l,package,map_bytes,boot)=="RECUPERACION_COMPROBABLE"
        print("NATIVE_ROLLBACK_1205_INTERRUPTED_NEW_CODE_HELD_PASS",flush=True)
        # Actual original motor recovery through the unmodified entry runner,
        # after child death. The fixture never invokes the production channel.
        screen=io.StringIO()
        result=run_checked(l,package,map_bytes,boot,ask=lambda _:"RECUPERAR",screen=screen)
        if result!="restored":
            print("NATIVE_ROLLBACK_RESULT",result,screen.getvalue(),flush=True)
            for log in sorted((home/".luna_instalador_logs_qa").glob("*.log")):
                print(log.name,"\n".join(log.read_text(errors="replace").splitlines()[-25:]),flush=True)
            raise AssertionError("native original recovery failed")
        assert code_map(root)==maps["old"] and verify_seal(root,maps["old"],"8.0.43")
        assert b.inspect()[0]=="guarded" and not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
        assert all(p.read_bytes()==v for p,v in preserved.items())
        restored=adapter_for(l)
        states={n:restored.observe(n) for n in sup}
        assert all(x["state"]=="running" and not x["marker"] for x in states.values())
        assert all(not os.path.lexists(p/"down") for p in restored.paths.values())
        assert consumer_lock(root/".luna_telegram.lock",states["luna-telegram"]["pid"])
        assert states["luna-automejora"]["start_id"]!=old_pid
        print("NATIVE_ROLLBACK_1205_ORIGINAL_RESTORED_SEAL_MODEL_PASS",flush=True)
        wait(lambda:cursor()==500 and records().count("version_old")==2,timeout=45)
        assert records().count("version_new")==0
        print("NATIVE_ROLLBACK_1205_OLD_HANDLER_CURSOR_PASS",flush=True)
        q=subprocess.run([sys.executable,"-I","-c",r"""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from luna_herramientas_v10 import Herramientas
from luna_objetivos import Objetivos
root=Path(sys.argv[2])
assert "old native task" in Herramientas(root).comando("/tareas","")
assert "borrador" in Objetivos(root).estado("1")
""",str(source/"exact43"),str(root)],env=env_clean,capture_output=True,text=True,timeout=25)
        assert q.returncode==0,(q.returncode,q.stderr)
        assert all(p.read_bytes()==v for p,v in preserved.items())
        assert preflight(l,package,map_bytes,boot)=="BASE_43_COMPROBADA"
        print("NATIVE_ROLLBACK_1205_OLD_SQLITE_ENTRY_PASS",flush=True)
finally:
    for n,p in sup.items():
        subprocess.run([str(prefix/"bin/sv"),"exit",str(services/n)],capture_output=True,timeout=10)
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
    lock.close()
    assert all(p.poll() is not None for p in sup.values())
print("NATIVE_ENTRY_FIXTURE_CLOSED",flush=True)
