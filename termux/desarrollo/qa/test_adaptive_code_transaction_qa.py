#!/usr/bin/env python3
"""Synthetic code+seal transaction integration QA. No owner data/services."""
from __future__ import annotations
import hashlib,importlib,json,os,signal,shutil,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import adaptive_lifecycle_seal_qa as g
import adaptive_code_transaction_qa as a

def insist(cond,msg):
    if not cond:raise AssertionError(msg)

def check_data(root):
    names=(".env","memory.sqlite","model.gguf","config.json","cursor.txt")
    return {n:(hashlib.sha256((root/n).read_bytes()).hexdigest(),(root/n).stat().st_mode) for n in names}

def put(p,b):
    p.write_bytes(b);p.chmod(0o600)

def setup(seed,work,label):
    r=work/label;shutil.copytree(seed,r)
    r.chmod(0o700);put(r/a.LAB_MARK,a.LAB_MARK_RAW)
    # Earlier stage-only seed was intentionally schema-light; make the
    # separate integration fixture use the exact legacy manifest shape.
    for n in g.SEALS:
        p=r/n/"manifest.json";m=json.loads(p.read_bytes());m["creado"]="QA_SYNTHETIC_20261228";put(p,g.json_bytes(m))
    put(r/"model.gguf",b"GGUF_SYNTHETIC_OLD_MODEL");put(r/"config.json",b'{"synthetic":true}');put(r/"cursor.txt",b"499\n")
    (r/"memory.sqlite").unlink()
    with sqlite3.connect(r/"memory.sqlite") as db:
        db.execute("create table objective(id integer primary key, title text)")
        db.execute("insert into objective values(1,'synthetic preserved')")
    (r/"memory.sqlite").chmod(0o600)
    return r

SERVICE_SCRIPT=r"""
import os,pathlib,signal,sys,time
root=pathlib.Path(sys.argv[1]); f=pathlib.Path(sys.argv[2]); phase=sys.argv[3]
def mark(s):
 p=f.with_suffix('.tmp');p.write_text(s);os.replace(p,f)
def stop(*args):
 mark('STOPPED');raise SystemExit(0)
signal.signal(signal.SIGTERM,stop)
journal=root/'.luna_adaptive_lifecycle_HELD_QA.json'
if phase=='old-running':
 assert not journal.exists()
 mark('ACTIVE')
else:
 assert journal.exists()
 mark('IDLE:'+phase)
 while journal.exists():time.sleep(.02)
 mark('ACTIVE:'+phase)
while True:time.sleep(.02)
"""

def wait_mark(p,value,seconds=8):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        try:
            if p.read_text()==value:return True
        except FileNotFoundError:pass
        time.sleep(.025)
    return False

class Services:
    def __init__(self,root,folder):
        self.root=root;self.folder=folder;folder.mkdir(mode=0o700);self.processes=[];self.phase=""
    def start(self,phase):
        self.phase=phase
        assert not self.processes
        for n in ("telegram","automejora"):
            path=self.folder/(n+".mark")
            if path.exists():path.unlink()
            p=subprocess.Popen([sys.executable,"-I","-B","-c",SERVICE_SCRIPT,str(self.root),str(path),phase],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=self.folder)
            self.processes.append((p,path))
        expected="ACTIVE" if phase=="old-running" else "IDLE:"+phase
        assert all(wait_mark(path,expected) and p.poll() is None for p,path in self.processes)
        # Child transaction stop requests durable, fixture-authenticated PID/marker.
        put(self.folder/"pids.json",json.dumps([{"pid":p.pid,"marker":path.name} for p,path in self.processes]).encode())
    def idle(self,phase):
        return self.phase==phase and len(self.processes)==2 and all(p.poll() is None and wait_mark(path,"IDLE:"+phase,1) for p,path in self.processes)
    def active(self,phase):
        return len(self.processes)==2 and all(p.poll() is None and wait_mark(path,"ACTIVE:"+phase) for p,path in self.processes)
    def stop(self):
        stop_services(self.folder)
        for p,path in self.processes:
            p.wait(timeout=8)
        self.processes=[]
        return True
    def reap(self):
        for p,path in self.processes:p.wait(timeout=8)
        self.processes=[]
    def close(self):
        for p,path in self.processes:
            if p.poll() is None:p.terminate()
            p.wait(timeout=8)
        self.processes=[]

