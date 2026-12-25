"""LAB ONLY: original motor + real runit and actual old/new watcher.
Telegram/automejora replaced by two sleep processes; no network or private
data. Reuses pinned prior fixture setup, independently checks processes."""
from pathlib import Path
import ast,hashlib,importlib.util,difflib,sys,os,time,subprocess,re,shutil,contextlib,tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from manual_lifecycle_qa import Lifecycle,WATCHER,MAINS,NAMES,JOURNAL,ORIGINAL
from runit_identity_qa import process_identity,RunitAdapter,Transient

lab=Path(sys.argv[1]).resolve(strict=True)
assert lab.name=="luna-runit-key-lifecycle" and Path.home()==lab/"home"
# Previous fixture creates only owned lab children and synthetic transports.
# Load definitions, not its unrelated scenario executions.
old_code=(lab/"watcher_fixture.py").read_text()
assert hashlib.sha256(old_code.encode()).hexdigest()=="1bd6bcbb6e5eeb3390761a20a96a4dc8d86625c6866aac626611b8944668a48e"
start=old_code.index('scenario("absent",absent,worker=False)')
scope={"__name__":"fixture_defs","__file__":str(lab/"watcher_fixture.py")}
# In the prior fixture home and Luna were siblings. The known published
# boot script reads $HOME/luna, so use a genuine nested fixture root.
defs=old_code[:start]
anchor='        self.root=self.base/"luna";self.root.mkdir()\n        self.home=self.base/"home";self.home.mkdir()'
assert defs.count(anchor)==1
defs=defs.replace(anchor,'        self.home=self.base/"home";self.home.mkdir()\n        self.root=self.home/"luna";self.root.mkdir()')
exec(compile(defs,str(lab/"watcher_fixture.py"),"exec"),scope)
Case=scope["Case"];OLD=scope["OLD"];NEW=scope["NEW"]
sha=scope["sha"];wait=scope["wait"]
# Exact candidate full .43->861 from original motor descriptors.
old=lab/"exact43";new=lab/"quietQA"
def normal(s):return s.rstrip("\n")+"\n"
def h(s):return hashlib.sha256(normal(s).encode()).hexdigest()
def delta():
    changes={}
    for p in sorted(new.glob("*.py")):
        x=old/p.name;b=normal(p.read_text())
        if x.exists():
            a=normal(x.read_text())
            if a==b:continue
            assert p.name not in {"luna_actualizador_motor.py","luna_canal_entrega.py"}
            left,right=a.splitlines(keepends=True),b.splitlines(keepends=True)
            edits=[(i,j,"".join(right[k:l])) for tag,i,j,k,l in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if tag!="equal"]
            changes[p.name]={"base":h(a),"final":h(b),"ediciones":edits}
        else:changes[p.name]={"base":None,"final":h(b),"nuevo":b}
    return "BASES = "+repr({h((old/"sabiduria_luna.py").read_text()):changes})+"\n"
