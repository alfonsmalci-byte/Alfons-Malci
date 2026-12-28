"""Actual signed SDK35 Termux runsv probe, synthetic only; no Luna service."""
import hashlib
import json
import os
import signal
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

assert sys.flags.isolated and sys.dont_write_bytecode
assert os.getuid()>=10000 and os.uname().machine=="x86_64"
assert sys.version_info[:3]==(3,14,11)
SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE)) # fixture-owned exact helper directory, not root
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import adaptive_idle_boundary_qa as q

FILES={"adaptive_lifecycle_seal_qa.py":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
       "adaptive_managed_maintenance_qa.py":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
       "runit_identity_qa.py":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
       "runit_identity_strict_qa.py":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
       "run_script_env_gate_qa.py":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
       "adaptive_idle_boundary_qa.py":"c554c439eb4e11e038ab0c208a47c2db4fd5a517ddf4da594e776b29bb257192",
       "adaptive_idle_launcher_qa.py":"95e4e7aeea4062977e21d36d9734c398e3bc59f5d4576cb299162b84624d30a5"}

def put(path,data,mode=0o600):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data);path.chmod(mode)
def hashes(files):return {n:g.sha(b) for n,b in files.items()}
def seal(path,files,version):
    path.mkdir(mode=0o700)
    for n,b in files.items():put(path/n,b)
    for d,_,_ in os.walk(path):Path(d).chmod(0o700)
    put(path/"manifest.json",g.json_bytes({"version":version,"creado":"QA idle fixture","files":hashes(files)}))
def wait(fn,timeout=12):
    end=time.monotonic()+timeout
    error=None
    while time.monotonic()<end:
        try:
            v=fn()
            if v:return v
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError) as exc:error=exc
        time.sleep(.15)
    raise AssertionError("wait timeout "+repr(error))
def reject(fn):
    try:v=fn()
    except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError):return
    if v is False:return
    raise AssertionError("unexpected acceptance")