def stop_services(folder):
    f=folder/"pids.json"
    if not f.exists():return True
    rows=json.loads(f.read_text())
    for item in rows:
        path=folder/item["marker"]
        if path.exists() and path.read_text()=="STOPPED":continue
        os.kill(item["pid"],signal.SIGTERM)
        if not wait_mark(path,"STOPPED"):raise AssertionError("stop not proved")
    return True

def invoke_child(mode,root,stage,descriptor,folder,checkpoint):
    p=subprocess.run([sys.executable,"-I","-B",__file__,"--child",mode,str(root),str(stage),str(descriptor),str(folder),checkpoint],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=240)
    insist(p.returncode==-signal.SIGKILL,("actual process death",p.returncode,p.stdout[-1000:],p.stderr[-1000:]))

def child(args):
    mode,root,stage,d,fold,at=args
    root,stage,fold,descriptor=Path(root),Path(stage),Path(fold),Path(d)
    f=json.loads(descriptor.read_text())["fixture"]
    def ck(name):
        if name==at:
            put(fold/"killed.txt",name.encode());os.kill(os.getpid(),signal.SIGKILL)
    with g.fixture_locks(root) as token:
        if mode=="apply":
            a.prepare(root,stage,f,token,ck);a.apply_code(root,f,token,lambda:stop_services(fold),ck)
        else:a.rollback(root,f,token,lambda:stop_services(fold),ck)
    raise AssertionError("checkpoint not reached")

def old_exact(root,receipt):
    insist(g.top_snapshot(root)==receipt["old_top"],"old raw map/modes")
    for n,x in receipt["old_seals"].items():g.same_tree(root/n,x)

def new_exact(root,tx,r,ns):
    insist(g.top_hashes(root)==g.expected_new_top(r),"new full map")
    g.same_tree(root/g.SEALS[0],ns[g.SEALS[0]]);g.same_tree(root/g.SEALS[1],r["old_seals"][g.SEALS[1]])
    g.same_tree(tx/"old-active-archive",r["old_seals"][g.SEALS[0]])
    g.verify_backup(tx/"backup",r)

