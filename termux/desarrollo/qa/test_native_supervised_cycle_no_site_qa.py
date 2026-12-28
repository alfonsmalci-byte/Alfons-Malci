#!/usr/bin/env python3
"""Actual runsv + no-site controlled automatic cycle, one synthetic release path."""
import sys
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert not any(x in sys.modules for x in ("site","sitecustomize","usercustomize"))
assert sys.prefix==sys.base_prefix and tuple(sys.version_info[:3])==(3,14,11)
prefix_text=sys.prefix;std_text=prefix_text+"/lib/python3.14";dyn_text=std_text+"/lib-dynload";zip_text=prefix_text+"/lib/python314.zip"
assert sys.path==[zip_text,std_text,dyn_text]
import os
assert not os.path.lexists(zip_text);sys.path[:]=[std_text,dyn_text]
import hashlib,json,shutil,sqlite3,stat,subprocess,tempfile,time,types
from pathlib import Path
assert os.getuid()>=10000 and os.uname().machine=="x86_64" and len(sys.argv)==4
SOURCE=Path(__file__).resolve().parent
seed,stage,descriptor=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
FILES={
"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
"adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
"adaptive_idle_boundary_no_site_qa.py":"52f853c53265fe1632f4bae3dcedb9809b286b2594b0ea366bf622a1a14f755b",
"adaptive_code_transaction_qa.py":"b6e5d13cdf5be221693e9659dcbd7a94e4d0fd51a1dffb71b7ed013f7ff2e3a3",
"adaptive_worker_socket_filter_qa.py":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c",
"adaptive_managed_workers_no_site_qa.py":"435c8a650072c93cec25ee21897ba31f92d452b735ec5e639f97d1b3261b34e7",
"adaptive_direct_routes_qa.py":"a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037",
"adaptive_audit_reporting_hold_qa.py":"7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec",
"adaptive_cycle_handoff_no_site_qa.py":"e8f838a8f01268e9894fb9f7b9dbb8c26904a5d75e00b2f5ec3d0c88a4a0d8c3",
"adaptive_supervised_cycle_no_site_qa.py":"2f54a28f6c3b1190292cb85cd0eed0ba61ba63f95f445af242e73ee4023141e3",
"adaptive_supervised_cycle_no_site_launcher_qa.py":"dfab0f8f63c600f1523114481545e5b28d8289158c4b899ae68a6567a8032397",
}
def read_pinned(path,pin):
    st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1 and not st.st_mode&0o022
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:b=f.read(524289)
    assert len(b)==st.st_size<=524288 and sha(b)==pin
    return b
for name,pin in FILES.items():
    raw=read_pinned(SOURCE/name,pin)
    if name in ("adaptive_supervised_cycle_no_site_launcher_qa.py","adaptive_managed_workers_no_site_qa.py","adaptive_worker_socket_filter_qa.py","adaptive_direct_routes_qa.py","adaptive_audit_reporting_hold_qa.py","adaptive_cycle_handoff_no_site_qa.py","adaptive_supervised_cycle_no_site_qa.py"):continue
    mod=types.ModuleType(name[:-3]);mod.__file__=str(SOURCE/name);sys.modules[name[:-3]]=mod
    exec(compile(raw,mod.__file__,"exec"),mod.__dict__)
g=sys.modules["adaptive_lifecycle_seal_qa"];q=sys.modules["adaptive_idle_boundary_no_site_qa"];tx=sys.modules["adaptive_code_transaction_qa"]
def put(p,b,mode=0o600):p.write_bytes(b);p.chmod(mode)
def wait(fn,timeout=60):
    end=time.monotonic()+timeout;error=None
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError) as e:error=e
        time.sleep(.15)
    raise AssertionError("wait timeout "+repr(error))
def setup(seed,home):
    root=home/"luna";shutil.copytree(seed,root);root.chmod(0o700)
    put(root/tx.LAB_MARK,tx.LAB_MARK_RAW)
    put(root/"config.json",b'{"synthetic":true}');put(root/"cursor.txt",b"499\n")
    with sqlite3.connect(root/"memory.sqlite") as db:
        db.execute("create table objective(id integer primary key, title text)")
        db.execute("insert into objective values(1,'synthetic preserved')")
    (root/"memory.sqlite").chmod(0o600)
    return root
def check_data(root):
    names=(".env","memory.sqlite","model.gguf","config.json","cursor.txt",".telegram_owner",".luna_pausar_actualizaciones","memoria_privada.json","memoria_telegram_offset.json")
    return {n:(sha((root/n).read_bytes()),(root/n).stat().st_mode) for n in names}
