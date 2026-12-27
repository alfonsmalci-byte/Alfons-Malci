"""QA ONLY: actual candidate component guard; exact frozen input, synthetic faults.

Pass the already verified QA manual, public 42 source .b64, and public 43
installer as separate files. Reconstruct only synthetic old112 fixtures.
Real pinned motor.apply, actual seal writer, Lifecycle, integrated/UI and
entry inspection; supervisor, consumer-lock and resource probes are stubs.
Skip duplicated unit-test verification in this focused fault injection
(two explicit verifier stubs); no provider, actual services or release.
"""
import ast,base64,hashlib,io,json,os,re,shutil,socket,stat,subprocess,sys,tarfile,tempfile,types,zipfile
from pathlib import Path
assert sys.flags.isolated
sys.dont_write_bytecode=True
def sha(x):return hashlib.sha256(x).hexdigest()
def pinned(p,h,maxsize):
    p=Path(p)
    assert p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=maxsize
    b=p.read_bytes()
    assert sha(b)==h
    return b
MANUAL="8db8bfbee00285f06abc1d5a262c019323543b8295a68eb9e440e5b8c62953eb"
MOTOR="2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e"
OUTER="dc7688e99f2bb422a07fa05a7b6d64db1a03673af5bc8a758a4e67b44909a858"
FLAT="344b8373dedaf68bf92f8324c5332a058bf6307d86c857bd9027f3d23b0c1716"
DELTA="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
CASES=("control","pre_start_extra","extra","unchanged","late_extra")
PATCH=json.loads("{\"schema\":1,\"manual_sha256\":\"8db8bfbee00285f06abc1d5a262c019323543b8295a68eb9e440e5b8c62953eb\",\"components\":[{\"name\":\"manual_lifecycle_qa.py\",\"base_sha256\":\"347beff76a92d51391e1f14ff4d170d695b0c16dc89216c04872351cd09b35ce\",\"candidate_sha256\":\"e2e4180e2b8c898127964b5852c2beaa3ebea2c4c0d2b12164f9abc0cb65ba95\",\"replacements\":[[\"def __init__(self,motor,root,package,supervisor,checkpoint=lambda stage:None):\",\"def __init__(self,motor,root,package,supervisor,checkpoint=lambda stage:None,*,phase_verifier=None):\"],[\"        self.j=None\\n    def _phase(self):\",\"        self.j=None\\n        if phase_verifier is not None and not callable(phase_verifier):raise RuntimeError(\\\"verificador completo inválido\\\")\\n        self.phase_verifier=phase_verifier\\n    def _require_phase_verifier(self):\\n        if not callable(self.phase_verifier):raise RuntimeError(\\\"verificador completo requerido\\\")\\n    def _verify_complete(self,phase):\\n        self._require_phase_verifier()\\n        if phase not in {\\\"old\\\",\\\"new\\\"} or self.phase_verifier(phase) is not True:raise RuntimeError(\\\"código o sello completo no coincide; recuperación conservada\\\")\\n    def _phase(self):\"],[\"        if self._phase()!=\\\"old\\\":raise RuntimeError(\\\"base no coincide\\\")\",\"        if self._phase()!=\\\"old\\\":raise RuntimeError(\\\"base no coincide\\\")\\n        self._verify_complete(\\\"old\\\")\"],[\"        for n in (WATCHER,*MAINS):\\n\",\"        self._require_phase_verifier()\\n        for n in (WATCHER,*MAINS):\\n\"],[\"        if phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"código parcial: no iniciar\\\")\",\"        if phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"código parcial: no iniciar\\\")\\n        self._verify_complete(phase)\"],[\"            self._call(\\\"up\\\",n)\",\"            self._verify_complete(phase)\\n            self._call(\\\"up\\\",n)\"],[\"            self.checkpoint(\\\"ready:\\\"+n)\\n    @contextlib.contextmanager\",\"            self.checkpoint(\\\"ready:\\\"+n)\\n        # Original motor removes its journal only after this hook returns.\\n        self._verify_complete(phase)\\n    @contextlib.contextmanager\"],[\"        if os.path.lexists(self.original) or phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"transacción sin cerrar\\\")\",\"        if os.path.lexists(self.original) or phase not in {\\\"old\\\",\\\"new\\\"}:raise RuntimeError(\\\"transacción sin cerrar\\\")\\n        self._verify_complete(phase)\"],[\"                self._marker(n).unlink();sync_dir(self._marker(n).parent)\",\"                self._verify_complete(phase)\\n                got=self._check(n)\\n                if not got[\\\"marker\\\"] or got[\\\"state\\\"]!=\\\"running\\\" or self.j[\\\"ready\\\"].get(n)!=self._ready_record(got,phase):raise RuntimeError(\\\"pausa o recarga cambió \\\"+n)\\n                self._marker(n).unlink();sync_dir(self._marker(n).parent)\"],[\"        if read_private(self.path)!=json.dumps(self.j,sort_keys=True,separators=(\\\",\\\",\\\":\\\")).encode():raise RuntimeError(\\\"registro cambió\\\")\",\"        self._verify_complete(phase)\\n        if os.path.lexists(self.original):raise RuntimeError(\\\"diario original reapareció\\\")\\n        if read_private(self.path)!=json.dumps(self.j,sort_keys=True,separators=(\\\",\\\",\\\":\\\")).encode():raise RuntimeError(\\\"registro cambió\\\")\"],[\"    def recover(self):\\n        self.load()\",\"    def recover(self):\\n        self._require_phase_verifier()\\n        self.load()\"],[\"    def begin(self):\\n\",\"    def begin(self):\\n        self._require_phase_verifier()\\n\"],[\"    def start(self):\\n\",\"    def start(self):\\n        self._require_phase_verifier()\\n\"],[\"    def finish(self):\\n\",\"    def finish(self):\\n        self._require_phase_verifier()\\n\"]]},{\"name\":\"manual_integrated_941_qa.py\",\"base_sha256\":\"3d6dc707adbe6e576fc4731954a70453d21a5570aa337aa9c2b4efd9587ad78a\",\"candidate_sha256\":\"bcb95914f12bfe2bb21e608749e05ad0cf9a0cd5ac6fbc9a58eb04a41c710c40\",\"replacements\":[[\"        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint)\",\"        def verify_complete_phase(phase):\\n            # Descriptor phase alone is insufficient to release services or journals.\\n            # Only use complete raw maps at stable old/new boundaries, never mid-restore.\\n            if phase not in (\\\"old\\\",\\\"new\\\"):return False\\n            expected,version=(old,\\\"8.0.43\\\") if phase==\\\"old\\\" else (new,TARGET)\\n            if code_map(root)!=expected or not verify_seal(root,expected,version) or not verify_optional_previous(root):return False\\n            if boot.inspect()[0] not in (\\\"guarded\\\",\\\"absent\\\"):return False\\n            if phase==\\\"new\\\" and not verify_ocr(root/\\\"ocr-data\\\"):return False\\n            if phase==\\\"new\\\" and vision_selected and not verify_exact_assets(root):return False\\n            return True\\n        lifecycle=Lifecycle(motor,root,package,supervisor,checkpoint,phase_verifier=verify_complete_phase)\"]]}]}")
def literal_assignment(raw,name):
    n=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name]
    assert len(n)==1
    return ast.literal_eval(n[0].value)