package=delta()
assert hashlib.sha256(package.encode()).hexdigest()=="849d46d4d0bed8540986b55d7dbd1c2f89ddf746211b94fa6f67f14afdd22e77"
class Supervisor:
    Transient=Transient
    def __init__(self,c,fail_new=False):
        self.c=c;self.paths=c.paths;self.fail_new=fail_new;self.failed_once=False;self.started_ns={}
        self.boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        # Actual adapter verifies watcher script, interpreter, runsv parent
        # and unmanaged duplicates; main sleepers remain fixture-only.
        self.identity=RunitAdapter(c.root,c.base/"services",c.base,c.sv if hasattr(c,"sv") else scope["sv"],scope["runsv"],sys.executable,c.state)
    def raw_status(self,n):return self.c.raw_status(n)
    def call(self,op,n):
        assert op in {"down","up"}
        if op=="up":self.started_ns[n]=time.time_ns()
        if n==WATCHER:
            self.c.calls.append((op,n))
            return self.identity.call(op,n)
        return self.c.command(op,n)
    def observe(self,n):
        if n==WATCHER:return self.identity.observe(n)
        if n not in self.paths:return {"state":"absent","pid":None,"start_id":None,"marker":False,"run_hash":None}
        p=self.paths[n];r=self.raw_status(n)
        if r.returncode:raise self.Transient("runit status")
        line=r.stdout.strip().split(";",1)[0].strip()
        marker=os.path.lexists(p/"down")
        run_hash=sha(p/"run")
        # Normal flags can change when a marker is added or supervisor
        # records normal state at startup. Never accept paused/want flags.
        m=re.fullmatch(r"run: "+re.escape(str(p))+r": \(pid ([1-9][0-9]*)\) [0-9]+s(?:, normally down)?",line)
        if m:
            pid=int(m[1])
            try:
                proc=Path(f"/proc/{pid}")
                if proc.stat().st_uid!=os.getuid():raise RuntimeError("foreign UID")
                if n==WATCHER:
                    identified=self.c.identify(pid)
                else:
                    # Explicit fixture-only identity; NOT a real Telegram
                    # or automejora process readiness claim.
                    argv=[v.decode() for v in (proc/"cmdline").read_bytes().split(b"\0") if v]
                    pp=re.search(r"(?m)^PPid:\s+(\d+)$",(proc/"status").read_text())
                    identified=argv==["/bin/sleep","600"] and bool(pp and int(pp[1])==self.c.supervisors[n].pid)
                if not identified:raise self.Transient("not verified process")
            except (OSError,ValueError):raise self.Transient("process unavailable") from None
            return {"state":"running","pid":pid,"start_id":process_identity(pid,self.boot),"marker":marker,"run_hash":run_hash}
        if re.fullmatch(r"down: "+re.escape(str(p))+r": [0-9]+s(?:, normally up)?",line):
            return {"state":"down","pid":None,"start_id":None,"marker":marker,"run_hash":run_hash}
        raise self.Transient("paused or transient")
    def ready(self,n,old_pid,phase):
        if n==WATCHER:
            wanted=NEW if phase=="new" else OLD
            state="coste_no_verificado" if phase=="new" else "activa"
            if not self.identity.ready(n,old_pid,phase):return False
            def check():
                try:s=self.observe(n)
                except self.Transient:return False
                return (s["state"]=="running" and s["pid"]!=old_pid and
                       any(e["event"]=="start" and e["pid"]==s["pid"] and e["sha"]==wanted for e in self.c.records()) and
                       self.c.state.exists() and self.c.state.stat().st_mtime_ns>=self.started_ns[n] and
                       self.c.read_state().get("brave",{}).get("estado")==state)
            confirmed=bool(wait(check,"real watcher readiness "+phase,timeout=10))
            if confirmed and self.fail_new and phase=="new" and not self.failed_once:
                # Induce refusal only AFTER actual new process start and
                # state write. Otherwise the child may be stopped before
                # sitecustomize emits start and the assertion races.
                self.failed_once=True;return False
            return confirmed
        a=self.observe(n);time.sleep(.12);b=self.observe(n)
        return a["state"]=="running" and a["pid"]==b["pid"] and a["pid"]!=old_pid