def main(base):
    base=Path(base).resolve()
    root=base/"home"/"luna";root.mkdir(parents=True,mode=0o700)
    trusted=base/"trusted";trusted.mkdir(mode=0o700)
    for n,pin in FILES.items():
        b=(SOURCE/n).read_bytes();assert g.sha(b)==pin,n
        put(trusted/n,b)
    for n in ("ready","actions"):(trusted/n).mkdir(mode=0o700)
    for n in g.LOCKS:put(root/n,b"")
    old={"managed_action.py":b"raise AssertionError('old must never execute')\n",
         "automejora_luna.py":b"import time\ntime.sleep(30)\n"}
    new=dict(old)
    new["managed_action.py"]=b'''import os
from pathlib import Path
root=Path(__file__).parent
(root/(".idle-import-"+str(os.getpid()))).write_text("new\\n")
def perform():
    (root/(".idle-action-"+str(os.getpid()))).write_text("new\\n")
'''
    extra={"test_preserved_extra.py":b"from pathlib import Path\nPath(__file__).with_name('PRESERVED_TEST_RAN').write_text('BAD')\n"}
    for n,b in {**old,**extra}.items():put(root/n,b)
    seal(root/g.SEALS[0],{**old,**extra},"8.0.43")
    seal(root/g.SEALS[1],{"older/nested.py":b"VALUE = 1\n"},"8.0.42")
    prefix=Path(os.environ["PREFIX"]).resolve(strict=True)
    services=base/"var"/"service";services.mkdir(parents=True,mode=0o700)
    service=services/q.NAME;service.mkdir(mode=0o700)
    python=prefix/"bin/python";runsv=prefix/"bin/runsv";sv=prefix/"bin/sv"
    assert python.resolve(strict=True)==Path(sys.executable).resolve(strict=True)
    env=dict(os.environ,HOME=str(root.parent),PREFIX=str(prefix),PATH=str(prefix/"bin")+":"+os.environ["PATH"])
    log=base/"runsv.log";sup=None;owned=[]
    path=trusted/"config.json"
    try:
        # Simulate authenticated *new* adaptive phase under actual two flocks.
        with g.fixture_locks(root) as token:
            r=g.capture(root,hashes(old),hashes(new),hashes(extra),q.PACKAGE,token)
            tx=root/q.TXN;tx.mkdir(mode=0o700)
            backup=tx/"backup";backup.mkdir(mode=0o700)
            for n in {**old,**extra}:shutil.copy2(root/n,backup/n)
            for n in g.SEALS:shutil.copytree(root/n,backup/n)
            g.verify_backup(backup,r)
            for n,b in new.items():put(root/n,b)
            os.rename(root/g.SEALS[0],tx/"old-active-archive")
            seal(root/g.SEALS[0],new,"8.0.44")
            ns={n:g.optional_tree(root/n) for n in g.SEALS}
            modes={n:x["mode"] for n,x in g.top_snapshot(root).items()}
            policy=m.make_policy(hashes(new),hashes(extra),q.PACKAGE,ns[g.SEALS[1]],modes)
            policy_pin=m.save_policy(tx/q.POLICY,policy)
            receipt_sha=g.journal_write(root,r,token)
            plan={"schema":2,"package":q.PACKAGE,"receipt_sha256":receipt_sha,"new_seals":ns,"policy_pin":policy_pin}
            plan_sha=q.write_json(tx/q.PLAN,plan)
            config={"schema":1,"package":q.PACKAGE,"uid":os.getuid(),"root":str(root),"home":str(root.parent),
                    "prefix":str(prefix),"service":str(service),"python":str(python),"python_real":str(python.resolve(strict=True)),
                    "runsv":str(runsv.resolve(strict=True)),"launcher":str(trusted/"adaptive_idle_launcher_qa.py"),
                    "launcher_sha":FILES["adaptive_idle_launcher_qa.py"],"plan_sha":plan_sha,"receipt_sha":receipt_sha,"policy_pin":policy_pin,"idle_timeout":120}
            pin=q.write_json(path,config)
            put(service/"run",q.expected_run(config,path,pin),0o700)
            original_run=(service/"run").read_bytes()
            reject(lambda:q.envgate.validate(original_run,q.NAME,root,prefix,python.resolve(strict=True)))
            print("LUNA_IDLE_FROZEN_LEGACY_GRAMMAR_REJECTS_NEW_LAUNCHER",flush=True)
            # Existing runsv normally up; g.JOURNAL itself is adaptive hold.
            # No extra adaptive down flag that could race final journal unlink.
            with log.open("wb") as stream:
                sup=subprocess.Popen([str(runsv),str(service)],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            a=q.IdleRunitAdapter(path,pin)
            def idle(old_pid=None):
                st=a.observe(q.NAME)
                if st["state"]!="running" or st["pid"]==old_pid or not a.ready(q.NAME,old_pid,"new"):return False
                return st
            first=wait(idle,25);pid=first["pid"];owned.append(pid)
            assert not list(root.glob(".idle-import-*")) and not list(root.glob(".idle-action-*"))
            print("LUNA_IDLE_ACTUAL_RUNIT_READY_UNDER_BOTH_LOCKS",pid,first["start_id"],flush=True)

            # Actual foreign launcher exact argv but wrong supervisor, never
            # imports or creates ready marker. Wrong UID is actual /proc/1.
            foreign=subprocess.run(q.expected_argv(config,path,pin),cwd=root,env=env,capture_output=True,timeout=8)
            assert foreign.returncode==75 and b"HELD_IDENTITY" in foreign.stdout,(foreign.returncode,foreign.stdout,foreign.stderr)
            assert not list(root.glob(".idle-import-*"))
            reject(lambda:q.identity(config,path,pin,1))
            # Known harmless real processes, wrong executable/argv/parent/cwd.
            for args,cwd in ((["/system/bin/sleep","5"],root),
                             ([str(python),"-I","-B","-c","import time;time.sleep(5)"],root)):
                child=subprocess.Popen(args,cwd=cwd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:reject(lambda:q.identity(config,path,pin,child.pid))
                finally:child.terminate();child.wait(timeout=5)
            foreign2=subprocess.run(q.expected_argv(config,path,pin),cwd=base,env=env,capture_output=True,timeout=8)
            assert foreign2.returncode==75 and b"HELD_IDENTITY" in foreign2.stdout
            # Direct old exact-script invocation is unmanaged even with same
            # UID/python and cwd: duplicate detection stays conservative.
            old_child=subprocess.Popen([str(python),"-I","-B",str(root/"automejora_luna.py"),"--daemon"],env=env,cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                wait(lambda:old_child.pid in a._active_invocations(q.NAME))
                reject(lambda:a.observe(q.NAME));assert a.ready(q.NAME,None,"new") is False
            finally:old_child.terminate();old_child.wait(timeout=5)
            wait(idle)
            print("LUNA_IDLE_ACTUAL_FOREIGN_UID_ARGV_EXE_PARENT_CWD_DUPLICATE_HELD",flush=True)

            # Configuration/run/journal/plan/policy may be changed after an
            # idle marker exists; readiness rechecks exact live authority.
            def mutate(p):
                raw=p.read_bytes();mode=stat.S_IMODE(p.stat().st_mode)
                put(p,raw+b"\n",mode)
                try:
                    assert a.ready(q.NAME,None,"new") is False
                    time.sleep(.4);assert not list(root.glob(".idle-import-*"))
                finally:put(p,raw,mode)
                wait(idle)
            for p in (path,service/"run",root/g.JOURNAL,tx/q.PLAN,tx/q.POLICY,root/"managed_action.py"):
                mutate(p)
            # Other journals and foreign down marker always block both
            # readiness and action; not part of adaptive commit boundary.
            for p in [root/n for n in q.OTHER_JOURNALS]+[service/"down"]:
                put(p,b"foreign hold\n")
                try:assert a.ready(q.NAME,None,"new") is False;time.sleep(.4);assert not list(root.glob(".idle-import-*"))
                finally:p.unlink()
                wait(idle)
            # Even absence of journal is not release without bound intent.
            j=root/g.JOURNAL;jraw=j.read_bytes();j.unlink()
            try:
                assert a.ready(q.NAME,None,"new") is False;time.sleep(.5)
                assert not list(root.glob(".idle-import-*"))
            finally:put(j,jraw)
            wait(idle)
            print("LUNA_IDLE_ACTUAL_CHANGED_MISSING_RECEIPTS_MIXED_OTHER_HOLDS_HELD",flush=True)

            # Real supervised process death while pending, no action.
            old_ready=trusted/"ready"/q.ready_name(q.identity(config,path,pin,pid))
            original=q.identity(config,path,pin,pid)
            os.kill(pid,signal.SIGKILL)
            second=wait(lambda:idle(pid),25);pid2=second["pid"];owned.append(pid2)
            assert second["start_id"]!=original["start_id"] and old_ready.is_file()
            assert not list(root.glob(".idle-import-*"))
            intent=a.authorize_intent(token)
            time.sleep(.4);assert not list(root.glob(".idle-import-*"))
            # Restart after valid intent but before unlink: preserve stale
            # intent and bind a new exact idle PID receipt, never overwrite
            # unrecognized receipts.
            old_intent=(trusted/"release-ready.json").read_bytes()
            os.kill(pid2,signal.SIGKILL)
            third=wait(lambda:idle(pid2),25);pid3=third["pid"];owned.append(pid3)
            assert not list(root.glob(".idle-import-*"))
            newest=a.authorize_intent(token)
            assert newest!=intent
            assert (trusted/("release-stale-"+intent["idle_sha"]+".json")).read_bytes()==old_intent
            # A corrupted release intent is not accepted. Restore synthetic
            # exact receipt before authorized commit.
            ir=trusted/"release-ready.json";iraw=ir.read_bytes()
            put(ir,iraw+b"\n")
            reject(lambda:q.validate_intent(config,path,pin));time.sleep(.3);assert not list(root.glob(".idle-import-*"))
            put(ir,iraw)
            assert q.validate_intent(config,path,pin)==newest
            assert a.ready(q.NAME,None,"new") is True
            q.g.verify_phase(root,r,ns,"new",token)
            print("LUNA_IDLE_ACTUAL_TWO_REAL_PENDING_RESTARTS_STALE_INTENT_PRESERVED",flush=True)
            # Final journal unlink + dir fsync. No separate adaptive hold.
            os.unlink(root/g.JOURNAL);os.fsync(token["fd"])
            # Still holding installer locks: launcher cannot act/deadlock.
            time.sleep(.6);assert not list(root.glob(".idle-import-*"))
        # Lock release is now observable; launcher imports/acts once under
        # exact steady policy in its real runsv child app UID.
        def acted(pid):return (root/(".idle-action-"+str(pid))).is_file() and (root/(".idle-import-"+str(pid))).is_file()
        wait(lambda:acted(pid3),20)
        assert sorted(x.name for x in root.glob(".idle-action-*"))==[".idle-action-"+str(pid3)]
        assert m.ManagedPolicy.load(root,tx/q.POLICY,policy_pin,q.PACKAGE).ready()
        assert a.ready(q.NAME,None,"new") is False # released is NOT idle-ready
        print("LUNA_IDLE_ACTUAL_RELEASE_AFTER_DURABLE_UNLINK_AND_LOCKS",pid3,flush=True)
        # A normal post-release supervised restart uses the historical
        # verified intent without relying on stale readiness for new PID.
        os.kill(pid3,signal.SIGKILL)
        def running_new():
            st=a.observe(q.NAME)
            return st if st["state"]=="running" and st["pid"]!=pid3 and acted(st["pid"]) else False
        fourth=wait(running_new,25);pid4=fourth["pid"];owned.append(pid4)
        assert set(x.name for x in root.glob(".idle-action-*"))=={".idle-action-"+str(pid3),".idle-action-"+str(pid4)}
        assert set(x.name for x in root.glob(".idle-import-*"))=={".idle-import-"+str(pid3),".idle-import-"+str(pid4)}
        assert not (root/"PRESERVED_TEST_RAN").exists()
        g.same_tree(tx/"old-active-archive",r["old_seals"][g.SEALS[0]])
        g.same_tree(root/g.SEALS[1],r["old_seals"][g.SEALS[1]])
        print("LUNA_IDLE_ACTUAL_POST_RELEASE_RESTART_ONCE_AND_EXTRAS_PRESERVED",pid4,flush=True)
    finally:
        if sup is not None:
            subprocess.run([str(sv),"down",str(service)],env=env,capture_output=True,timeout=12)
            subprocess.run([str(sv),"exit",str(service)],env=env,capture_output=True,timeout=12)
            try:sup.wait(timeout=12)
            except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
            try:
                q.identity(config,path,pin,owned[-1])
            except (g.Held,q.strict.Transient,OSError,ValueError,RuntimeError,IndexError):pass
            else:raise AssertionError("owned process remained alive")
        if log.exists():print("LUNA_IDLE_ACTUAL_SERVICE_LOG_TAIL",log.read_text(errors="replace")[-800:],flush=True)
    print("LUNA_IDLE_ACTUAL_RUNIT_TERMINATION_PASS",flush=True)

if __name__=="__main__":
    root=Path(os.environ["TMPDIR"]).resolve(strict=True)
    assert os.environ["HOME"]=="/data/data/com.termux/files/home"
    assert root.parent==(Path(os.environ["HOME"])/"luna-qa").resolve(strict=True)
    print("LUNA_IDLE_ACTUAL_UID",os.getuid(),os.uname().machine,flush=True)
    with tempfile.TemporaryDirectory(prefix="luna-idle-native-",dir=root) as tmp:main(tmp)
    print("LUNA_IDLE_ACTUAL_NATIVE_QA_ONLY_PASS_NO_RELEASE",flush=True)
