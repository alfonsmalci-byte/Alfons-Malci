"""Single native signed-runtime -S contrast + actual bounded managed worker."""
import sys
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert not any(x in sys.modules for x in ("site","sitecustomize","usercustomize"))
import ast,hashlib,importlib,json,os,shutil,stat,subprocess,tempfile,types
from pathlib import Path
assert len(sys.argv)==4 and Path("/system/bin/getprop").is_file() and os.getuid()>=10000
base=Path(__file__).resolve().parent
seed,target,descriptor=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
python=Path(sys.executable).resolve(strict=True);prefix=python.parent.parent
assert str(prefix).endswith("/luna-qa/usr") and Path(os.environ["PREFIX"]).resolve(strict=True)==prefix
assert base.parent==prefix.parent and base.name=="native-entry"
def shape(x):
    p=Path(x)
    return str(p.relative_to(prefix)) if p.is_relative_to(prefix) else "OUTSIDE_EXACT_PREFIX"
print("NATIVE_NO_SITE_PATH_SHAPE",shape(sys.prefix),shape(sys.base_prefix),[shape(x) for x in sys.path],flush=True)
assert Path(sys.prefix).resolve(strict=True)==prefix and Path(sys.base_prefix).resolve(strict=True)==prefix
v=sys.version_info;lib=prefix/"lib";std=lib/f"python{v.major}.{v.minor}";dyn=std/"lib-dynload";zipfile=lib/f"python{v.major}{v.minor}.zip"
assert not os.path.lexists(zipfile)
assert list(sys.path)==[str(zipfile),str(std),str(dyn)]
def identity(path):
    assert path.resolve(strict=True)==path and path.is_dir()
    s=path.stat();assert s.st_uid==os.getuid() and not s.st_mode&0o022
    return {"path":str(path),"dev":s.st_dev,"ino":s.st_ino,"uid":s.st_uid,"mode":stat.S_IMODE(s.st_mode)}
startup=[identity(std),identity(dyn)];runtime_lib=identity(lib)
print("NATIVE_NO_SITE_STARTUP_STDLIB_ONLY",sys.flags.no_site,["lib/pythonXY.zip(absent)","lib/pythonX.Y","lib/pythonX.Y/lib-dynload"],flush=True)
def load(name,pin):
    p=base/(name+".py");st=p.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:raw=f.read(524289)
    assert len(raw)==st.st_size<=524288 and sha(raw)==pin
    m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(raw,str(p),"exec"),m.__dict__)
    return m