def main(seed,stage,descriptor):
    source=json.loads(descriptor.read_text());assert source["state"]=="HELD_SYNTHETIC_NOT_OWNER_ACTUAL_NOT_RELEASE"
    f=source["fixture"]
    old,new,extra=a.identity(f)
    insist(len(old)==112 and len(new)==204 and len(extra)==11,"fixture shape")
    insist(g.top_hashes(seed)=={**old,**extra} and g.top_hashes(stage)==new,"pinned fixtures")
    work=Path(tempfile.mkdtemp(prefix="luna-transaction-QA-"))
    passed=0
    # Successful transaction and release. No future policy integration claim:
    # strict fixture callback verifies phase/map, but actual policy is peer work.
    r=setup(seed,work,"success");svc=Services(r,work/"svc-success");before=check_data(r)
    svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            tx,rec,ns,_,_=a.prepare(r,stage,f,t)
            assert all(p.poll() is None for p,_ in svc.processes)
            tx,rec,ns=a.apply_code(r,f,t,svc.stop)
            new_exact(r,tx,rec,ns);assert check_data(r)==before
            plan=a.read_plan(tx);policy=a.m.ManagedPolicy.load(r,tx/a.POLICY,plan["policy_pin"],a.PACKAGE_PIN)
            try:
                with a.m.verified_imports(policy):raise AssertionError("pending imported")
            except a.m.PolicyHeld as e:assert str(e)=="pending transition"
            svc.start("new")
            try:a.release(r,f,t,"new",lambda *x:False,svc.idle)
            except a.Held:pass
            else:raise AssertionError("unverified policy released")
            assert (r/g.JOURNAL).exists() and svc.idle("new")
            def policy_callback(phase,tx,rec,ns):
                return phase=="new" and g.verify_phase(r,rec,ns,phase,t)
            assert a.release(r,f,t,"new",policy_callback,svc.idle)
            insist(not (r/g.JOURNAL).exists(),"journal release")
            insist(svc.active("new"),"post-release actual fixture service")
            assert policy.ready()
            with a.m.verified_imports(policy) as finder:
                mod=importlib.import_module("luna_recursos")
                assert mod.__file__==str(r/"luna_recursos.py") and finder.loaded==["luna_recursos.py"]
                try:importlib.import_module("test_fixture_side_effect")
                except ImportError:pass
                else:raise AssertionError("preserved code executed")
            del sys.modules["luna_recursos"]
            assert not (Path(tempfile.gettempdir())/"LUNA_MUST_NOT_EXECUTE").exists()
            try:a.rollback(r,f,t,svc.stop)
            except (a.Held,g.Held,OSError):pass
            else:raise AssertionError("committed rollback allowed")
            assert svc.active("new")
            new_exact(r,tx,rec,ns);assert check_data(r)==before
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_TRANSACTION_NEW_204_PLUS_11_PASS",flush=True)
    # Immediate failure after first code publication/exchange, destructive
    # rollback never touches preserved/unknown extras or protected state.
    changed=next(n for n in sorted(old) if old[n]!=new[n])
    for label,point in (("immediate-code","exchange:"+changed),("immediate-seal","tree_published")):
        r=setup(seed,work,label);svc=Services(r,work/("svc-"+label));before=check_data(r);svc.start("old-running")
        try:
            with g.fixture_locks(r) as t:
                tx,rec,ns,_,_=a.prepare(r,stage,f,t)
                def fail(name):
                    if name==point:raise RuntimeError("synthetic checkpoint failure")
                try:a.apply_code(r,f,t,svc.stop,fail)
                except RuntimeError as e:assert str(e)=="synthetic checkpoint failure"
                else:raise AssertionError("failure checkpoint absent")
                tx,rec,ns=a.rollback(r,f,t,svc.stop)
                old_exact(r,rec);assert check_data(r)==before
                svc.start("old")
                assert a.release(r,f,t,"old",lambda phase,*x:phase=="old",svc.idle)
                assert svc.active("old");old_exact(r,rec);assert check_data(r)==before
                plan=a.read_plan(tx);policy=a.m.ManagedPolicy.load(r,tx/a.POLICY,plan["policy_pin"],a.PACKAGE_PIN)
                try:policy.ready()
                except a.m.PolicyHeld:pass
                else:raise AssertionError(".44 policy trusted after old rollback")
        finally:svc.close()
        passed+=1;print("ACTUAL_SYNTHETIC_IMMEDIATE_ROLLBACK",label,flush=True)
    # Actual SIGKILL under separate process, locks then reacquired.
    for label,point in (("death-journal","journal_durable"),("death-code","exchange:"+changed),("death-seal","tree_published")):
        r=setup(seed,work,label);svc=Services(r,work/("svc-"+label));before=check_data(r);svc.start("old-running")
        try:
            invoke_child("apply",r,stage,descriptor,svc.folder,point)
            assert (svc.folder/"killed.txt").read_text()==point and (r/g.JOURNAL).exists()
            if point=="journal_durable":svc.stop()
            else:svc.reap()
            with g.fixture_locks(r) as t:
                tx,rec,ns=a.rollback(r,f,t,svc.stop)
                old_exact(r,rec);assert check_data(r)==before
                svc.start("old");assert a.release(r,f,t,"old",lambda phase,*x:phase=="old",svc.idle)
                assert svc.active("old");old_exact(r,rec);assert check_data(r)==before
        finally:svc.close()
        passed+=1;print("ACTUAL_SYNTHETIC_SIGKILL_ROLLBACK",label,flush=True)
    # Recovery interruption during actual code restoration; resume exact mixed
    # state then old seal. A second recovery must not delete new-path archives.
    r=setup(seed,work,"death-restore");svc=Services(r,work/"svc-death-restore");before=check_data(r);svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            a.prepare(r,stage,f,t);a.apply_code(r,f,t,svc.stop)
        invoke_child("rollback",r,stage,descriptor,svc.folder,"exchange:"+changed)
        assert (r/g.JOURNAL).exists()
        with g.fixture_locks(r) as t:
            tx,rec,ns=a.rollback(r,f,t,svc.stop)
            old_exact(r,rec);assert check_data(r)==before
            svc.start("old");assert a.release(r,f,t,"old",lambda phase,*x:phase=="old",svc.idle)
            assert svc.active("old")
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_SIGKILL_ROLLBACK_RESUMED",flush=True)
    # New path collision before journal and before service stop.
    r=setup(seed,work,"collision");svc=Services(r,work/"svc-collision");svc.start("old-running")
    try:
        n=next(iter(set(new)-set(old)));put(r/n,(stage/n).read_bytes());before=check_data(r);snap=g.top_snapshot(r)
        with g.fixture_locks(r) as t:
            try:a.prepare(r,stage,f,t)
            except (a.Held,g.Held):pass
            else:raise AssertionError("collision accepted")
        assert not (r/g.JOURNAL).exists() and g.top_snapshot(r)==snap and check_data(r)==before
        assert all(p.poll() is None for p,_ in svc.processes)
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_NEW_COLLISION_HELD_NO_MUTATION",flush=True)
    # Tampered preserved extra after mutation must fail before restoration.
    r=setup(seed,work,"changed-extra");svc=Services(r,work/"svc-changed-extra");svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            a.prepare(r,stage,f,t);a.apply_code(r,f,t,svc.stop)
            n=next(iter(extra));put(r/n,b"SYNTHETIC_UNKNOWN_EDIT");snap=g.top_snapshot(r)
            try:a.rollback(r,f,t,svc.stop)
            except (a.Held,g.Held):pass
            else:raise AssertionError("unknown edit overwritten")
            assert (r/g.JOURNAL).exists() and g.top_snapshot(r)==snap
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_UNKNOWN_EDIT_HOLD_NO_REPAIR",flush=True)

    # A missing explicit stop acknowledgment must hold before first mutation.
    r=setup(seed,work,"stop-false");svc=Services(r,work/"svc-stop-false");svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            tx,rec,ns,_,_=a.prepare(r,stage,f,t)
            try:a.apply_code(r,f,t,lambda:False)
            except a.Held as e:assert str(e)=="services not stopped"
            else:raise AssertionError("unverified stop accepted")
            assert (r/g.JOURNAL).exists() and all(p.poll() is None for p,_ in svc.processes)
            old_exact(r,rec)
            a.rollback(r,f,t,svc.stop)
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_UNVERIFIED_STOP_HELD_NO_CODE_MUTATION",flush=True)
    # This injection occurs after all earlier phase/policy/idle verifications.
    # Final checkpoint must not authorize stale verified state.
    r=setup(seed,work,"final-checkpoint-change");svc=Services(r,work/"svc-final-change");svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            a.prepare(r,stage,f,t);a.apply_code(r,f,t,svc.stop);svc.start("new")
            n=next(iter(extra))
            def alter(point):
                if point=="before_release":put(r/n,b"SYNTHETIC_FINAL_UNKNOWN_CHANGE")
            try:a.release(r,f,t,"new",lambda *x:True,svc.idle,alter)
            except (a.Held,g.Held):pass
            else:raise AssertionError("stale verified phase released")
            assert (r/g.JOURNAL).exists() and svc.idle("new")
            assert (r/n).read_bytes()==b"SYNTHETIC_FINAL_UNKNOWN_CHANGE"
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_FINAL_PHASE_CHANGE_HELD_NO_RELEASE",flush=True)

    # A mutable private policy receipt must not grant runtime/recovery trust.
    r=setup(seed,work,"policy-tamper");svc=Services(r,work/"svc-policy-tamper");svc.start("old-running")
    try:
        with g.fixture_locks(r) as t:
            tx,rec,ns,_,_=a.prepare(r,stage,f,t)
            put(tx/a.POLICY,(tx/a.POLICY).read_bytes()+b" ")
            try:a.apply_code(r,f,t,svc.stop)
            except a.m.PolicyHeld:pass
            else:raise AssertionError("altered policy accepted")
            assert (r/g.JOURNAL).exists() and all(p.poll() is None for p,_ in svc.processes)
            old_exact(r,rec)
    finally:svc.close()
    passed+=1;print("ACTUAL_SYNTHETIC_TAMPERED_MANAGED_POLICY_HELD",flush=True)
    assert passed==12
    print("ADAPTIVE_CODE_TRANSACTION_HOST_OR_NATIVE_QA_PASS",passed,flush=True)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--child":child(sys.argv[2:])
    else:
        if len(sys.argv)!=4:raise SystemExit("USO: test.py seed stage descriptor")
        main(*map(Path,sys.argv[1:]))
