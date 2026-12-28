#!/usr/bin/env python3
"""Actual old synthetic runsv running restoration QA; no old source execution."""
import os,json,shutil,subprocess,sys,tempfile,time
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,14,11)
assert os.getuid()>=10000 and os.uname().machine=="x86_64"
SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
import adaptive_idle_boundary_qa as q
import adaptive_old_running_boundary_qa as o
import test_adaptive_code_transaction_qa as fixture
FILES={
"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
"adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
"adaptive_idle_boundary_qa.py":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
"native_adaptive_tx_runit_launcher_qa.py":"8fbf4c76c3dedb17bef3ae86057a12b1809cef47ce438fc0bc9ce2691301fb97",
"adaptive_old_running_boundary_qa.py":"a7feeadca009ca00b346a1915a1cbae6f6fd705e19bdb6e8eb45bc466b79493b",
"native_old_running_launcher_qa.py":"3de3ba57b11e3c4bad3f6b4292b71a106ae9f46a0aa5b376781d95bdcc9dfbcd"}
def put(p,b,mode=0o600):
    p.write_bytes(b);p.chmod(mode)
def run_install(service,raw):
    p=service/"run-next"
    with g.directory(service) as fd:
        g.write_private_new(fd,p.name,raw,0o700)
        os.replace(p.name,"run",src_dir_fd=fd,dst_dir_fd=fd)
        os.fsync(fd)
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
def main(seed,stage,desc,base):
    home=base/"home";home.mkdir(mode=0o700)
    root=fixture.setup(seed,home,"luna");before=fixture.check_data(root)
    trusted_old=base/"trusted-old";trusted_new=base/"trusted-new"
    for trusted in (trusted_old,trusted_new):
        trusted.mkdir(mode=0o700)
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
    def svcall(op):
        r=subprocess.run([str(sv),op,str(service)],env=env,capture_output=True,timeout=15)
        assert r.returncode==0,(op,r.returncode,r.stdout[-500:],r.stderr[-500:])
    def down(adapter):
        st=adapter.observe(q.NAME)
        return st if st["state"]=="down" else False
    def stop(adapter,who):
        assert adapter.observe(q.NAME)["start_id"]==who["start_id"]
        svcall("down")
        assert wait(lambda:down(adapter))
        assert not adapter._active_invocations(q.NAME)
        return True
    def common(trusted,name):
        return {"schema":1,"package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(home),
               "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
               "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/name),"launcher_sha":FILES[name],"idle_timeout":120}
    with g.fixture_locks(root) as token:
        ro=g.capture(root,*tx.identity(desc),tx.PACKAGE_PIN,token)
        receiptsha=q.write_json(trusted_old/"old-receipt.json",ro)
    oc={**common(trusted_old,"native_old_running_launcher_qa.py"),"kind":"old-running-fixture","receipt_sha":receiptsha}
    op=trusted_old/"old-config.json";opin=q.write_json(op,oc)
    original_run=q.expected_run(oc,op,opin);put(service/"run",original_run,0o700)
    old=o.OldAdapter(op,opin)
    sup=None;log=base/"runsv.log"
    try:
        # Old service actually running before transition, only fixed synthetic
        # action receipt, no old product source executes, no original down marker.
        with log.open("wb") as stream:
            sup=subprocess.Popen([str(runsv),str(service)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        def initial():
            a=old.observe(q.NAME)
            if a["state"]!="running":return False
            p=trusted_old/"actions"/f"old-INITIAL-{a['pid']}.json"
            if not p.is_file():return False
            value,_=q.private_json(p)
            return a if value["identity"]["start_id"]==a["start_id"] and value["phase"]=="INITIAL" else False
        orig=wait(initial)
        assert not orig["marker"] and len(list((trusted_old/"actions").iterdir()))==1
        print("OLD_RUNIT_ACTUAL_RUNNING_INITIAL_SYNTHETIC",orig["pid"],flush=True)
        with g.fixture_locks(root) as token:
            t,r,ns,_,_=tx.prepare(root,stage,desc,token)
            assert r==ro
            plan=tx.read_plan(t);assert plan["receipt_sha256"]==receiptsha
            plan_sha=g.sha((t/tx.PLAN).read_bytes())
            binder={"schema":1,"package":q.PACKAGE,"receipt_sha":receiptsha,"plan_sha":plan_sha}
            q.write_json(trusted_old/"old-transition.json",binder)
            t,r,ns=tx.apply_code(root,desc,token,lambda:stop(old,orig))
            # New target supervised under exact new boundary, aborted before
            # releasing journal. No new managed import or action.
            nc={**common(trusted_new,"native_adaptive_tx_runit_launcher_qa.py"),"plan_sha":plan_sha,"receipt_sha":receiptsha,"policy_pin":plan["policy_pin"]}
            np=trusted_new/"config.json";npin=q.write_json(np,nc)
            run_install(service,q.expected_run(nc,np,npin))
            new=q.IdleRunitAdapter(np,npin)
            assert down(new);svcall("up")
            wait(lambda:new.ready(q.NAME,None,"new"))
            nw=new.observe(q.NAME)
            assert not list((trusted_new/"actions").iterdir())
            # Before transition release, verified idle actual new process stops
            # then old code/seal/extras/data restored via exact tx.rollback.
            t,r,ns=tx.rollback(root,desc,token,lambda:stop(new,nw))
            fixture.old_exact(root,r);assert fixture.check_data(root)==before
            run_install(service,original_run)
            assert (service/"run").read_bytes()==original_run and not (service/"down").exists()
            assert down(old)
            def old_policy(phase,folder,receipt,seals):
                return phase=="old" and g.verify_phase(root,receipt,seals,"old",token) and o.old_exact(oc,op)==r and q.private_json(trusted_old/"old-transition.json")[0]==binder
            try:tx.release(root,desc,token,"old",old_policy,lambda phase:old.ready(q.NAME,orig["pid"],phase))
            except tx.Held as e:assert str(e)=="idle handshake not verified"
            else:raise AssertionError("release without old restart")
            svcall("up")
            wait(lambda:old.ready(q.NAME,orig["pid"],"old"))
            restored=old.observe(q.NAME)
            assert restored["start_id"]!=orig["start_id"] and restored["pid"]!=orig["pid"] and not restored["marker"]
            assert len(list((trusted_old/"actions").iterdir()))==1 and not list((trusted_new/"actions").iterdir())
            print("OLD_RUNIT_ACTUAL_FRESH_OLD_IDLE_AFTER_EXACT_RESTORE",restored["pid"],flush=True)
            def old_ready(phase):
                return old.ready(q.NAME,orig["pid"],phase) and old.observe(q.NAME)["start_id"]==restored["start_id"]
            def authorize(name):
                assert name=="before_release"
                intent=old.authorize_old(token)
                assert intent["identity"]["start_id"]==restored["start_id"] and (root/g.JOURNAL).exists()
                assert len(list((trusted_old/"actions").iterdir()))==1
            assert tx.release(root,desc,token,"old",old_policy,old_ready,authorize)
            assert not (root/g.JOURNAL).exists()
            time.sleep(.6)
            assert len(list((trusted_old/"actions").iterdir()))==1
            print("OLD_RUNIT_AUTHORIZED_OLD_RELEASE_LOCKS_STILL_HELD_NO_ACTION",flush=True)
        action=trusted_old/"actions"/f"old-RESTORED-{restored['pid']}.json"
        wait(action.is_file)
        value,_=q.private_json(action)
        assert value["phase"]=="RESTORED" and value["identity"]["start_id"]==restored["start_id"] and value["receipt_sha"]==receiptsha
        assert old.observe(q.NAME)["start_id"]==restored["start_id"] and len(list((trusted_old/"actions").iterdir()))==2
        assert not list((trusted_new/"actions").iterdir())
        assert (service/"run").read_bytes()==original_run and not (service/"down").exists()
        with g.fixture_locks(root):
            fixture.old_exact(root,r);assert fixture.check_data(root)==before
            g.verify_backup(t/"backup",r)
            policy=tx.m.ManagedPolicy.load(root,t/tx.POLICY,plan["policy_pin"],tx.PACKAGE_PIN)
            try:policy.ready()
            except tx.m.PolicyHeld:pass
            else:raise AssertionError("new policy ready after old rollback")
        print("OLD_RUNIT_ACTUAL_RUNNING_RESTORED_EXACT_SYNTHETIC_ONLY_PASS",flush=True)
    finally:
        if sup is not None:
            subprocess.run([str(sv),"down",str(service)],env=env,capture_output=True,timeout=15)
            subprocess.run([str(sv),"exit",str(service)],env=env,capture_output=True,timeout=15)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
        if log.exists():print("OLD_RUNIT_LOG_TAIL",log.read_text(errors="replace")[-500:],flush=True)
if __name__=="__main__":
    seed,stage,d=map(Path,sys.argv[1:])
    source=json.loads(d.read_text());assert source["state"]=="HELD_SYNTHETIC_NOT_OWNER_ACTUAL_NOT_RELEASE"
    desc=source["fixture"]
    old,new,extra=tx.identity(desc)
    assert (len(old),len(new),len(extra))==(112,204,11)
    assert g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new
    root=Path(os.environ["TMPDIR"]).resolve(strict=True)
    assert root.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
    print("OLD_RUNIT_NATIVE_UID",os.getuid(),flush=True)
    with tempfile.TemporaryDirectory(prefix="luna-old-runit-",dir=root) as tmp:
        main(seed,stage,desc,Path(tmp))
    print("OLD_RUNIT_NATIVE_FOCUSED_PASS_PRODUCTION_RESTART_HELD",flush=True)
