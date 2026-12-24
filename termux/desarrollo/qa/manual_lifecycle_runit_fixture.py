"""LAB ONLY: original motor + real runit and actual old/new watcher.
Telegram/automejora replaced by two sleep processes; no network or private
data. Reuses pinned prior fixture setup, independently checks processes."""
from pathlib import Path
import ast,hashlib,importlib.util,difflib,sys,os,time,subprocess,re,shutil,contextlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from manual_lifecycle_qa import Lifecycle,WATCHER,MAINS,NAMES,JOURNAL,ORIGINAL

lab=Path(sys.argv[1]).resolve(strict=True)
assert lab.name=="luna-runit-key-lifecycle" and Path.home()==lab/"home"
# Previous fixture creates only owned lab children and synthetic transports.
# Load definitions, not its unrelated scenario executions.
old_code=(lab/"watcher_fixture.py").read_text()
assert hashlib.sha256(old_code.encode()).hexdigest()=="1bd6bcbb6e5eeb3390761a20a96a4dc8d86625c6866aac626611b8944668a48e"
start=old_code.index('scenario("absent",absent,worker=False)')
scope={"__name__":"fixture_defs","__file__":str(lab/"watcher_fixture.py")}
exec(compile(old_code[:start],str(lab/"watcher_fixture.py"),"exec"),scope)
Case=scope["Case"];OLD=scope["OLD"];NEW=scope["NEW"]
sha=scope["sha"];wait=scope["wait"]
# Exact candidate full .43->849 from original motor descriptors.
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
assert hashlib.sha256(package.encode()).hexdigest()=="60dd9f34f0e99669ec5776c57526d5d51ab01358fa948362308b3b1f5f62b1b1"
class Supervisor:
    class Transient(RuntimeError):pass
    def __init__(self,c,fail_new=False):
        self.c=c;self.paths=c.paths;self.fail_new=fail_new;self.failed_once=False;self.started_ns={}
    def raw_status(self,n):return self.c.raw_status(n)
    def call(self,op,n):
        assert op in {"down","up"}
        if op=="up":self.started_ns[n]=time.time_ns()
        return self.c.command(op,n)
    def observe(self,n):
        if n not in self.paths:return {"state":"absent","pid":None,"marker":False,"run_hash":None}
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
            return {"state":"running","pid":pid,"marker":marker,"run_hash":run_hash}
        if re.fullmatch(r"down: "+re.escape(str(p))+r": [0-9]+s(?:, normally up)?",line):
            return {"state":"down","pid":None,"marker":marker,"run_hash":run_hash}
        raise self.Transient("paused or transient")
    def ready(self,n,old_pid,phase):
        if n==WATCHER:
            wanted=NEW if phase=="new" else OLD
            state="coste_no_verificado" if phase=="new" else "activa"
            if self.fail_new and phase=="new" and not self.failed_once:self.failed_once=True;return False
            def check():
                try:s=self.observe(n)
                except self.Transient:return False
                return (s["state"]=="running" and s["pid"]!=old_pid and
                       any(e["event"]=="start" and e["pid"]==s["pid"] and e["sha"]==wanted for e in self.c.records()) and
                       self.c.state.exists() and self.c.state.stat().st_mtime_ns>=self.started_ns[n] and
                       self.c.read_state().get("brave",{}).get("estado")==state)
            return bool(wait(check,"real watcher readiness "+phase,timeout=10))
        a=self.observe(n);time.sleep(.12);b=self.observe(n)
        return a["state"]=="running" and a["pid"]==b["pid"] and a["pid"]!=old_pid

def load_motor(root):
    spec=importlib.util.spec_from_file_location("motor_exact_43",root/"luna_actualizador_motor.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

@contextlib.contextmanager
def context(c):
    previous=os.environ.copy()
    os.environ.update(HOME=str(c.home),TMPDIR=str(c.home))
    try:yield
    finally:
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
    assert [r["sha"] for r in c.records()[before:] if r["event"]=="start"]==[NEW,OLD]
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
    # New Lifecycle object / motor module, no in-memory state shared.
    l=life(c,load_motor(c.root))
    assert l.recover()==want
    code(c,want)
    assert all(not os.path.lexists(p/"down") for p in c.paths.values())
    print("MANUAL_QA_INTERRUPTED_RECOVERED",stage,want,flush=True)

run_case("manual-success",success)
run_case("manual-stopped",stopped,initially_down=True)
run_case("manual-absent",absent,worker=False)
run_case("manual-main-down",main_down)
run_case("manual-rollback",rollback)
run_case("manual-crash-hold",lambda c,m:crash(c,m,"hold:"+WATCHER,"old"))
run_case("manual-crash-down",lambda c,m:crash(c,m,"down:"+WATCHER,"old"))
run_case("manual-crash-ready",lambda c,m:crash(c,m,"ready:"+WATCHER,"old"))
run_case("manual-crash-release",lambda c,m:crash(c,m,"released:"+MAINS[0],"new"))
print("MANUAL_QA_NINE_RUNIT_CASES_LAB_ONLY_NO_PHONE",flush=True)
