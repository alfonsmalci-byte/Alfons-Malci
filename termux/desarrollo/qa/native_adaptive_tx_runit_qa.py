#!/usr/bin/env python3
"""Focused native transaction + actual runsv glue. Synthetic fixture ONLY."""
import hashlib,json,os,shutil,signal,subprocess,sys,tempfile,time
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
"native_adaptive_tx_runit_launcher_qa.py":"8fbf4c76c3dedb17bef3ae86057a12b1809cef47ce438fc0bc9ce2691301fb97"}
def put(p,b,mode=0o600):
    p.write_bytes(b);p.chmod(mode)
def wait(fn,timeout=25):
    end=time.monotonic()+timeout
    error=None
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError) as e:error=e
        time.sleep(.15)
    raise AssertionError("wait timeout "+repr(error))
def gate_once(seed,stage,desc,base,rollback):
    home=base/"home";home.mkdir(mode=0o700)
    root=fixture.setup(seed,home,"luna");before=fixture.check_data(root)
    trusted=base/"trusted";trusted.mkdir(mode=0o700)
    for n,pin in FILES.items():
        b=(SOURCE/n).read_bytes();assert g.sha(b)==pin,n
        put(trusted/n,b)
    for n in ("ready","actions"):(trusted/n).mkdir(mode=0o700)
    for n in g.LOCKS:
        if not (root/n).exists():put(root/n,b"")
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
        assert r.returncode==0,(op,r.returncode,r.stdout[-500:],r.stderr[-500:])
    def down(adapter):
        st=adapter.observe(q.NAME)
        if st["state"]!="down":return False
        return st
    def oldstop():
        assert (service/"down").is_file() and (service/"run").read_bytes()==original_run
        svcall("down")
        assert wait(lambda:down(old))["marker"]
        return True
    log=base/"runsv.log"
    sup=None
    path=trusted/"config.json"
    try:
        with log.open("wb") as stream:
            sup=subprocess.Popen([str(runsv),str(service)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        assert wait(lambda:down(old))["marker"]
        with g.fixture_locks(root) as token:
            tx.prepare(root,stage,desc,token)
            t,r,ns=tx.apply_code(root,desc,token,oldstop)
            fixture.new_exact(root,t,r,ns);assert fixture.check_data(root)==before
            plan=tx.read_plan(t)
            c={"schema":1,"package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(home),
               "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
               "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/"native_adaptive_tx_runit_launcher_qa.py"),
               "launcher_sha":FILES["native_adaptive_tx_runit_launcher_qa.py"],"plan_sha":g.sha((t/tx.PLAN).read_bytes()),
               "receipt_sha":plan["receipt_sha256"],"policy_pin":plan["policy_pin"],"idle_timeout":120}
            pin=q.write_json(path,c)
            # Replace only this isolated service script, with actual supervisor down.
            put(service/"run",q.expected_run(c,path,pin),0o700)
            (service/"down").unlink()
            a=q.IdleRunitAdapter(path,pin)
            assert down(a);svcall("up")
            wait(lambda:a.ready(q.NAME,None,"new"))
            who=a.observe(q.NAME);pid=who["pid"]
            assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists()
            print("TX_RUNIT_ACTUAL_IDLE_BOTH_LOCKS",rollback,pid,flush=True)
            def policy_check(phase,folder,receipt,seals):
                return phase=="new" and q.state(c,path,pin)[0]=="IDLE"
            def idle_ready(phase):
                return a.ready(q.NAME,None,phase) and a.observe(q.NAME)["start_id"]==who["start_id"]
            class AbortRelease(Exception):pass
            def before_release(name):
                assert name=="before_release"
                intent=a.authorize_intent(token)
                assert q.validate_intent(c,path,pin)==intent
                assert not list((trusted/"actions").iterdir()) and (root/g.JOURNAL).exists()
                if rollback:raise AbortRelease()
            if not rollback:
                assert tx.release(root,desc,token,"new",policy_check,idle_ready,before_release)
                assert not (root/g.JOURNAL).exists()
                time.sleep(.6)
                assert not list((trusted/"actions").iterdir())
                print("TX_RUNIT_DURABLE_RELEASE_BUT_LOCKS_HELD_NO_ACTION",flush=True)
            else:
                try:tx.release(root,desc,token,"new",policy_check,idle_ready,before_release)
                except AbortRelease:pass
                else:raise AssertionError("rollback checkpoint absent")
                assert (root/g.JOURNAL).exists() and not list((trusted/"actions").iterdir())
                def stop_new():
                    assert a.observe(q.NAME)["start_id"]==who["start_id"]
                    svcall("down")
                    assert wait(lambda:down(a))
                    assert not a._active_invocations(q.NAME)
                    return True
                t,r,ns=tx.rollback(root,desc,token,stop_new)
                fixture.old_exact(root,r);assert fixture.check_data(root)==before
                put(service/"run",original_run,0o700);put(service/"down",b"")
                assert wait(lambda:down(old))["marker"]
                assert (service/"run").read_bytes()==original_run
                try:tx.release(root,desc,token,"old",lambda phase,*x:phase=="old",lambda phase:False)
                except tx.Held as e:assert str(e)=="idle handshake not verified"
                else:raise AssertionError("old service falsely ready")
                assert (root/g.JOURNAL).exists()
                assert not list((trusted/"actions").iterdir())
                print("TX_RUNIT_ACTUAL_NEW_STOP_OLD_EXACT_PREHELD_SERVICE_RESTORED_JOURNAL_HELD",flush=True)
        if not rollback:
            action=trusted/"actions"/f"action-{pid}.json"
            wait(action.is_file,25)
            row,_=q.private_json(action)
            assert row["identity"]["start_id"]==who["start_id"] and row["loaded"]==["luna_recursos.py"] and row["policy_pin"]==plan["policy_pin"]
            assert len(list((trusted/"actions").iterdir()))==1
            assert a.observe(q.NAME)["start_id"]==who["start_id"]
            assert q.state(c,path,pin)[0]=="RELEASED"
            with g.fixture_locks(root):
                fixture.new_exact(root,t,r,ns);assert fixture.check_data(root)==before
            print("TX_RUNIT_ACTUAL_VERIFIED_MANAGED_IMPORT_AFTER_UNLOCK_204_PLUS_11_PASS",flush=True)
        else:
            assert not list((trusted/"actions").iterdir())
            fixture.old_exact(root,r);assert fixture.check_data(root)==before
            assert (root/g.JOURNAL).exists()
    finally:
        if sup is not None:
            subprocess.run([str(sv),"down",str(service)],env=env,capture_output=True,timeout=15)
            subprocess.run([str(sv),"exit",str(service)],env=env,capture_output=True,timeout=15)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
        if log.exists():print("TX_RUNIT_LOG_TAIL",log.read_text(errors="replace")[-500:],flush=True)

if __name__=="__main__":
    seed,stage,d=map(Path,sys.argv[1:])
    source=json.loads(d.read_text());assert source["state"]=="HELD_SYNTHETIC_NOT_OWNER_ACTUAL_NOT_RELEASE"
    desc=source["fixture"]
    old,new,extra=tx.identity(desc)
    assert (len(old),len(new),len(extra))==(112,204,11)
    assert g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new
    root=Path(os.environ["TMPDIR"]).resolve(strict=True)
    assert root.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
    print("TX_RUNIT_NATIVE_UID",os.getuid(),flush=True)
    with tempfile.TemporaryDirectory(prefix="luna-tx-runit-",dir=root) as tmp:
        for rollback in (True,):
            base=Path(tmp)/("rollback" if rollback else "success");base.mkdir(mode=0o700)
            gate_once(seed,stage,desc,base,rollback)
    print("TX_RUNIT_NATIVE_ROLLBACK_FOCUSED_PASS_QA_ONLY_OLD_RESTART_HELD",flush=True)
