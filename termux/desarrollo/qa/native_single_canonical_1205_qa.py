"""Actual signed-package Python/runit under a disposable Termux app UID.
Exact .43 source, synthetic Telegram HTTP transport and fixture data.
Actual canonical single-file terminal entry, synthetic app and data only; no physical phone.
Signed loader fixture isolated to the disposable emulator, restored afterwards.
"""
import textwrap,contextlib,fcntl,hashlib,io,json,os,re,runpy,shutil,signal,stat,subprocess,sys,time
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
staged=base/"usr"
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
    lib=staged/"lib";dest=original/"lib"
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

@contextlib.contextmanager
def canonical_runtime():
    # Only the fresh signed-package emulator. No canonical package file
    # is replaced; duplicate name is a blocker. Staged libs are exposed
    # by the earlier verified/restorable loader fixture.
    created=[];stdlib=original/"lib/python3.14"
    assert not os.path.lexists(stdlib)
    try:
        for n in ("python3.14","python3","python","sv","runsv"):
            p=staged/"bin"/n;d=original/"bin"/n
            assert p.resolve(strict=True).is_relative_to(staged/"bin")
            assert not os.path.lexists(d)
            if p.is_symlink():os.symlink(os.readlink(p),d)
            else:
                shutil.copy2(p,d);assert digest(d)==digest(p)
            created.append(d)
        source_std=staged/"lib/python3.14"
        assert source_std.is_dir() and not source_std.is_symlink()
        shutil.copytree(source_std,stdlib,symlinks=True)
        env=dict(os.environ,HOME=str(base.parent),PREFIX=str(original),PATH=str(original/"bin")+":"+os.environ["PATH"])
        env.pop("LD_LIBRARY_PATH",None)
        q=subprocess.run([str(original/"bin/python"),"-I","-c","import sys,ctypes,sqlite3,pty; print(sys.prefix); assert sys.version_info[:3]==(3,14,11)"],env=env,capture_output=True,text=True,timeout=25)
        assert q.returncode==0 and q.stdout.strip()==str(original),(q.returncode,q.stdout,q.stderr)
        print("NATIVE_SINGLE_1205_CANONICAL_RUNTIME_PASS",flush=True)
        yield
    finally:
        # All paths here were absent on entry, and the fixture is disposable.
        if stdlib.is_dir() and not stdlib.is_symlink():shutil.rmtree(stdlib)
        for d in reversed(created):d.unlink()
        print("NATIVE_SINGLE_1205_CANONICAL_RUNTIME_RESTORED",flush=True)

