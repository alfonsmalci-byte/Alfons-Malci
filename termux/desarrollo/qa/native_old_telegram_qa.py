#!/usr/bin/env python3
"""Actual old .43 Telegram local startup after rollback, synthetic transport.
Old automejora intentionally pre-held/down; never launches old tests.
"""
import os,json,shutil,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
assert sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,14,11)
assert os.getuid()>=10000 and os.uname().machine=="x86_64"
SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as tx
import adaptive_idle_boundary_qa as q
import adaptive_old_telegram_boundary_qa as o
FILES={
"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
"adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
"runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
"runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
"run_script_env_gate_qa.py":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
"adaptive_idle_boundary_qa.py":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
"adaptive_old_telegram_boundary_qa.py":"977769f47f2c56316d9de22426064fbf205d1d99235d4be48b06d39490a9dc4f",
"adaptive_old_telegram_runtime_qa.py":"d8ee8d7416cf346d9bef1f8230dc52dc62f88ca1ebdb573a8e8f3153cf7c80b3",
"native_old_telegram_launcher_qa.py":"3d5d41acc21710a0f06fcbc256888d30fd2575ab39d4c25b48cdb248f3d12f13",
"adaptive_worker_socket_filter_qa.py":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c"}
def put(p,b,mode=0o600):
    p.write_bytes(b);p.chmod(mode)
def wait(fn,timeout=30):
    end=time.monotonic()+timeout
    error=None
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError) as e:error=e
        time.sleep(.15)
    raise AssertionError("wait timeout "+repr(error))
def snapshot(root):
    names=(".env",".telegram_owner",".luna_pausar_actualizaciones","memoria_telegram_offset.json","memoria_privada.json","model.gguf","memory.sqlite","memoria_telegram.json")
    return {n:(g.sha((root/n).read_bytes()),(root/n).stat().st_mode) for n in names}
