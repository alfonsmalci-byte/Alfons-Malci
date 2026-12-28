import os,sys,stat,json,ctypes,errno,hashlib,types
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode
assert len(sys.argv)==5, "usage: test_workers.py STAGE OLD DESCRIPTOR FIXTURE_TEST"
STAGE,OLD,DESC,FIXTURE=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
base=Path(__file__).parent.resolve()
# Seccomp is inherited across exec; no real sockets in parent or child.
if Path("/system/bin/getprop").is_file() and os.getuid()>=10000:
    # Native workflow validates emulator air gap and host network namespace.
    # This branch does not claim the Linux seccomp filter on Android.
    assert os.environ.get("LUNA_QA_NATIVE_NO_EGRESS")=="1"
    print("native network: isolated emulator workflow")
else:
    lib=ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_load.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000)
    for n in (b"socket",b"connect",b"sendto",b"sendmsg",b"sendmmsg"):
        nr=lib.seccomp_syscall_resolve_name(n)
        assert nr>=0 and lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,nr,0)==0
    assert lib.seccomp_load(ctx)==0
# Reuse exact synthetic fixture builder and peer policy, not production.
sys.argv=[str(base/"fixture_source.py"),str(STAGE),str(OLD),str(DESC),"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129"]
ns={"__file__":sys.argv[0],"__name__":"fixture"}
exec(compile(FIXTURE.read_text().split("class GuardTests")[0],sys.argv[0],"exec"),ns)
f=ns["Fixture"]()
os.environ["HOME"]=str(f.base)
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(base/"adaptive_managed_workers_qa.py").read_bytes()
mod=types.ModuleType("workers");mod.__file__=str(base/"adaptive_managed_workers_qa.py")
exec(compile(raw,mod.__file__,"exec"),mod.__dict__)
cfg={"root":str(f.root),"policy":str(f.file),"pin":f.pin,"package":ns["PACKAGE"],"base":str(base),"helper":sha(raw),"python":str(Path(sys.executable).resolve()),"parent":os.getpid(),"uid":os.getuid()}
w=mod.Worker(cfg)
try:
    for route,mode,data in [("batch","",json.dumps({"urls":["http://127.0.0.1/"],"tema":"QA"})),("research","navegar","not-a-url"),("curiosity","","")]:
        result=w.run(route,mode,data);print(route,result.returncode,result.stdout[:250]);assert result.returncode==0
    with w.g.fixture_locks(f.root):
        result=w.run("curiosity","","");print("locked",result.returncode);assert result.returncode==72
    with w.p.verified_imports(w.policy):
        w.install()
        import luna_web_real,luna_web_avanzada,luna_curiosidad
        print("parent batch",luna_web_real.lectura_acotada(["http://127.0.0.1/"],"QA"))
        print("parent research",luna_web_avanzada.InvestigacionWeb(f.root).ejecutar("navegar","not-a-url"))
        cur=luna_curiosidad.Curiosidad(f.root)
        with cur._db() as db:
            db.execute("DELETE FROM reloj");db.execute("UPDATE temas SET proxima=0")
        r=cur.ciclo_servicio();print("parent curiosity",r);assert "sin_fuentes" in r
        import luna_cerebro_local,luna_navigator_js
        for fn,err in [(luna_cerebro_local.responder_protegido,luna_cerebro_local.CerebroError),(luna_navigator_js._preflight,luna_navigator_js.NavigatorJSError),(luna_navigator_js.renderizar_documento,luna_navigator_js.NavigatorJSError)]:
            try:fn();raise AssertionError(fn)
            except err as e:assert "HELD" in str(e)
    for bad in [("foreign","",""),("batch","", '{"urls":[],"urls":[],"tema":"x"}'),("research","unknown","x"),("curiosity","","x")]:
        try:w.run(*bad);raise AssertionError(bad)
        except (mod.Held,ValueError):pass
    for name in ("luna_web_real.py","luna_web_avanzada.py","luna_curiosidad.py"):
        f.managed_bytes[name][0]
        path=f.root/name
        path.write_bytes(b"raise RuntimeError('must never execute')")
        try:w.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError(name)
        except w.g.Held:pass
        f.restore_managed(name)
    sentinel=f.root/"unknown.py";sentinel.write_text("raise RuntimeError('must never execute')")
    try:w.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError("foreign")
    except w.g.Held:pass
    sentinel.unlink()
    d=f.root/"qa_new_shadow";d.mkdir();(d/"__init__.py").write_text("raise RuntimeError('must never execute')")
    try:w.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError("shadow")
    except mod.Held:pass
    (d/"__init__.py").unlink();d.rmdir()
    # Exercise actual timeout+kill/wait with only the test parent deadline
    # reduced. Child source/argv remain pinned; no provider/network.
    import subprocess
    old=mod.ROUTES["batch"];seen=[];real_popen=subprocess.Popen
    def track(*args,**kw):
        child=real_popen(*args,**kw);seen.append(child);return child
    try:
        mod.ROUTES["batch"]=(*old[:2],0.001)
        subprocess.Popen=track
        try:w.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError("timeout expected")
        except subprocess.TimeoutExpired:pass
        assert len(seen)==1 and seen[0].poll() is not None
        try:os.kill(seen[0].pid,0);raise AssertionError("child still present")
        except ProcessLookupError:pass
        print("actual timeout child reaped")
    finally:subprocess.Popen=real_popen;mod.ROUTES["batch"]=old
    # Direct child without inherited FIFO fails closed; ordinary path does not
    # pass config via argv. A same-UID attacker is not a trusted parent.
    import subprocess
    r=subprocess.run([cfg["python"],"-I","-B",mod.__file__,"--child","99","batch",""],capture_output=True,timeout=5)
    assert r.returncode==72 and not r.stdout
    # Actual child rechecks journal/content after parent observation.
    def raw_child(route,mode,data):
        r,wfd=os.pipe()
        try:
            os.write(wfd,json.dumps(cfg).encode());os.close(wfd);wfd=-1
            return subprocess.run([cfg["python"],"-I","-B",mod.__file__,"--child",str(r),route,mode],input=data.encode(),capture_output=True,pass_fds=(r,),timeout=5)
        finally:
            os.close(r)
            if wfd!=-1:os.close(wfd)
    n="luna_web_real.py";path=f.root/n;path.write_bytes(b"raise RuntimeError('must never execute')")
    assert raw_child("batch","",'{"urls":[],"tema":"x"}').returncode==72
    f.restore_managed(n)
    journal=f.root/next(iter(w.p.JOURNALS));journal.write_text("pending")
    assert raw_child("batch","",'{"urls":[],"tema":"x"}').returncode==72
    journal.unlink()
    f.unchanged_extra_private()
    print("ACTUAL_MANAGED_WORKER_SUBPROCESSES_PASS")
finally:f.close()
