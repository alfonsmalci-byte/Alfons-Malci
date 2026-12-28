#!/usr/bin/env python3
"""Focused native worker entry after real supervised transaction release.
Signed Android15 x86_64 disposable Termux, strict public10-extra fixture only.
Actual runsv automejora idle/released worker + original Telegram consumer and
synthetic in-process transport in separate process. No real Telegram or owner.
"""
import json,os,shutil,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode
assert os.getuid()>=10000 and os.uname().machine=="x86_64"
assert sys.version_info[:3]==(3,14,11)
SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
import adaptive_idle_boundary_qa as q
import test_adaptive_code_transaction_qa as fixture
FILES={
"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
"adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
"adaptive_idle_boundary_qa.py":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
"adaptive_code_transaction_qa.py":"b6e5d13cdf5be221693e9659dcbd7a94e4d0fd51a1dffb71b7ed013f7ff2e3a3",
"adaptive_direct_routes_qa.py":"a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037",
"adaptive_audit_reporting_hold_qa.py":"7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec",
"adaptive_managed_worker_qa.py":"9894a1b012c6a74b78e366417720735923e497c1b72a7e62373e45918d119075",
"adaptive_managed_worker_native_qa.py":"886301dbeb0f6e80ad60fedfa0d0e37340ab62204995706d12c93f66a997924f",
"adaptive_worker_socket_filter_qa.py":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c",
"adaptive_managed_worker_launcher_native_qa.py":"a67190e21bbcfc44e19bf113c463de7a2ab3e3f1ce0fa48d362438c976aef760",
}
def put(p,b,mode=0o600):
    p.write_bytes(b);p.chmod(mode)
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
def telegram_child(path,pin):
    # Separate synthetic process, not actual supervised Telegram identity.
    # Require exact released policy and no network at all before managed import.
    for n,h in FILES.items():assert g.sha((SOURCE/n).read_bytes())==h
    import adaptive_worker_socket_filter_qa as sf
    assert sf.install()
    import adaptive_managed_worker_native_qa as n
    c=q.load_config(path,pin);root=Path(c["root"])
    with g.fixture_locks(root):
        phase,policy=q.state(c,path,pin);assert phase=="RELEASED"
    phase,again=q.state(c,path,pin);assert phase=="RELEASED" and again.pin==policy.pin
    result=n.run_native_telegram(again)
    print("NATIVE_RELEASED_TELEGRAM_SYNTHETIC_TRANSPORT_ACTUAL_HANDLER",json.dumps(result,sort_keys=True),flush=True)