filter=load("adaptive_worker_socket_filter_qa","ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c")
assert filter.install()
print("NATIVE_NO_SITE_SOCKET_FILTER_PASS",flush=True)
worker_sha="435c8a650072c93cec25ee21897ba31f92d452b735ec5e639f97d1b3261b34e7"
workers=load("adaptive_managed_workers_no_site_qa",worker_sha)
g,p=workers.load_helpers(base)
raw=descriptor.read_bytes();assert sha(raw)=="cd20eef40759d90b9b786c0b8808e76ff7d3e321835f97f4401cff0a4906bde7"
D=json.loads(raw);assert D["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
managed,extras=D["fixture"]["managed_new"],D["fixture"]["preserved_top"]
assert len(managed)==204 and len(extras)==10 and g.top_hashes(target)==managed
PACKAGE="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
# Reuse only exact strict10 fixture builder, never execute other test body.
fixture_raw=workers.read_pinned(base/"test_adaptive_cycle_handoff_qa.py","462f9acddfbaa712315bb514a82aee22166171cf283e2d546dbb3da3cea7aea0")
tree=ast.parse(fixture_raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ("put","fixture")]
assert [n.name for n in nodes]==["put","fixture"]
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<strict10-fixture-only>","exec"),globals())
with tempfile.TemporaryDirectory(prefix="native-no-site-qa-") as directory:
    work=Path(directory).resolve();root,_,policyfile,pin,previous,private=fixture(work)
    os.environ["HOME"]=str(work)
    cfg={"root":str(root),"policy":str(policyfile),"pin":pin,"package":PACKAGE,"base":str(base),"helper":worker_sha,"python":str(python),"parent":os.getpid(),"uid":os.getuid(),"stdlib":startup,"runtime_lib":runtime_lib}
    worker=workers.Worker(cfg);policy=worker.policy;top=g.top_snapshot(root)
    assert sys.path==[str(std),str(dyn)] and not any(x in sys.modules for x in ("site","sitecustomize","usercustomize"))
    # Harmless fixture only in this separately staged signed runtime's
    # disposable site directory. Never run existing .pth/sitecustomize.
    sp=std/"site-packages";created=False
    if not sp.exists():sp.mkdir(mode=0o700);created=True
    assert sp.resolve(strict=True)==sp and sp.stat().st_uid==os.getuid() and not sp.stat().st_mode&0o022
    existing_hook=any(x.name.endswith(".pth") for x in sp.iterdir()) or any(x.name.startswith(("sitecustomize","usercustomize")) for d in (std,dyn,sp) for x in d.iterdir())
    mark=work/"QA_ONLY_PTH_MARKER";pth=sp/"qa_no_site_only.pth"
    fd=os.open(pth,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as f:f.write("import pathlib; pathlib.Path("+repr(str(mark))+").write_text('QA')\n")
    env={k:os.environ[k] for k in ("PATH","PREFIX","HOME","TMPDIR","LANG","LC_ALL") if k in os.environ}
    env["LD_LIBRARY_PATH"]=str(lib)
    def probe(flags,code):
        return subprocess.run([str(python),*flags,"-c",code],env=env,cwd=work,capture_output=True,text=True,timeout=10)
    calls=[];real=subprocess.Popen
    def track(*args,**kw):
        argv=args[0];assert argv[:5]==[str(python),"-I","-S","-B","-c"]
        calls.append(True)
        return real(*args,**kw)
    try:
        # Positive control executes only this explicitly harmless QA fixture,
        # in the disposable signed-runtime copy with no preexisting hooks.
        if existing_hook:
            print("NATIVE_OLD_STARTUP_BASELINE_NOT_RUN_EXISTING_SIGNED_HOOK",flush=True)
        else:
            a=probe(["-I","-B"],"import sys; assert not sys.flags.no_site; print('OLD_SITE_ACTIVE')")
            assert a.returncode==0 and a.stdout.strip()=="OLD_SITE_ACTIVE" and mark.read_text()=="QA",(a.returncode,a.stdout,a.stderr[:150])
            mark.unlink();print("NATIVE_SYNTHETIC_PTH_OLD_STARTUP_EXECUTED",flush=True)
        b=probe(["-I","-S","-B"],"import sys; assert sys.flags.no_site and 'site' not in sys.modules; print('NO_SITE_ACTIVE')")
        assert b.returncode==0 and b.stdout.strip()=="NO_SITE_ACTIVE" and not mark.exists()
        print("NATIVE_SYNTHETIC_PTH_NO_SITE_HELD",flush=True)
        with p.verified_imports(policy) as finder:
            worker.install()
            import luna_web_real
            subprocess.Popen=track
            result=luna_web_real.lectura_acotada(["http://127.0.0.1/"],"QA")
            assert "Dirección privada" in result["http://127.0.0.1/"]["error"] and len(calls)==1 and not mark.exists()
            print("NATIVE_NO_SITE_ACTUAL_PARENT_BOUNDED_WORKER",result,flush=True)
            assert all(x not in extras for x in finder.loaded)
            assert sys.path==[str(std),str(dyn)] and not any(x in sys.modules for x in ("site","sitecustomize","usercustomize"))
            old=worker.cfg["stdlib"][0]["ino"];worker.cfg["stdlib"][0]["ino"]+=1
            try:
                try:worker.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError("incorrect stdlib identity")
                except workers.Held:pass
            finally:worker.cfg["stdlib"][0]["ino"]=old
            sys.path.append(str(sp))
            try:
                try:worker.run("batch","",'{"urls":[],"tema":"x"}');raise AssertionError("site path allowed")
                except workers.Held:pass
            finally:sys.path.pop()
            assert len(calls)==1 and not mark.exists()
            print("NATIVE_NO_SITE_WRONG_STDLIB_AND_SITE_PATH_HELD",flush=True)
        assert g.top_snapshot(root)==top and all((root/n).read_bytes()==b for n,b in private.items());g.same_tree(root/g.SEALS[1],previous)
        print("NATIVE_NO_SITE_WORKER_QA_PASS_NO_THIRD_PARTY_PATH",flush=True)
    finally:
        subprocess.Popen=real
        pth.unlink()
        if created:sp.rmdir()