def new_exact(root,t,r,ns):
    assert g.top_hashes(root)==g.expected_new_top(r)
    g.same_tree(root/g.SEALS[0],ns[g.SEALS[0]]);g.same_tree(root/g.SEALS[1],r["old_seals"][g.SEALS[1]])
    g.same_tree(t/"old-active-archive",r["old_seals"][g.SEALS[0]]);g.verify_backup(t/"backup",r)
def ident(path):
    assert path.resolve(strict=True)==path and path.is_dir()
    s=path.stat();assert s.st_uid==os.getuid() and not s.st_mode&0o022
    return {"path":str(path),"dev":s.st_dev,"ino":s.st_ino,"uid":s.st_uid,"mode":stat.S_IMODE(s.st_mode)}
raw=descriptor.read_bytes();assert sha(raw)=="cd20eef40759d90b9b786c0b8808e76ff7d3e321835f97f4401cff0a4906bde7"
source=json.loads(raw);assert source["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
desc=source["fixture"];old,new,extra=tx.identity(desc)
assert (len(old),len(new),len(extra))==(112,204,10)
assert g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new
prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
assert str(prefix)==prefix_text and str(prefix).endswith("/luna-qa/usr") and SOURCE.parent==prefix.parent
app_prefix=Path(os.environ["LUNA_QA_APP_PREFIX"]).resolve(strict=True)
assert str(app_prefix)=="/data/data/com.termux/files/usr"
std=Path(std_text);dyn=Path(dyn_text);lib=prefix/"lib";stdlib_ids=[ident(std),ident(dyn)];runtime_lib=ident(lib)
tmp=Path(os.environ["TMPDIR"]).resolve(strict=True);assert tmp.parent==prefix.parent
with tempfile.TemporaryDirectory(prefix="luna-supervised-no-site-",dir=tmp) as directory:
    base=Path(directory);home=base/"home";home.mkdir(mode=0o700)
    root=setup(seed,home);before=check_data(root)
    trusted=base/"trusted";trusted.mkdir(mode=0o700)
    for n,pin in FILES.items():put(trusted/n,read_pinned(SOURCE/n,pin))
    for n in ("ready","actions"):(trusted/n).mkdir(mode=0o700)
    python=prefix/"bin/python";runsv=prefix/"bin/runsv";sv=prefix/"bin/sv"
    services=base/"var"/"service";services.mkdir(parents=True,mode=0o700)
    service=services/q.NAME;service.mkdir(mode=0o700)
    # Exact lab signed runtime only; do not inherit ambient LD/PYTHON variables.
    env={"HOME":str(home),"PREFIX":str(prefix),"PATH":str(prefix/"bin")+":"+str(app_prefix/"bin"),
         "LD_LIBRARY_PATH":str(lib),"TMPDIR":str(tmp),"LANG":"C.UTF-8"}
    original_run=("#!"+str(prefix)+"/bin/sh\ncd "+str(root)+" || exit 1\nexec "+str(python)+" -u "+str(root/"automejora_luna.py")+" --daemon --no-notify\n").encode()
    put(service/"run",original_run,0o700);put(service/"down",b"")
    old_adapter=q.strict.RunitAdapter(root,services,services.parent,sv,runsv,python.resolve(),root/"qa_unused_state.json",
       run_validator=lambda s,n:q.envgate.validate_dir(s,n,root,prefix,python.resolve(),runsv=runsv))
    def svcall(op):
        r=subprocess.run([str(sv),op,str(service)],env=env,capture_output=True,timeout=15)
        assert r.returncode==0,(op,r.returncode)
    def down(adapter):
        st=adapter.observe(q.NAME);return st if st["state"]=="down" else False
    def oldstop():
        assert (service/"down").is_file() and (service/"run").read_bytes()==original_run
        svcall("down");assert wait(lambda:down(old_adapter))["marker"];return True
    # Synthetic benign pth persists during actual runsv child and worker. No
    # old startup is executed (prior native test has actual positive control).
    sp=std/"site-packages";created=False
    if not sp.exists():sp.mkdir(mode=0o700);created=True
    assert sp.resolve(strict=True)==sp and sp.stat().st_uid==os.getuid() and not sp.stat().st_mode&0o022
    mark=base/"QA_ONLY_SUPERVISED_CYCLE_PTH_MARKER";pth=sp/"qa_supervised_cycle_no_site_only.pth"
    fd=os.open(pth,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as f:f.write("import pathlib; pathlib.Path("+repr(str(mark))+").write_text('QA')\n")
    sup=None;log=base/"runsv.log";path=trusted/"config.json"
    try:
        with log.open("wb") as stream:sup=subprocess.Popen([str(runsv),str(service)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        assert wait(lambda:down(old_adapter))["marker"] and not mark.exists()
        with g.fixture_locks(root) as token:
            # One real positive synthetic transaction solely to create
            # authenticated plan, journal, release intent; no matrix/old action.
            tx.prepare(root,stage,desc,token)
            t,r,ns=tx.apply_code(root,desc,token,oldstop)
            new_exact(root,t,r,ns);assert check_data(root)==before
            plan=tx.read_plan(t)
            c={"schema":2,"package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(home),
               "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
               "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/"adaptive_supervised_cycle_no_site_launcher_qa.py"),
               "launcher_sha":FILES["adaptive_supervised_cycle_no_site_launcher_qa.py"],"plan_sha":g.sha((t/tx.PLAN).read_bytes()),
               "receipt_sha":plan["receipt_sha256"],"policy_pin":plan["policy_pin"],"idle_timeout":120,"stdlib":stdlib_ids,"runtime_lib":runtime_lib}
            pin=q.write_json(path,c);expected=q.expected_run(c,path,pin)
            assert q.load_config(path,pin)==c
            put(service/"run",expected,0o700);assert q.run_hash(c,path,pin)==sha(expected)
            (service/"down").unlink();a=q.IdleRunitAdapter(path,pin);assert down(a);svcall("up")
            wait(lambda:a.ready(q.NAME,None,"new"))
            who=a.observe(q.NAME);pid=who["pid"]
            assert q.proc_argv(Path("/proc")/str(pid))==q.expected_argv(c,path,pin)
            assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists() and not mark.exists()
            print("NATIVE_SUPERVISED_NO_SITE_ACTUAL_IDLE_BOTH_LOCKS",flush=True)
            def policy_check(phase,folder,receipt,seals):return phase=="new" and q.state(c,path,pin)[0]=="IDLE"
            def idle_ready(phase):return a.ready(q.NAME,None,phase) and a.observe(q.NAME)["start_id"]==who["start_id"]
            def before_release(name):
                assert name=="before_release"
                intent=a.authorize_intent(token);assert q.validate_intent(c,path,pin)==intent
                assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists() and not mark.exists()
            assert tx.release(root,desc,token,"new",policy_check,idle_ready,before_release)
            assert not (root/g.JOURNAL).exists()
            time.sleep(.5);assert not list((trusted/"actions").iterdir()) and not mark.exists()
            print("NATIVE_SUPERVISED_NO_SITE_DURABLE_RELEASE_BUT_LOCKS_HELD_NO_ACTION",flush=True)
        action=trusted/"actions"/f"worker-{pid}.json";wait(action.is_file,90)
        row,_=q.private_json(action);result=row["actual_controlled_cycle"]
        assert row["identity"]["start_id"]==who["start_id"] and row["policy_pin"]==plan["policy_pin"] and row["config_pin"]==pin and row["no_site"] is True
        assert result["native_controlled_verifier"] is True and result["native_full_suite"] is False and result["native_compiled"]==204 and result["cache_retained"] is False
        assert result["order"]==["objective","curiosity","knowledge"] and result["objective"]==["completado","Resultado local: 87",1] and "sin_fuentes" in result["curiosity"] and result["curiosity_row"]==["sin_fuentes",1,1,None,None] and result["durable"] is True
        assert result["actual_subprocesses"]==["curiosity -I -S -B exact bootstrap"] and result["unqualified_subprocesses"]==[] and result["notifier_calls"]==0
        assert set(p.name for p in (trusted/"actions").iterdir())=={"worker-started.json",action.name}
        assert a.observe(q.NAME)["start_id"]==who["start_id"] and q.state(c,path,pin)[0]=="RELEASED"
        assert not mark.exists() and (root/"estado_automejora.json").is_file()
        persisted=json.loads((root/"estado_automejora.json").read_bytes());assert "qa_cache" not in persisted and persisted["curiosidad"]==result["curiosity"]
        with g.fixture_locks(root):
            new_exact(root,t,r,ns);assert check_data(root)==before
        print("NATIVE_SUPERVISED_NO_SITE_ACTUAL_CONTROLLED_CYCLE",json.dumps(result,sort_keys=True,ensure_ascii=False),flush=True)
        print("NATIVE_SUPERVISED_NO_SITE_PTH_UNEXECUTED_AND_RECEIPTS_EXACT",flush=True)
        print("NATIVE_SUPERVISED_NO_SITE_CYCLE_QA_PASS_NO_REAL_SERVICE",flush=True)
    finally:
        if sup is not None:
            subprocess.run([str(sv),"down",str(service)],env=env,capture_output=True,timeout=15)
            subprocess.run([str(sv),"exit",str(service)],env=env,capture_output=True,timeout=15)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
        if log.exists():print("NATIVE_SUPERVISED_NO_SITE_RUNSV_LOG",log.read_text(errors="replace")[-600:],flush=True)
        pth.unlink()
        if created:sp.rmdir()
