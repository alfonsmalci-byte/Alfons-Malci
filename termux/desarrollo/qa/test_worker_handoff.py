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
if Path("/system/bin/getprop").is_file() and os.getuid()>=10000:
    # Exact signed runtime staged by native QA workflow, not ambient env.
    lib=Path(cfg["python"]).parent.parent/"lib";st=lib.stat()
    cfg["runtime_lib"]={"path":str(lib),"dev":st.st_dev,"ino":st.st_ino,"uid":st.st_uid,"mode":stat.S_IMODE(st.st_mode)}
w=mod.Worker(cfg)
try:
    import subprocess,fcntl
    script=base/"adaptive_managed_workers_qa.py"
    payload='{"urls":["http://127.0.0.1/"],"tema":"QA"}'
    r=w.run("batch","",payload)
    assert r.returncode==0 and "Dirección privada" in r.stdout
    print("verified snapshot positive")
    r=w.run("research","navegar","not-a-url");assert r.returncode==0 and "Usa /navegar" in r.stdout
    print("actual direct research",r.stdout)
    if "runtime_lib" in cfg:
        old=dict(w.cfg["runtime_lib"]);w.cfg["runtime_lib"]["ino"]+=1
        try:
            try:w.run("batch","",payload);raise AssertionError("runtime identity")
            except mod.Held:pass
        finally:w.cfg["runtime_lib"]=old
        print("runtime lib identity mismatch held")
    marker=f.base/"MUST_NOT_RUN"
    bad=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('BAD')\n").encode()
    original=script.read_bytes()
    # Changed after construction: parent refuses before Popen.
    script.write_bytes(bad)
    try:
        try:w.run("batch","",payload);raise AssertionError("changed helper")
        except mod.Held:pass
    finally:script.write_bytes(original)
    assert not marker.exists()
    # Changed after snapshot creation, just before spawn: trusted bytes may
    # run only until child also rechecks on-disk helper; no managed imports.
    real=subprocess.Popen
    def swapped(*args,**kw):
        script.write_bytes(bad);return real(*args,**kw)
    try:
        subprocess.Popen=swapped
        assert w.run("batch","",payload).returncode==72
    finally:subprocess.Popen=real;script.write_bytes(original)
    assert not marker.exists()
    # Corrupted FD passed to fixed bootstrap: hash checked before compile.
    def corrupted(*args,**kw):
        cmd=args[0];fd=int(cmd[5]);os.pwrite(fd,bad,0);os.ftruncate(fd,len(bad))
        return real(*args,**kw)
    try:
        subprocess.Popen=corrupted
        assert w.run("batch","",payload).returncode==72
    finally:subprocess.Popen=real
    assert not marker.exists()
    print("snapshot change negatives 3/3")
    old_route=mod.ROUTES["batch"];seen=[]
    def track(*args,**kw):
        child=real(*args,**kw);seen.append(child);return child
    try:
        mod.ROUTES["batch"]=(*old_route[:2],0.001);subprocess.Popen=track
        try:w.run("batch","",payload);raise AssertionError("timeout expected")
        except subprocess.TimeoutExpired:pass
        assert len(seen)==1 and seen[0].poll() is not None
        try:os.kill(seen[0].pid,0);raise AssertionError("child still present")
        except ProcessLookupError:pass
        print("actual timeout child reaped")
    finally:subprocess.Popen=real;mod.ROUTES["batch"]=old_route
    with w.p.verified_imports(w.policy):
        w.install()
        import luna_curiosidad,luna_web_real,luna_web_avanzada
        r=luna_web_real.lectura_acotada(["http://127.0.0.1/"],"QA")
        assert "Dirección privada" in r["http://127.0.0.1/"]["error"]
        print("actual parent batch",r)
        r=luna_web_avanzada.InvestigacionWeb(f.root).ejecutar("navegar","not-a-url")
        assert "Usa /navegar" in r
        print("actual parent research",r)
        cur=luna_curiosidad.Curiosidad(f.root)
        def due():
            with cur._db() as db:
                db.execute("DELETE FROM reloj");db.execute("UPDATE temas SET proxima=0")
        with w.policy.open_maintenance() as stream:
            try:
                with w.maintenance_handoff(stream):raise AssertionError("unlocked")
            except mod.Held:pass
            fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            due()
            r=cur.ciclo_servicio();assert "retenida" in r
            with w.maintenance_handoff(stream):
                r=cur.ciclo_servicio();print("actual parent under inherited flock",r);assert "sin_fuentes" in r
                # Child did not unlock parent.
                mod.verified_lock_fd(w.g,f.root,w.g.LOCKS[1],stream.fileno())
                # Concurrent channel holder cannot be bypassed.
                c=os.open(f.root/w.g.LOCKS[0],os.O_RDONLY)
                try:
                    fcntl.flock(c,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    due();assert "retenida" in cur.ciclo_servicio()
                finally:os.close(c)
                # Pending journal held even with inherited valid flock.
                j=f.root/next(iter(w.p.JOURNALS));j.write_text("pending")
                try:assert "retenida" in cur.ciclo_servicio()
                finally:j.unlink()
            mod.verified_lock_fd(w.g,f.root,w.g.LOCKS[1],stream.fileno())
            # Wrong file descriptor cannot impersonate the lock.
            other=f.base/"foreign.lock";other.write_text("")
            with other.open("r+") as x:
                fcntl.flock(x,fcntl.LOCK_EX|fcntl.LOCK_NB)
                try:
                    with w.maintenance_handoff(x):raise AssertionError("wrong lock")
                except w.g.Held:pass
        print("actual inherited lock and negatives pass")
    f.unchanged_extra_private()
    print("VERIFIED_SNAPSHOT_AND_FLOCK_HANDOFF_QA_PASS")
finally:f.close()