def source_inputs(manual,b64,p43):
    raw=pinned(manual,MANUAL,4*1024*1024);assert len(raw)==3071339
    pins=literal_assignment(raw,"PINS")
    zbytes=base64.b64decode(literal_assignment(raw,"PAYLOAD"),validate=True)
    assert sha(zbytes)==literal_assignment(raw,"PAYLOAD_SHA")==OUTER
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        info=z.infolist()
        assert len(info)==len(pins)==21 and len(set(z.namelist()))==21 and set(z.namelist())==set(pins)
        assert all(i.create_system==3 and stat.S_ISREG(i.external_attr>>16) and stat.S_IMODE(i.external_attr>>16)==0o600 for i in info)
        payload={n:z.read(n) for n in z.namelist()}
    assert all(sha(payload[n])==h for n,h in pins.items())
    assert sha(payload["manual_1126_installed_maps.json"])==FLAT and sha(payload["delta.literal"])==DELTA
    assert PATCH["manual_sha256"]==MANUAL
    for component in PATCH["components"]:
        n=component["name"]
        assert sha(payload[n])==component["base_sha256"]
        src=payload[n].decode()
        for before,after in component["replacements"]:
            assert src.count(before)==1
            src=src.replace(before,after,1)
        assert sha(src.encode())==component["candidate_sha256"]
        compile(src,n,"exec")
        payload[n]=src.encode()
    maps=json.loads(payload["manual_1126_installed_maps.json"])
    assert len(maps["old"])==112 and len(maps["new"])==204
    archive=base64.b64decode(Path(b64).read_bytes())
    assert sha(archive)=="b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124"
    with tarfile.open(fileobj=io.BytesIO(archive),mode="r:gz") as t:
        members=t.getmembers()
        assert len(members)==109 and len({m.name for m in members})==109
        assert all(m.isfile() and re.fullmatch(r"[A-Za-z0-9_]+\.py",m.name) and m.size<=2*1024*1024 for m in members)
        old42={m.name:t.extractfile(m).read() for m in members}
    assert sha(old42["luna_actualizador_motor.py"])==MOTOR
    package43=literal_assignment(pinned(p43,"fbfee71efbcc6c60b33a67fc7d2d3b0ae9348bc227b6b84652ce4824b7732fc8",128*1024),"PACKAGE")
    assert sha(package43.encode())=="16d285105c5d95346efc58d2e042ad60463c28e0756e03e45bf6a1462477bd20"
    return payload,maps,old42,package43