def main(seed,stage,desc,base):
    home=base/"home";home.mkdir(mode=0o700)
    root=home/"luna";shutil.copytree(seed,root)
    put(root/tx.LAB_MARK,tx.LAB_MARK_RAW)
    put(root/"memoria_telegram.json",b'{"10001":[{"role":"user","content":"synthetic old history"}]}\n')
    with sqlite3.connect(root/"memory.sqlite") as db:
        db.execute("create table objective(id integer primary key,title text)")
        db.execute("insert into objective values(1,'synthetic preserved')")
    (root/"memory.sqlite").chmod(0o600)
    before=snapshot(root)
    trusted=base/"trusted";trusted.mkdir(mode=0o700)
    for n,pin in FILES.items():
        b=(SOURCE/n).read_bytes();assert g.sha(b)==pin,n
        put(trusted/n,b)
    for n in ("ready","actions"):(trusted/n).mkdir(mode=0o700)
    prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
    python=prefix/"bin/python";runsv=prefix/"bin/runsv";sv=prefix/"bin/sv"
    services=base/"var"/"service";services.mkdir(parents=True,mode=0o700)
    service=services/o.NAME;service.mkdir(mode=0o700)
    auto=services/"luna-automejora";auto.mkdir(mode=0o700)
    auto_run=("#!"+str(prefix)+"/bin/sh\ncd "+str(root)+" || exit 1\nexec "+str(python)+" -u "+str(root/"automejora_luna.py")+" --daemon --no-notify\n").encode()
    put(auto/"run",auto_run,0o700);put(auto/"down",b"")
    env=dict(os.environ,HOME=str(home),PREFIX=str(prefix),PATH=str(prefix/"bin")+":"+os.environ["PATH"])
    def svcall(op,path):
        r=subprocess.run([str(sv),op,str(path)],env=env,capture_output=True,timeout=15)
        assert r.returncode==0,(op,r.returncode,r.stdout[-500:],r.stderr[-500:])
    with g.fixture_locks(root) as token:
        ro=g.capture(root,*tx.identity(desc),tx.PACKAGE_PIN,token)
        receiptsha=q.write_json(trusted/"old-receipt.json",ro)
    c={"schema":1,"kind":"old-running-fixture","package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(home),
               "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
               "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/"native_old_telegram_launcher_qa.py"),
               "launcher_sha":FILES["native_old_telegram_launcher_qa.py"],"receipt_sha":receiptsha,"idle_timeout":120}
    path=trusted/"old-config.json";pin=q.write_json(path,c)
    original_run=q.expected_run(c,path,pin);put(service/"run",original_run,0o700)
    old=o.OldAdapter(path,pin)
    def auto_down():
        a=old.observe("luna-automejora")
        return a["state"]=="down" and a["marker"] and (auto/"run").read_bytes()==auto_run and (auto/"down").read_bytes()==b""
    def tg_down():
        return old.observe(o.NAME)["state"]=="down" and not old._active_invocations(o.NAME)
    def proof(phase,pid,start_id):
        f=trusted/"actions"/f"old-{phase}-{pid}.json"
        if not f.is_file():return False
        v,_=q.private_json(f)
        expect="Resultado local: 87" if phase=="INITIAL" else "Resultado local: 20"
        assert v["phase"]==phase and v["identity"]["start_id"]==start_id and v["version"]=="8.0.43" and v["calculation"]==expect
        assert v["preserved_imports"]==0 and v["managed_imports"]>1 and v["maintenance"]=="HELD_NO_OLD_CYCLE" and v["synthetic_transport"] and v["cursor"]==499 and v["consumer_lock"]
        assert q.strict.consumer_lock(root/".luna_telegram.lock",pid)
        return v
    sups=[];logs=[]
    try:
        # Only old Telegram local startup actual; auto is pre-held/down from
        # before mutation, preserved exactly. No old actual auto execution.
        for svc in (auto,service):
            log=base/(svc.name+".log");logs.append(log)
            with log.open("wb") as stream:
                sups.append((svc,subprocess.Popen([str(runsv),str(svc)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)))
        assert wait(auto_down)
        def initial():
            a=old.observe(o.NAME)
            if a["state"]!="running":return False
            v=proof("INITIAL",a["pid"],a["start_id"])
            return (a,v) if v else False
        orig,initial_result=wait(initial)
        assert not orig["marker"] and auto_down() and snapshot(root)==before
        print("OLD_TG_ACTUAL_INITIAL_HANDLER_VERSION_CALC87_CONSUMER_LOCK",initial_result["managed_imports"],flush=True)
        with g.fixture_locks(root) as token:
            t,r,ns,_,_=tx.prepare(root,stage,desc,token);assert r==ro
            plan=tx.read_plan(t);assert plan["receipt_sha256"]==receiptsha
            binder={"schema":1,"package":q.PACKAGE,"receipt_sha":receiptsha,"plan_sha":g.sha((t/tx.PLAN).read_bytes())}
            q.write_json(trusted/"old-transition.json",binder)
            def stop_old():
                assert auto_down() and old.observe(o.NAME)["start_id"]==orig["start_id"] and q.strict.consumer_lock(root/".luna_telegram.lock",orig["pid"])
                svcall("down",service)
                assert wait(tg_down)
                assert not q.strict.consumer_lock(root/".luna_telegram.lock",orig["pid"])
                return True
            class AbortNew(Exception):pass
            def fail(point):
                if point=="new_phase_exact":raise AbortNew()
            try:tx.apply_code(root,desc,token,stop_old,fail)
            except AbortNew:pass
            else:raise AssertionError("new stop test absent")
            assert (root/g.JOURNAL).exists() and tg_down() and auto_down()
            t,r,ns=tx.rollback(root,desc,token,lambda:tg_down() and auto_down())
            o.old_exact(c,path);assert snapshot(root)==before
            assert (service/"run").read_bytes()==original_run and not (service/"down").exists() and tg_down() and auto_down()
            def old_policy(phase,folder,receipt,seals):
                return phase=="old" and auto_down() and g.verify_phase(root,receipt,seals,"old",token) and o.old_exact(c,path)==r and q.private_json(trusted/"old-transition.json")[0]==binder
            try:tx.release(root,desc,token,"old",old_policy,lambda phase:old.ready(o.NAME,orig["pid"],phase))
            except tx.Held as e:assert str(e)=="idle handshake not verified"
            else:raise AssertionError("release without old readiness")
            svcall("up",service)
            wait(lambda:old.ready(o.NAME,orig["pid"],"old"))
            restored=old.observe(o.NAME)
            assert restored["start_id"]!=orig["start_id"] and restored["pid"]!=orig["pid"] and not restored["marker"]
            assert len(list((trusted/"actions").iterdir()))==1
            assert not q.strict.consumer_lock(root/".luna_telegram.lock",restored["pid"]) and snapshot(root)==before and auto_down()
            print("OLD_TG_ACTUAL_RESTART_IDLE_NO_HANDLER_OR_CONSUMER_UNTIL_RELEASE",flush=True)
            def idle_ready(phase):
                return auto_down() and old.ready(o.NAME,orig["pid"],phase) and old.observe(o.NAME)["start_id"]==restored["start_id"]
            def authorize(name):
                assert name=="before_release"
                intent=old.authorize_old(token)
                assert intent["identity"]["start_id"]==restored["start_id"] and len(list((trusted/"actions").iterdir()))==1
            assert tx.release(root,desc,token,"old",old_policy,idle_ready,authorize)
            assert not (root/g.JOURNAL).exists()
            time.sleep(.6)
            assert len(list((trusted/"actions").iterdir()))==1
            assert not q.strict.consumer_lock(root/".luna_telegram.lock",restored["pid"])
            print("OLD_TG_ACTUAL_JOURNAL_RELEASE_LOCKS_HELD_NO_HANDLER",flush=True)
        restored_result=wait(lambda:proof("RESTORED",restored["pid"],restored["start_id"]))
        assert snapshot(root)==before and auto_down() and len(list((trusted/"actions").iterdir()))==2
        assert old.observe(o.NAME)["start_id"]==restored["start_id"]
        with g.fixture_locks(root):
            assert o.old_exact(c,path)==r
            g.verify_backup(t/"backup",r)
            p=tx.m.ManagedPolicy.load(root,t/tx.POLICY,plan["policy_pin"],tx.PACKAGE_PIN)
            try:p.ready()
            except tx.m.PolicyHeld:pass
            else:raise AssertionError("new policy ready on old code")
        print("OLD_TG_ACTUAL_RESTORED_HANDLER_VERSION_CALC20_CONSUMER_LOCK_AUTO_HELD",restored_result["managed_imports"],flush=True)
    finally:
        for svc,sup in reversed(sups):
            subprocess.run([str(sv),"down",str(svc)],env=env,capture_output=True,timeout=15)
            subprocess.run([str(sv),"exit",str(svc)],env=env,capture_output=True,timeout=15)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
        for log in logs:
            if log.exists():print("OLD_TG_LOG",log.name,log.read_text(errors="replace")[-2000:],flush=True)
if __name__=="__main__":
    seed,stage,d=map(Path,sys.argv[1:])
    assert g.sha(d.read_bytes())=="cd20eef40759d90b9b786c0b8808e76ff7d3e321835f97f4401cff0a4906bde7"
    source=json.loads(d.read_text());assert source["state"]=="HELD_PUBLIC_ONLY_SYNTHETIC_WORKER_FIXTURE"
    desc=source["fixture"]
    old,new,extra=tx.identity(desc)
    assert (len(old),len(new),len(extra))==(112,204,10)
    assert g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new
    root=Path(os.environ["TMPDIR"]).resolve(strict=True)
    assert root.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
    print("OLD_TG_NATIVE_UID",os.getuid(),flush=True)
    with tempfile.TemporaryDirectory(prefix="luna-old-telegram-",dir=root) as tmp:
        main(seed,stage,desc,Path(tmp))
    print("OLD_TG_NATIVE_FOCUSED_PASS_REAL_TRANSPORT_AND_AUTO_HELD",flush=True)
