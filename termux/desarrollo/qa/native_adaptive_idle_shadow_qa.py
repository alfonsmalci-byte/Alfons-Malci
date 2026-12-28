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
       "adaptive_idle_boundary_qa.py":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
       "adaptive_idle_launcher_qa.py":"fd980b2943f45191b0ea884dd08cbc13fcf534709108e6420c961eedd1c3cbb6"}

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
import sys
assert all(p and root!=Path(p).resolve() and root not in Path(p).resolve().parents for p in sys.path)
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

            # Three actual metadata shadow types (third-party package,
            # standard-library package, extension), plus symlink and FIFO
            # package init. Never read or execute marker-bearing contents.
            def blocked(label,make,remove):
                made=make()
                try:
                    assert a.ready(q.NAME,None,"new") is False
                    reject(lambda:q.state(config,path,pin))
                    time.sleep(.35)
                    assert not list(root.glob(".idle-import-*")) and not list(root.glob(".idle-action-*"))
                    assert not (root/"SHADOW_RAN").exists()
                    print("LUNA_IDLE_SHADOW_ACTUAL_HELD",label,flush=True)
                finally:remove(made)
                wait(idle)
            def package(name):
                d=root/name;d.mkdir(mode=0o700)
                put(d/"__init__.py",b"from pathlib import Path\nPath(__file__).parents[1].joinpath('SHADOW_RAN').write_text('BAD')\n")
                return d
            blocked("requests-package",lambda:package("requests"),shutil.rmtree)
            blocked("json-package",lambda:package("json"),shutil.rmtree)
            def extension():
                p=root/"requests.so";put(p,b"fake synthetic extension; never load");return p
            blocked("requests-extension",extension,lambda x:x.unlink())
            def alias():
                p=root/"foreign_package";p.symlink_to(trusted,target_is_directory=True);return p
            blocked("package-alias",alias,lambda x:x.unlink())
            def fifo():
                d=root/"foreign_pkg";d.mkdir(mode=0o700);os.mkfifo(d/"__init__.py",0o600);return d
            blocked("package-init-fifo-metadata-only",fifo,shutil.rmtree)
            # A nonimportable data/namespace directory remains untouched and
            # root is absent from sys.path during actual managed import.
            namespace=root/"data_namespace";namespace.mkdir(mode=0o700)
            put(namespace/"data.json",b'{"synthetic":true}')
            assert a.ready(q.NAME,None,"new") is True
            intent=a.authorize_intent(token)
            assert q.validate_intent(config,path,pin)==intent
            time.sleep(.3);assert not list(root.glob(".idle-import-*"))
            # Fault-injection only: simulate an incorrect unlink despite an
            # importable package introduced after intent. Real installer must
            # never perform this unlink: launcher remains HELD independently.
            shadow=package("requests")
            assert a.ready(q.NAME,None,"new") is False
            os.unlink(root/g.JOURNAL);os.fsync(token["fd"])
            time.sleep(.4);assert not list(root.glob(".idle-import-*"))
        time.sleep(.8)
        assert not list(root.glob(".idle-import-*")) and not (root/"SHADOW_RAN").exists()
        reject(lambda:q.state(config,path,pin))
        print("LUNA_IDLE_SHADOW_RELEASED_JOURNAL_STILL_HELD",flush=True)
        # Remove only the injected synthetic shadow. The trusted exact policy
        # and prior intent are now valid; same real supervisor can proceed.
        shutil.rmtree(shadow)
        wait(lambda:(root/(".idle-action-"+str(pid))).is_file(),20)
        assert (root/(".idle-import-"+str(pid))).is_file()
        assert len(list(root.glob(".idle-import-*")))==len(list(root.glob(".idle-action-*")))==1
        assert (namespace/"data.json").read_bytes()==b'{"synthetic":true}'
        assert not (root/"SHADOW_RAN").exists() and not (root/"PRESERVED_TEST_RAN").exists()
        assert m.ManagedPolicy.load(root,tx/q.POLICY,policy_pin,q.PACKAGE).ready()
        g.same_tree(tx/"old-active-archive",r["old_seals"][g.SEALS[0]])
        g.same_tree(root/g.SEALS[1],r["old_seals"][g.SEALS[1]])
        print("LUNA_IDLE_SHADOW_ACTUAL_EXACT_RELEASE_POSITIVE_ROOT_NOT_SYSPATH",flush=True)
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
    print("LUNA_IDLE_SHADOW_NATIVE_QA_ONLY_PASS_NO_RELEASE",flush=True)