def write(p,b,mode=0o600):
    assert not p.exists() and not p.is_symlink()
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as f:f.write(b)
    p.chmod(mode)
def deny_network(*a,**k):raise RuntimeError("QA NETWORK DENIED")
def one(case,manual,b64,p43):
    assert case in CASES
    payload,maps,old42,package43=source_inputs(manual,b64,p43)
    desc=next(iter(literal_assignment(payload["delta.literal"],"BASES").values()))
    assert len(desc)==149
    stable=next(n for n in sorted(maps["old"]) if n.startswith("test_") and n not in desc and maps["new"].get(n)==maps["old"][n])
    with tempfile.TemporaryDirectory(prefix="luna-closure-boundary-qa-") as t:
        base=Path(t).resolve();home=base/"home";prefix=base/"usr";comp=base/"components"
        for p in (home,prefix,comp):p.mkdir(mode=0o700)
        root=home/"luna";root.mkdir(mode=0o700)
        binp=prefix/"bin";binp.mkdir(mode=0o700)
        var=prefix/"var";var.mkdir(mode=0o700)
        srv=var/"service";srv.mkdir(mode=0o700)
        write(binp/"sv",b"#!/bin/sh\nexit 97\n",0o700)
        # Entire environment is a synthetic copy. Never copy a real installation.
        os.environ.clear()
        os.environ.update(HOME=str(home),PREFIX=str(prefix),TMPDIR=str(base),PATH=str(binp)+":/usr/bin:/bin",LANG="C.UTF-8",PYTHONDONTWRITEBYTECODE="1")
        socket.socket.connect=deny_network;socket.socket.connect_ex=deny_network
        socket.create_connection=deny_network;socket.getaddrinfo=deny_network
        for n,b in old42.items():write(root/n,b)
        motor_stage=types.ModuleType("exact42_stage")
        exec(compile(old42["luna_actualizador_motor.py"],"<pinned-motor>","exec"),motor_stage.__dict__)
        motor_stage.BASES=literal_assignment(package43,"BASES")
        for n,v in motor_stage.preparar(root).items():
            (root/n).write_text(v,encoding="utf-8")
            (root/n).chmod(0o600)
        for n,b in payload.items():
            if n.endswith(".py") and n!="__main__.py":write(comp/n,b)
        sys.path.insert(0,str(comp))
        import manual_entry_runner_qa as entry
        import manual_entry_preflight_qa as pre
        import manual_integrated_941_qa as integ
        from manual_lifecycle_qa import Lifecycle,JOURNAL,ORIGINAL,NAMES
        assert integ.code_map(root)==maps["old"]
        seal=root/".luna_last_good";seal.mkdir(mode=0o700)
        for n in maps["old"]:shutil.copy2(root/n,seal/n)
        write(seal/"manifest.json",json.dumps({"version":"8.0.43","files":maps["old"]}).encode())
        assert integ.verify_seal(root,maps["old"],"8.0.43")
        write(root/".luna_canal.lock",b"")
        write(root/".env",b"SYNTHETIC_OWNED_DATA=unchanged\n")
        write(root/"model-qa.bin",b"synthetic model data\n")
        preserved={n:(root/n).read_bytes() for n in (".env","model-qa.bin")}
        conf=home/".config"/"luna";conf.mkdir(parents=True,mode=0o700)
        state=conf/"estado_keys.json";write(state,b"{}")
        boot=payload["old_boot_qa.sh"]
        b=integ.BootProtection(home,boot)
        b.boot.mkdir(parents=True,mode=0o700);write(b.path,boot,0o700)
        class StubSupervisor:
            """No actual processes. Simulate only service status and readiness."""
            class Transient(Exception):pass
            def __init__(self):
                self.paths={n:srv/n for n in NAMES}
                self.pid={n:100+i for i,n in enumerate(NAMES)}
                self.seq=0
                self.ready_events=[]
                self.running={n:True for n in NAMES}
                self.start={n:f"00000000-0000-0000-0000-000000000000:{100+i}" for i,n in enumerate(NAMES)}
                for p in self.paths.values():p.mkdir(mode=0o700)
            def observe(self,n):
                return {"state":"running" if self.running[n] else "down","pid":self.pid[n],"start_id":self.start[n],"run_hash":"a"*64,"marker":(self.paths[n]/"down").is_file()}
            def call(self,op,n):
                assert op in ("up","down")
                assert self.observe(n)["marker"]
                self.running[n]=op=="up"
                if op=="up":
                    self.seq+=1;self.pid[n]=200+self.seq
                    self.start[n]=f"00000000-0000-0000-0000-000000000000:{200+self.seq}"
                return types.SimpleNamespace(returncode=0,stdout="",stderr="")
            def ready(self,n,old_pid,phase):
                assert phase in ("old","new") and self.observe(n)["marker"]
                self.ready_events.append((n,phase))
                return self.running[n] and self.pid[n]!=old_pid
            def raw_status(self,n):
                return types.SimpleNamespace(returncode=0,stdout="run: synthetic\n" if self.running[n] else "down: synthetic\n",stderr="")
        sup=StubSupervisor()
        resources=types.SimpleNamespace(memoria_kb=lambda:{"MemAvailable":2*1024*1024},mantenimiento_disponible=lambda:(True,"synthetic"))
        # Explicit fixture-only overrides: no actual services, consumer lock or measured resources.
        pre.consumer_lock=lambda p,pid:pid==sup.observe("luna-telegram")["pid"]
        l=pre.Layout(home,prefix,root,srv,Path(sys.executable),binp/"sv",binp/"sv",state)
        counts={"prepare_only":0,"seal":0,"seal_verify_stub":0,"checkpoint":0}
        original_verified_module=entry.verified_module
        # Missing verifier must reject mutation even with valid pinned descriptor.
        life=Lifecycle(types.SimpleNamespace(huella=lambda s:sha(s.encode())),root,payload["delta.literal"].decode(),sup)
        for method in ("begin","stop","start","finish","apply","recover"):
            # Strict guard, including direct begin/start/finish callers.
            try:getattr(life,method)()
            except RuntimeError as err:assert str(err)=="verificador completo requerido",(method,repr(err))
            else:raise AssertionError(method)
        assert integ.code_map(root)==maps["old"] and not (root/JOURNAL).exists() and not (root/ORIGINAL).exists()
        assert all(not sup.observe(n)["marker"] for n in NAMES) and sup.ready_events==[]
        def probe_only(raiz,nuevos):
            # Real motor.preparar did the exact patch. Revalidate exact candidate
            # hashes but do not rerun the previous 1224-test matrix.
            assert raiz==root
            predicted=integ.code_map(root)
            predicted.update({n:sha(s.encode()) for n,s in nuevos.items()})
            assert predicted==maps["new"]
            counts["prepare_only"]+=1
        def seal_runner(args,**kw):
            # Intercept ONLY the one actual motor subprocess that invokes
            # sellar_version_buena, then execute that actual method locally
            # with matrix verifier replaced by exact-map assertion above.
            assert args==[sys.executable,"-c","from pathlib import Path; from automejora_luna import SistemaAutomejora; ok,detalle=SistemaAutomejora(Path.cwd()).sellar_version_buena(); print(detalle); raise SystemExit(not ok)"]
            assert kw.get("cwd")==root and kw.get("check") is True
            assert integ.code_map(root)==maps["new"] and sha((root/"automejora_luna.py").read_bytes())==maps["new"]["automejora_luna.py"]
            sys.path.insert(0,str(root))
            try:
                import automejora_luna as auto
                assert Path(auto.__file__).resolve()==root/"automejora_luna.py"
                obj=auto.SistemaAutomejora(root,prefix=prefix,ejecutor=lambda *a,**k:(_ for _ in ()).throw(AssertionError("unexpected external process")),notificador=types.SimpleNamespace())
                def seal_verify_stub(*args,**kwargs):
                    assert args==(root,) and kwargs=={"con_pruebas":True}
                    assert integ.code_map(root)==maps["new"]
                    counts["seal_verify_stub"]+=1
                    return True,"INVARIANT QA ONLY; no duplicated matrix"
                obj.verificar_directorio=seal_verify_stub
                result=obj.sellar_version_buena()
                assert result[0] is True and integ.verify_seal(root,maps["new"],"8.0.44")
                counts["seal"]+=1
                if case=="pre_start_extra":inject_conflict()
            finally:sys.path.remove(str(root))
            return types.SimpleNamespace(returncode=0,stdout="actual seal writer fixture\n",stderr="")
        def fixture_verified_module(raiz,name,pin):
            mod=original_verified_module(raiz,name,pin)
            if name=="luna_actualizador_motor":
                assert raiz==root and pin==MOTOR
                mod.probar=probe_only
                mod.subprocess=types.SimpleNamespace(run=seal_runner)
            return mod
        entry.verified_module=fixture_verified_module
        injection=b"# QA synthetic non-descriptor change\n"
        injected=None
        original_bytes=None
        def inject_conflict():
            nonlocal injected,original_bytes
            assert injected is None
            if case=="unchanged":
                injected=stable
                assert injected not in desc
                original_bytes=(root/injected).read_bytes()
                assert sha(original_bytes)==maps["new"][injected]==maps["old"][injected]
                (root/injected).write_bytes(original_bytes+injection)
            else:
                injected="extra_qa_boundary.py";write(root/injected,injection)
        def checkpoint(stage):
            if case=="late_extra" and stage=="released:"+NAMES[0] and injected is None:
                assert integ.code_map(root)==maps["new"] and integ.verify_seal(root,maps["new"],"8.0.44")
                assert (root/JOURNAL).is_file() and not os.path.lexists(root/ORIGINAL)
                assert not sup.observe(NAMES[0])["marker"] and all(sup.observe(n)["marker"] for n in NAMES[1:])
                inject_conflict()
                return
            if stage!="ready:luna-keys" or integ.code_map(root)==maps["old"]:return
            counts["checkpoint"]+=1
            assert counts["checkpoint"]==1 and integ.code_map(root)==maps["new"] and integ.verify_seal(root,maps["new"],"8.0.44")
            assert (root/JOURNAL).is_file() and (root/ORIGINAL).is_file()
            assert all(sup.observe(n)["marker"] for n in NAMES)
            if case in ("extra","unchanged"):inject_conflict()
        real_integrated=entry.integrated
        entry.integrated=lambda *a,**kw:real_integrated(*a,**kw,checkpoint=checkpoint)
        screen=io.StringIO()
        result=entry.run_checked(l,payload["delta.literal"].decode(),payload["manual_1126_installed_maps.json"],boot,ask=lambda _:"INSTALAR",screen=screen,adapter_factory=lambda _:sup,resources_factory=lambda:resources,ocr_assets=(payload["ocr-eng.traineddata"],payload["ocr-LICENSE.txt"]))
        expected_counts={"prepare_only":2,"seal":1,"seal_verify_stub":1,"checkpoint":0 if case=="pre_start_extra" else 1}
        assert counts==expected_counts,counts
        assert all((root/n).read_bytes()==v for n,v in preserved.items())
        actual=integ.code_map(root);holds=[n for n in NAMES if sup.observe(n)["marker"]]
        journals=[n for n in (JOURNAL,ORIGINAL) if os.path.lexists(root/n)]
        expected_phase="new" if case in ("control","late_extra") else "old"
        expected=maps[expected_phase]
        version="8.0.44" if expected_phase=="new" else "8.0.43"
        assert integ.verify_seal(root,expected,version)
        backups=list(home.glob("luna-respaldo-auto-*"))
        assert len(backups)==1
        # When motor rollback restores the old seal it moves it from backup;
        # verify exact backup delta files and exact active seal instead.
        if expected_phase=="new":assert integ.verify_seal(backups[0],maps["old"],"8.0.43")
        for n in desc:
            if n in maps["old"]:assert sha((backups[0]/n).read_bytes())==maps["old"][n]
            else:assert not (backups[0]/n).exists()
        before_ready=list(sup.ready_events)
        before_state={n:sup.observe(n)["state"] for n in NAMES}
        hold_bytes={n:(sup.paths[n]/"down").read_bytes() for n in holds}
        journal_bytes={n:(root/n).read_bytes() for n in journals}
        missing=sorted(set(expected)-set(actual));extra=sorted(set(actual)-set(expected));changed=sorted(n for n in set(actual)&set(expected) if actual[n]!=expected[n])
        def no_ask(_):raise AssertionError("rerun must not request mutation")
        recovery=None
        if case=="control":
            with pre.existing_lock(root):
                reread=pre.inspect_locked(l,payload["delta.literal"].decode(),maps,boot,adapter_factory=lambda _:sup,resources_factory=lambda:resources)
            assert result=="installed" and actual==expected and reread=="CANDIDATO_COMPROBADO"
            assert holds==[] and journals==[] and len(before_ready)==3
        else:
            assert result=="pending" and "vuelve a ejecutar este mismo instalador" in screen.getvalue(),(result,screen.getvalue())
            assert missing==[] and extra==([injected] if case!="unchanged" else [])
            assert changed==([injected] if case=="unchanged" else [])
            if case=="late_extra":
                assert holds==list(NAMES[1:]) and journals==[JOURNAL] and len(before_ready)==3
                assert all(v=="running" for v in before_state.values())
            else:
                assert holds==list(NAMES) and journals==[JOURNAL,ORIGINAL],(holds,journals)
                assert all(v=="down" for v in before_state.values()),before_state
                assert len(before_ready)==(0 if case=="pre_start_extra" else 3),before_ready
            try:
                entry.run_checked(l,payload["delta.literal"].decode(),payload["manual_1126_installed_maps.json"],boot,ask=no_ask,screen=io.StringIO(),adapter_factory=lambda _:sup,resources_factory=lambda:resources,ocr_assets=(payload["ocr-eng.traineddata"],payload["ocr-LICENSE.txt"]))
                raise AssertionError("unexpected second entry")
            except RuntimeError as err:
                assert str(err)==("código fuera de transacción" if case=="unchanged" else "archivos fuera de transacción"),repr(err)
            reread="BLOCKED_EXTERNAL_CODE_CONFLICT"
            assert integ.code_map(root)==actual and sup.ready_events==before_ready
            assert all((root/n).read_bytes()==v for n,v in journal_bytes.items())
            assert all((sup.paths[n]/"down").read_bytes()==v for n,v in hold_bytes.items())
            # External synthetic operator resolution only; preserve conflict bytes outside root.
            preserved_conflict=(root/injected).read_bytes()
            conflict_dir=base/"resolved-synthetic-conflict";conflict_dir.mkdir(mode=0o700)
            if case=="unchanged":
                write(conflict_dir/injected,preserved_conflict)
                assert original_bytes is not None and sha(original_bytes)==expected[injected]
                (root/injected).write_bytes(original_bytes)
            else:os.replace(root/injected,conflict_dir/injected)
            assert (conflict_dir/injected).read_bytes()==preserved_conflict
            assert integ.code_map(root)==expected and integ.verify_seal(root,expected,version)
            assert all((root/n).read_bytes()==v for n,v in journal_bytes.items())
            assert all((sup.paths[n]/"down").read_bytes()==v for n,v in hold_bytes.items())
            with pre.existing_lock(root):
                ready=pre.inspect_locked(l,payload["delta.literal"].decode(),maps,boot,adapter_factory=lambda _:sup,resources_factory=lambda:resources)
            assert ready=="RECUPERACION_COMPROBABLE",ready
            recovery=entry.run_checked(l,payload["delta.literal"].decode(),payload["manual_1126_installed_maps.json"],boot,ask=lambda _:"RECUPERAR",screen=io.StringIO(),adapter_factory=lambda _:sup,resources_factory=lambda:resources,ocr_assets=(payload["ocr-eng.traineddata"],payload["ocr-LICENSE.txt"]))
            assert recovery==("installed" if expected_phase=="new" else "restored"),recovery
            with pre.existing_lock(root):
                final=pre.inspect_locked(l,payload["delta.literal"].decode(),maps,boot,adapter_factory=lambda _:sup,resources_factory=lambda:resources)
            assert final==("CANDIDATO_COMPROBADO" if expected_phase=="new" else "BASE_43_COMPROBADA"),final
        assert all(sup.observe(n)["state"]=="running" and not sup.observe(n)["marker"] for n in NAMES)
        assert not os.path.lexists(root/JOURNAL) and not os.path.lexists(root/ORIGINAL)
        assert integ.code_map(root)==expected and integ.verify_seal(root,expected,version)
        assert all((root/n).read_bytes()==v for n,v in preserved.items())
        assert counts==expected_counts,counts
        print("EXACT_MANUAL_PHASE_GUARD_CANDIDATE_RESULT",json.dumps({"case":case,"ui_before":result,"rerun_before":reread,"phase_before":expected_phase,"map_count_before":len(actual),"missing":missing,"extra":extra,"changed":changed,"holds_before":holds,"journals_before":journals,"readiness_before":before_ready,"services_before":before_state,"recovery_after_external_safe_resolution":recovery,"final_phase":expected_phase,"active_seal_exact":True,"backup_delta_exact":True,"synthetic_data_preserved":True,"fixture_stubs":"supervisor/consumer/resource probes and duplicate QA verification; actual motor/real seal writer and actual pinned candidate Lifecycle/integrated/UI"},sort_keys=True),flush=True)
if len(sys.argv)==5 and sys.argv[1] in CASES:
    one(sys.argv[1],*(Path(x).resolve(strict=True) for x in sys.argv[2:]))
elif len(sys.argv)==4:
    paths=[str(Path(x).resolve(strict=True)) for x in sys.argv[1:]]
    for case in CASES:
        # Separate process prevents cross-fixture module/import state.
        r=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),case,*paths],check=True,timeout=100)
    print("EXACT_MANUAL_PHASE_GUARD_CANDIDATE_PASS",flush=True)
else:raise SystemExit("usage: QA manual 42.b64 43.py")