def load_motor(root):
    spec=importlib.util.spec_from_file_location("motor_exact_43",root/"luna_actualizador_motor.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

@contextlib.contextmanager
def context(c):
    previous=os.environ.copy();old_tmp=tempfile.tempdir
    os.environ.update(HOME=str(c.home),TMPDIR=str(c.home))
    tempfile.tempdir=str(c.home)
    try:yield
    finally:
        tempfile.tempdir=old_tmp
        os.environ.clear();os.environ.update(previous)

def prepare(name,**kwargs):
    c=Case(name,**kwargs)
    for p in old.glob("*.py"):
        if p.name!="gestor_keys_luna.py":shutil.copy2(p,c.root/p.name)
    # Actual old source and state; no overwrite of live watcher or data.
    assert sha(c.script)==OLD
    for n in ("memoria_telegram.json","modelo-prueba.gguf"):
        (c.root/n).write_bytes(b"synthetic durable bytes")
    c.before_data.update({n:(c.root/n).read_bytes() for n in ("memoria_telegram.json","modelo-prueba.gguf")})
    return c

def data(c):
    assert all((c.root/n).read_bytes()==v for n,v in c.before_data.items())
    # No original service disappeared; logger can remain during pauses.
    assert all(p.poll() is None for p in c.supervisors.values())

def code(c,want):
    target=new if want=="new" else old
    assert {p.name:h(p.read_text()) for p in c.root.glob("*.py")}=={p.name:h(p.read_text()) for p in target.glob("*.py")}
    assert not (c.root/ORIGINAL).exists() and not (c.root/JOURNAL).exists()
    data(c)

def run_case(name,fn,**kwargs):
    c=prepare(name,**kwargs)
    try:
        with context(c):
            m=load_motor(c.root)
            fn(c,m)
    finally:c.close()

def life(c,m,**kw):return Lifecycle(m,c.root,package,Supervisor(c),**kw)

def success(c,m):
    l=life(c,m);before=len(c.records());assert l.apply()=="new"
    code(c,"new")
    after=c.records()[before:]
    assert [r["sha"] for r in after if r["event"]=="start"]==[NEW]
    assert not any(x["event"] in {"notice","brave_probe","socket_denied"} for x in after)
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("MANUAL_QA_SUCCESS_ONE_GUARDED_WATCHER",flush=True)

def stopped(c,m):
    l=life(c,m);before=l.supervisor.observe(WATCHER)
    assert before["state"]=="down" and before["marker"]
    marker=(c.paths[WATCHER]/"down").stat().st_ino
    assert l.apply()=="new";code(c,"new")
    assert l.supervisor.observe(WATCHER)==before
    assert (c.paths[WATCHER]/"down").stat().st_ino==marker
    assert not any(n==WATCHER for op,n in c.calls)
    print("MANUAL_QA_WATCHER_PAUSED_PRESERVED",flush=True)

def absent(c,m):
    l=life(c,m);assert l.apply()=="new";code(c,"new")
    assert WATCHER not in l.supervisor.paths and not any(n==WATCHER for op,n in c.calls)
    print("MANUAL_QA_WATCHER_ABSENT_PRESERVED",flush=True)

def main_down(c,m):
    c.command("down",MAINS[0])
    l=life(c,m);wait(lambda:l.supervisor.observe(MAINS[0])["state"]=="down","main stopped")
    try:l.apply()
    except RuntimeError as e:assert "principal parado" in str(e)
    else:raise AssertionError("voluntary stop incorrectly accepted")
    code(c,"old")
    assert l.supervisor.observe(MAINS[0])["state"]=="down"
    print("MANUAL_QA_MAIN_STOPPED_ABSTAINS",flush=True)

def rollback(c,m):
    sup=Supervisor(c,fail_new=True)
    l=Lifecycle(m,c.root,package,sup);before=len(c.records())
    try:l.apply()
    except RuntimeError as e:assert "no acreditó" in str(e)
    else:raise AssertionError("readiness failure did not roll back")
    code(c,"old")
    assert sup.failed_once
    events=[r["sha"] for r in c.records()[before:] if r["event"]=="start"]
    assert events==[NEW,OLD],events
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("MANUAL_QA_READINESS_FAILURE_ROLLBACK",flush=True)

def crash(c,m,stage,want):
    # Abrupt process loss; runsv and actual watcher independent of installer.
    pid=os.fork()
    if pid==0:
        l=life(c,m,checkpoint=lambda s:os._exit(79) if s==stage else None)
        l.apply();os._exit(4)
    _,status=os.waitpid(pid,0)
    assert os.waitstatus_to_exitcode(status)==79,(stage,status)
    assert (c.root/JOURNAL).is_file()
    if stage.startswith("down:"):assert (c.root/ORIGINAL).is_file()
    if stage=="down:"+WATCHER:
        # Simulate supervisor interruption/restart while the durable hold
        # exists. runsv should honor down without a second watcher.
        marker=c.paths[WATCHER]/"down";before=marker.read_bytes()
        sup=c.supervisors[WATCHER]
        assert c.command("exit",WATCHER).returncode==0
        sup.wait(timeout=10)
        event_count=len(c.records())
        c.supervisors[WATCHER]=subprocess.Popen([str(scope["runsv"]),str(c.paths[WATCHER])],
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        wait(lambda:c.raw_status(WATCHER).returncode==0,"supervisor restarted")
        wait(lambda:c.observe()["state"]=="down","persistent hold on supervisor restart")
        time.sleep(.25)
        assert marker.read_bytes()==before
        assert not any(e["event"]=="start" for e in c.records()[event_count:])
        print("MANUAL_QA_SUPERVISOR_RESTART_HOLD_PRESERVED",flush=True)
    # New Lifecycle object / motor module, no in-memory state shared.
    l=life(c,load_motor(c.root))
    assert l.recover()==want
    code(c,want)
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("MANUAL_QA_INTERRUPTED_RECOVERED",stage,want,flush=True)

def unmanaged(c,m):
    env=os.environ.copy()
    env.update(HOME=str(c.home),PYTHONPATH=str(scope["hook"]),LUNA_QA_EVENTS=str(c.events),PYTHONDONTWRITEBYTECODE="1")
    worker=subprocess.Popen([sys.executable,"-u",str(c.script),"servicio"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    try:
        wait(lambda:any(e["event"]=="start" and e["pid"]==worker.pid for e in c.records()),"unmanaged fixture starts")
        l=life(c,m)
        try:l.apply()
        except RuntimeError as e:assert "no gestionado" in str(e)
        else:raise AssertionError("unmanaged watcher accepted")
        code(c,"old");assert worker.poll() is None
        print("MANUAL_QA_UNMANAGED_WATCHER_REFUSES_WITHOUT_KILL",flush=True)
    finally:
        worker.terminate();worker.wait(timeout=10)

def wrong_watcher(c,m):
    try:life(c,m).apply()
    except RuntimeError:pass
    else:raise AssertionError("wrong PID accepted")
    code(c,"old");assert not c.calls
    print("MANUAL_QA_WRONG_WATCHER_PROCESS_REFUSED",flush=True)

def foreign_hold(c,m):
    pid=os.fork()
    if pid==0:
        life(c,m,checkpoint=lambda s:os._exit(79) if s=="hold:"+WATCHER else None).apply()
        os._exit(4)
    _,status=os.waitpid(pid,0);assert os.waitstatus_to_exitcode(status)==79
    marker=c.paths[WATCHER]/"down";marker.write_bytes(b"synthetic new owner stop intent")
    try:life(c,load_motor(c.root)).recover()
    except RuntimeError as e:assert "pausa ajena" in str(e)
    else:raise AssertionError("foreign stop intent ignored")
    assert marker.read_bytes()==b"synthetic new owner stop intent"
    assert (c.root/JOURNAL).exists() and (c.root/ORIGINAL).exists()
    assert sha(c.script)==OLD
    data(c)
    print("MANUAL_QA_NEW_FOREIGN_HOLD_REFUSED_PRESERVED",flush=True)

run_case("manual-success",success)
run_case("manual-stopped",stopped,initially_down=True)
run_case("manual-absent",absent,worker=False)
run_case("manual-main-down",main_down)
run_case("manual-rollback",rollback)
run_case("manual-crash-hold",lambda c,m:crash(c,m,"hold:"+WATCHER,"old"))
run_case("manual-crash-down",lambda c,m:crash(c,m,"down:"+WATCHER,"old"))
run_case("manual-crash-ready",lambda c,m:crash(c,m,"ready:"+WATCHER,"old"))
run_case("manual-crash-release",lambda c,m:crash(c,m,"released:"+MAINS[0],"new"))
run_case("manual-unmanaged",unmanaged,worker=False)
run_case("manual-wrong-watcher",wrong_watcher,bad=True)
run_case("manual-foreign-hold",foreign_hold)
print("MANUAL_QA_TWELVE_RUNIT_CASES_LAB_ONLY_NO_PHONE",flush=True)