def main(seed,stage,desc,base):
    home=base/"home";home.mkdir(mode=0o700)
    root=setup(seed,home);before=fixture.check_data(root)
    private={n:(root/n).read_bytes() for n in (".telegram_owner",".luna_pausar_actualizaciones","memoria_privada.json")}
    trusted=base/"trusted";trusted.mkdir(mode=0o700)
    for n,pin in FILES.items():
        b=(SOURCE/n).read_bytes();assert g.sha(b)==pin,n
        put(trusted/n,b)
    for n in ("ready","actions"):(trusted/n).mkdir(mode=0o700)
    prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
    python=prefix/"bin/python";runsv=prefix/"bin/runsv";sv=prefix/"bin/sv"
    services=base/"var"/"service";services.mkdir(parents=True,mode=0o700)
    service=services/q.NAME;service.mkdir(mode=0o700)
    env=dict(os.environ,HOME=str(home),PREFIX=str(prefix),PATH=str(prefix/"bin")+":"+os.environ["PATH"])
    original_run=("#!"+str(prefix)+"/bin/sh\ncd "+str(root)+" || exit 1\nexec "+str(python)+" -u "+str(root/"automejora_luna.py")+" --daemon --no-notify\n").encode()
    put(service/"run",original_run,0o700);put(service/"down",b"")
    old=q.strict.RunitAdapter(root,services,services.parent,sv,runsv,python.resolve(),root/"qa_unused_state.json",
       run_validator=lambda s,n:q.envgate.validate_dir(s,n,root,prefix,python.resolve(),runsv=runsv))
    def svcall(op):
        r=subprocess.run([str(sv),op,str(service)],env=env,capture_output=True,timeout=15)
        assert r.returncode==0,(op,r.returncode)
    def down(adapter):
        st=adapter.observe(q.NAME)
        return st if st["state"]=="down" else False
    def oldstop():
        assert (service/"down").is_file() and (service/"run").read_bytes()==original_run
        svcall("down");assert wait(lambda:down(old))["marker"];return True
    log=base/"runsv.log";sup=None;path=trusted/"config.json"
    try:
        with log.open("wb") as stream:sup=subprocess.Popen([str(runsv),str(service)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        assert wait(lambda:down(old))["marker"]
        with g.fixture_locks(root) as token:
            tx.prepare(root,stage,desc,token)
            t,r,ns=tx.apply_code(root,desc,token,oldstop)
            fixture.new_exact(root,t,r,ns);assert fixture.check_data(root)==before
            plan=tx.read_plan(t)
            c={"schema":1,"package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(home),
               "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
               "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/"adaptive_managed_worker_launcher_native_qa.py"),
               "launcher_sha":FILES["adaptive_managed_worker_launcher_native_qa.py"],"plan_sha":g.sha((t/tx.PLAN).read_bytes()),
               "receipt_sha":plan["receipt_sha256"],"policy_pin":plan["policy_pin"],"idle_timeout":120}
            pin=q.write_json(path,c)
            put(service/"run",q.expected_run(c,path,pin),0o700);(service/"down").unlink()
            a=q.IdleRunitAdapter(path,pin);assert down(a);svcall("up")
            wait(lambda:a.ready(q.NAME,None,"new"))
            who=a.observe(q.NAME);pid=who["pid"]
            assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists()
            print("NATIVE_WORKER_RUNSV_ACTUAL_IDLE_BOTH_LOCKS",flush=True)
            def policy_check(phase,folder,receipt,seals):return phase=="new" and q.state(c,path,pin)[0]=="IDLE"
            def idle_ready(phase):return a.ready(q.NAME,None,phase) and a.observe(q.NAME)["start_id"]==who["start_id"]
            def before_release(name):
                assert name=="before_release"
                intent=a.authorize_intent(token);assert q.validate_intent(c,path,pin)==intent
                assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists()
            assert tx.release(root,desc,token,"new",policy_check,idle_ready,before_release)
            assert not (root/g.JOURNAL).exists()
            time.sleep(.5);assert not list((trusted/"actions").iterdir())
            print("NATIVE_WORKER_DURABLE_RELEASE_BUT_LOCKS_HELD_NO_ACTION",flush=True)
        action=trusted/"actions"/f"worker-{pid}.json";wait(action.is_file,90)
        row,_=q.private_json(action);result=row["actual_native_managed_automejora"]
        assert row["identity"]["start_id"]==who["start_id"] and row["policy_pin"]==plan["policy_pin"]
        assert result["native_controlled_verifier"] is True and result["native_full_suite"] is False and result["native_compiled"]==204
        assert result["periodic_held"] is True and result["notifier_calls"]==0 and set(result["blocked_commands"])<={"sv"}
        assert set(p.name for p in (trusted/"actions").iterdir())=={"worker-started.json",action.name}
        state=json.loads((root/"estado_automejora.json").read_bytes());assert "qa_cache" not in state
        assert a.observe(q.NAME)["start_id"]==who["start_id"] and q.state(c,path,pin)[0]=="RELEASED"
        print("NATIVE_WORKER_ACTUAL_MANAGED_AUTOMEJORA",json.dumps(result,sort_keys=True),flush=True)
        with g.fixture_locks(root):
            fixture.new_exact(root,t,r,ns);assert fixture.check_data(root)==before
        assert (root/"memoria_telegram_offset.json").read_bytes()==b"499"
        # Separate real Python process with actual consumer lock and synthetic
        # transport, not a claim of supervised real Telegram process identity.
        tr=subprocess.run([str(python),"-I","-B",__file__,"--telegram-child",str(path),pin],env=env,capture_output=True,text=True,timeout=120)
        if tr.returncode:
            print(tr.stderr[-3000:],flush=True);raise AssertionError("native Telegram fixture")
        print(tr.stdout.strip(),flush=True)
        assert (root/"memoria_telegram_offset.json").read_bytes()==b"501"
        assert fixture.check_data(root)==before and {n:(root/n).read_bytes() for n in private}==private
        with g.fixture_locks(root):fixture.new_exact(root,t,r,ns)
        print("NATIVE_WORKER_ACTUAL_RELEASED_ENTRY_PASS_204_PLUS_10_PUBLIC_FIXTURE_NO_REAL_SERVICE",flush=True)
    finally:
        if sup is not None:
            subprocess.run([str(sv),"down",str(service)],env=env,capture_output=True,timeout=15)
            subprocess.run([str(sv),"exit",str(service)],env=env,capture_output=True,timeout=15)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
        if log.exists():print("NATIVE_WORKER_RUNSV_LOG",log.read_text(errors="replace")[-600:],flush=True)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--telegram-child":telegram_child(Path(sys.argv[2]),sys.argv[3])
    else:
        seed,stage,d=map(Path,sys.argv[1:]);source=json.loads(d.read_text());assert source["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
        desc=source["fixture"];old,new,extra=tx.identity(desc)
        assert (len(old),len(new),len(extra))==(112,204,10)
        assert g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new
        root=Path(os.environ["TMPDIR"]).resolve(strict=True)
        assert root.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
        print("NATIVE_WORKER_UID",os.getuid(),flush=True)
        with tempfile.TemporaryDirectory(prefix="luna-worker-entry-",dir=root) as tmp:main(seed,stage,desc,Path(tmp))