def main():
    bundle=source/"single.py"
    assert bundle.is_file() and digest(bundle)=="7de94432341c9e86d1e5f4d054d05bed40c37268612317b2ac6deb3e7c57244e"
    r=subprocess.run([sys.executable,"-I",str(bundle),"--verificar-paquete"],capture_output=True,text=True,timeout=15)
    assert r.returncode==0 and r.stdout.strip()=="LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR"
    print("NATIVE_SINGLE_1205_VERIFIED_SNAPSHOT_PASS",flush=True)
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
    home=base.parent;prefix=original
    assert not os.path.lexists(home/"luna")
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
    (hook/"sitecustomize.py").write_text(textwrap.dedent(r'''
    import io,json,os,socket,sys,time,urllib.parse,urllib.request
    from pathlib import Path
    def deny(*a,**k):raise OSError("QA: no external network")
    socket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=deny
    root=Path(sys.argv[0]).resolve().parent
    lab=Path(os.environ["LUNA_QA_EVENT_ROOT"])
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
                if all(t in text for t in ("7 cajas","56 €","Faltan 6 €","No he comprado nada")):kind="budget_start"
                if all(t in text for t in ("último cálculo guardado","Faltan 6 €","56 €")):kind="budget_follow"
                if all(t in text for t in ("6 cajas","48 €","sobran 2 €")):kind="budget_correct"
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
    '''))
    services=prefix/"var/service";services.mkdir(parents=True,mode=0o700,exist_ok=True)
    os.environ["HOME"]=str(home);os.environ["PREFIX"]=str(prefix);os.environ["PATH"]=str(prefix/"bin")+":"+os.environ["PATH"]
    env=dict(os.environ,HOME=str(home),PREFIX=str(prefix),PYTHONPATH=str(hook),PYTHONDONTWRITEBYTECODE="1",LUNA_AUTOMEJORA_INTERVAL="60",LUNA_QA_EVENT_ROOT=str(base))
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
    tmp=prefix/"tmp";tmp.mkdir(mode=0o700,exist_ok=True)
    os.environ["TMPDIR"]=str(tmp)
    lock=(root/".luna_automejora.lock").open("a+");fcntl.flock(lock,fcntl.LOCK_EX)
    try:
        start("luna-telegram","telegram_luna.py"," 2>&1")
        start("luna-automejora","automejora_luna.py"," --daemon --no-notify")
        start("luna-keys","gestor_keys_luna.py"," servicio")
        def ready():
            l=layout(home,prefix,executable=str(prefix/"bin/python"))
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
        if True: # canonical loader fixture already active in outer scope
            env_clean={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LC_ALL") if k in os.environ}
            env_clean["PYTHONDONTWRITEBYTECODE"]="1"
            seed = textwrap.dedent(r"""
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
    """)
            q=subprocess.run([str(prefix/"bin/python"),"-I","-c",seed,str(root)],env=env_clean,capture_output=True,text=True,timeout=30)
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
            import pty,select,errno
            single=source/"single.py"
            assert digest(single)=="7de94432341c9e86d1e5f4d054d05bed40c37268612317b2ac6deb3e7c57244e"
            assert single.stat().st_mode&0o777==0o600
            # The actual independent entry, not a bypass of termux_layout().
            # Exercise its read-only check, then its PTY confirmation boundary.
            cmd=[str(prefix/"bin/python"),"-I",str(single)]
            q=subprocess.run(cmd+["--check"],env=env_clean,capture_output=True,text=True,timeout=45)
            assert q.returncode==0 and "BASE_43_COMPROBADA" in q.stdout,(q.returncode,q.stdout,q.stderr)
            print("NATIVE_SINGLE_1205_CANONICAL_CHECK_PASS",flush=True)
            def terminal(reply,mode="--abrir"):
                master,slave=pty.openpty()
                proc=None;data=bytearray();sent=False
                try:
                    proc=subprocess.Popen(cmd+[mode],stdin=slave,stdout=slave,stderr=slave,env=env_clean,start_new_session=True)
                    os.close(slave);slave=None
                    until=time.monotonic()+300
                    while time.monotonic()<until:
                        if select.select([master],[],[],.25)[0]:
                            try:chunk=os.read(master,4096)
                            except OSError as err:
                                if err.errno==errno.EIO:break
                                raise
                            if not chunk:break
                            data.extend(chunk)
                            if len(data)>65536:raise RuntimeError("excessive terminal output")
                            if not sent and b"Escribe INSTALAR" in data:
                                os.write(master,reply.encode()+b"\n");sent=True
                        elif proc.poll() is not None:break
                    rc=proc.wait(timeout=10)
                    assert sent,(rc,bytes(data).decode(errors="replace"))
                    return rc,bytes(data).decode(errors="replace")
                finally:
                    if slave is not None:os.close(slave)
                    os.close(master)
                    if proc is not None and proc.poll() is None:
                        proc.terminate();proc.wait(timeout=15)
            # Selection of optional vision must not provision assets on cancellation.
            rc,screen=terminal("CANCELAR","--abrir-vision")
            assert rc==0 and "69,3 MB" in screen,(rc,screen)
            assert not (root/".luna_vision_local").exists()
            assert code_map(root)==maps["old"] and verify_seal(root,maps["old"],"8.0.43")
            assert b.inspect()[0]=="legacy" and not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
            assert old_adapter.observe("luna-automejora")["start_id"]==old_pid
            assert cursor()==499 and all(p.read_bytes()==v for p,v in preserved.items())
            print("NATIVE_SINGLE_1205_PTY_CANCEL_PASS",flush=True)
            rc,screen=terminal("INSTALAR")
            if rc!=0:
                print("NATIVE_SINGLE_1205_TERMINAL",rc,screen,flush=True)
                for log in sorted((home/".luna_instalador_logs_qa").glob("*.log")):
                    print(log.name,"\n".join(log.read_text(errors="replace").splitlines()[-25:]),flush=True)
                raise AssertionError("canonical single entry failed")
            assert code_map(root)==maps["new"] and verify_seal(root,maps["new"],"8.0.44")
            assert b.inspect()[0]=="guarded" and not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
            assert cursor()==499 and all(p.read_bytes()==v for p,v in preserved.items())
            assert not (root/".luna_vision_local").exists()
            new_adapter=adapter_for(l);new_pid=new_adapter.observe("luna-automejora")["start_id"]
            assert new_pid!=old_pid
            assert all(not os.path.lexists(p/"down") for p in new_adapter.paths.values())
            print("NATIVE_SINGLE_1205_ACTUAL_UPDATE_SEAL_CURSOR_MODEL_PASS",flush=True)
            send_rows([row(500,"/version"),row(501,"17+35×2")])
            wait(lambda:cursor()==502 and records().count("version_new")==1 and records().count("math_87")==1,timeout=45)
            print("NATIVE_SINGLE_1205_ACTUAL_HANDLER_REPLY_87_PASS",flush=True)
            # Three actual handler turns, persisted in synthetic Telegram history.
            for i,text,event in ((502,"En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?","budget_start"),(503,"¿Y cuánto me falta?","budget_follow"),(504,"Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?","budget_correct")):
                send_rows([row(i,text)])
                wait(lambda:cursor()==i+1 and records().count(event)==1,timeout=40)
            assert all(p.read_bytes()==v for p,v in preserved.items())
            print("NATIVE_SINGLE_1205_ACTUAL_CONTEXT_CORRECTION_THREE_PASS",flush=True)
            q=subprocess.run([str(prefix/"bin/python"),"-I","-c",textwrap.dedent(r"""
    import sys
    from pathlib import Path
    sys.path.insert(0,sys.argv[1])
    from luna_herramientas_v10 import Herramientas
    from luna_objetivos import Objetivos
    root=Path(sys.argv[2])
    assert "old native task" in Herramientas(root).comando("/tareas","")
    assert "borrador" in Objetivos(root).estado("1")
    """),str(source/"exact43"),str(root)],env=env_clean,capture_output=True,text=True,timeout=25)
            assert q.returncode==0,(q.returncode,q.stderr)
            def completed():
                try:
                    d=json.loads((root/"estado_automejora.json").read_text())
                    return d if d.get("version_luna")=="8.0.44" else None
                except (OSError,ValueError):return None
            report=wait(completed,timeout=240)
            assert report["agentes"]["verificacion"]!="pruebas FALLARON",report["verificacion"]
            assert new_adapter.observe("luna-automejora")["start_id"]==new_pid
            assert all(p.read_bytes()==v for p,v in preserved.items())
            print("NATIVE_SINGLE_1205_REAL_AUTOMEJORA_CYCLE_PASS",flush=True)
    finally:
        for n,p in sup.items():
            subprocess.run([str(prefix/"bin/sv"),"exit",str(services/n)],capture_output=True,timeout=10)
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=5)
        lock.close()
        assert all(p.poll() is not None for p in sup.values())
    print("NATIVE_ENTRY_FIXTURE_CLOSED",flush=True)
    
with loader_fixture(),canonical_runtime():
    main()
