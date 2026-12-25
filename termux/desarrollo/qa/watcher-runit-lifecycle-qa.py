"""QA ONLY: real runit and exact key-watcher sources in disposable Linux lab.
No production updater or channel changes, no real account, no network. Run
inside a separate network namespace with only loopback, as in workflow.
The intent file is a cooperating fixture controller, not a phone feature.
"""
from pathlib import Path
import ast,hashlib,io,json,os,re,shlex,shutil,signal,subprocess,sys,time,tempfile

lab=Path(sys.argv[1]).resolve(strict=True)
assert Path.home()==lab/"home"
assert lab.name=="luna-runit-key-lifecycle"
old=lab/"exact43"/"gestor_keys_luna.py"
new=lab/"quietQA"/"gestor_keys_luna.py"
OLD="4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee"
NEW="038a9ba0a7571727898a2981a6ff97b536960212ba7888f2802c89ffc25077cc"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old)==OLD and sha(new)==NEW
sv=lab/"bin/sv"; runsv=lab/"bin/runsv"
assert sv.is_file() and runsv.is_file()
hook=lab/"hook";hook.mkdir()
# This module runs in the worker process before the exact watcher code.
# It records only event kind/PID/source hash, never keys or request contents.
(hook/"sitecustomize.py").write_text(r'''
import hashlib,io,json,os,socket,sys,urllib.parse,urllib.request,urllib.error
from pathlib import Path
log=Path(os.environ["LUNA_QA_EVENTS"])
def event(kind,**extra):
    record=json.dumps({"event":kind,"pid":os.getpid(),**extra})+"\n"
    fd=os.open(log,os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
    try:os.write(fd,record.encode())
    finally:os.close(fd)
event("start",sha=hashlib.sha256(Path(sys.argv[0]).read_bytes()).hexdigest())
def deny(*a,**k):
    event("socket_denied")
    raise OSError("QA: no external network")
socket.socket.connect=socket.socket.connect_ex=socket.create_connection=socket.getaddrinfo=deny
class Reply(io.BytesIO):
    status=200
    def getcode(self):return self.status
def synthetic(req,*a,**k):
    u=urllib.parse.urlsplit(req.full_url)
    if u.hostname=="api.search.brave.com" and u.path=="/res/v1/web/search":
        event("brave_probe");return Reply(b"{}")
    if u.hostname=="api.telegram.org" and u.path.endswith("/getMe"):
        event("telegram_check");return Reply(b'{"ok":true}')
    if u.hostname=="api.telegram.org" and u.path.endswith("/sendMessage"):
        event("notice");return Reply(b'{"ok":true}')
    if u.hostname=="api.groq.com" and u.path=="/openai/v1/models":
        if (log.parent/"reject-groq").exists():
            raise urllib.error.HTTPError(None,401,"synthetic",{},None)
        return Reply(b"{}")
    raise AssertionError("unexpected synthetic request")
class Opener:
    def open(self,req,*a,**k):return synthetic(req,*a,**k)
urllib.request.urlopen=synthetic
urllib.request.build_opener=lambda *a,**k:Opener()
''')
def atomic(p,data):
    temp=p.with_name(p.name+".qa-new")
    temp.write_bytes(data);os.chmod(temp,0o600);os.replace(temp,p)
def wait(predicate,description,timeout=12):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        v=predicate()
        if v:return v
        time.sleep(.1)
    raise AssertionError(description)

class Case:
    def __init__(self,name,worker=True,guarded=False,bad=False,initially_down=False,missing_state=False,reject=False):
        self.base=lab/name;self.base.mkdir()
        self.root=self.base/"luna";self.root.mkdir()
        self.home=self.base/"home";self.home.mkdir()
        self.events=self.base/"events.jsonl"
        self.intent=self.base/"owner-intent";self.intent.write_text("0:running")
        self.script=self.root/"gestor_keys_luna.py"
        self.state=self.home/".config/luna/estado_keys.json"
        shutil.copy2(new if guarded else old,self.script)
        (self.root/".env").write_text("BRAVE_SEARCH_API_KEY=SYNTHETIC_BRAVE_QA\nTELEGRAM_TOKEN=123:SYNTHETIC_TELEGRAM_QA\nGROQ_API_KEY=SYNTHETIC_GROQ_QA\n")
        (self.root/".telegram_owner").write_text("123\n")
        (self.root/"memoria.json").write_text('{"synthetic":"history"}')
        if reject:(self.base/"reject-groq").touch()
        self.before_data={n:(self.root/n).read_bytes() for n in (".env",".telegram_owner","memoria.json")}
        self.paths={};self.supervisors={};self.calls=[]
        self.setup("luna-telegram","exec /bin/sleep 600")
        self.setup("luna-automejora","exec /bin/sleep 600")
        if worker:
            run="exec /bin/sleep 600" if bad else (
                "export HOME="+shlex.quote(str(self.home))+" PYTHONPATH="+shlex.quote(str(hook))+
                " LUNA_QA_EVENTS="+shlex.quote(str(self.events))+" PYTHONDONTWRITEBYTECODE=1\n"+
                "exec "+shlex.quote(sys.executable)+" -u "+shlex.quote(str(self.script))+" servicio")
            self.setup("luna-keys",run,logger=True,down=initially_down)
            if not bad and not initially_down:
                self.ready(NEW if guarded else OLD,"coste_no_verificado" if guarded else "activa")
                if not guarded:
                    wait(lambda:any(e["event"]=="notice" for e in self.records()),"old initial notice")
            if initially_down:
                wait(lambda:self.observe()["state"]=="down","initial persistent down")
                assert self.observe()["logger"] 
        self.telegram_pid=self.pid(self.status("luna-telegram"))
        self.automejora_pid=self.pid(self.status("luna-automejora"))
    def setup(self,name,run,logger=False,down=False):
        path=self.base/"services"/name;path.mkdir(parents=True)
        self.paths[name]=path
        (path/"run").write_text("#!/bin/sh\n"+run+"\n");(path/"run").chmod(0o700)
        if logger:
            (path/"log").mkdir()
            (path/"log/run").write_text("#!/bin/sh\nexec /bin/cat >/dev/null\n");(path/"log/run").chmod(0o700)
        if down:(path/"down").touch()
        self.supervisors[name]=subprocess.Popen([str(runsv),str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        wait(lambda:self.raw_status(name).returncode==0,"runsv ready "+name)
        if not down:wait(lambda:self.primary(self.raw_status(name)).startswith("run:"),"service run "+name)
        if logger:wait(lambda:"run: log:" in self.raw_status(name).stdout,"logger ready")
    def command(self,op,name):
        assert name in self.paths
        self.calls.append((op,name))
        return subprocess.run([str(sv),op,str(self.paths[name])],capture_output=True,text=True,timeout=8)
    def raw_status(self,name):
        return subprocess.run([str(sv),"status",str(self.paths[name])],capture_output=True,text=True,timeout=8)
    def status(self,name):
        r=self.raw_status(name)
        assert r.returncode==0,r.stderr
        return r.stdout
    @staticmethod
    def primary(r):return r.stdout.strip().split(";",1)[0].strip()
    @staticmethod
    def pid(s):
        m=re.search(r"^run: .*?: \(pid ([1-9][0-9]*)\)",s.split(";",1)[0])
        return int(m[1]) if m else None
    def records(self):
        if not self.events.exists():return []
        try:return [json.loads(x) for x in self.events.read_text().splitlines()]
        except json.JSONDecodeError:return [] # concurrent append, wait again
    def read_state(self):
        try:return json.loads(self.state.read_text())
        except (OSError,ValueError):return {}
    def ready(self,digest,brave_state,old_pid=None):
        def probe():
            try:s=self.observe()
            except RuntimeError:return False
            if s["state"]!="running" or s["pid"]==old_pid:return False
            if not any(x["event"]=="start" and x["pid"]==s["pid"] and x["sha"]==digest for x in self.records()):return False
            if self.read_state().get("brave",{}).get("estado")!=brave_state:return False
            return s
        return wait(probe,"watcher readiness "+digest[:8])
    def identify(self,pid):
        path=Path(f"/proc/{pid}")
        if path.stat().st_uid!=os.getuid():return False
        argv=[x.decode() for x in (path/"cmdline").read_bytes().split(b"\0") if x]
        # Verify exact worker command and direct parent in our isolated runit
        # fixture; a logger, sleeper or unrelated Python is not this watcher.
        if argv!=[sys.executable,"-u",str(self.script),"servicio"]:return False
        status=(path/"status").read_text()
        m=re.search(r"(?m)^PPid:\s+(\d+)$",status)
        return bool(m and int(m[1])==self.supervisors["luna-keys"].pid)
    def observe(self):
        if "luna-keys" not in self.paths:
            return dict(state="absent",pid=None,logger=False,marker=False)
        path=self.paths["luna-keys"];r=self.raw_status("luna-keys")
        line=self.primary(r);logger="; run: log:" in r.stdout
        marker=(path/"down").exists()
        # Do not grep the full status string: the fixture/service path itself
        # can contain words such as "paused". Exact status grammar below
        # rejects paused, transient want-up/down and other suffixes.
        if r.returncode:
            raise RuntimeError("ambiguous watcher")
        if re.fullmatch(r"down: "+re.escape(str(path))+r": [0-9]+s(?:, normally up)?",line):
            return dict(state="down",pid=None,logger=logger,marker=marker)
        if re.fullmatch(r"run: "+re.escape(str(path))+r": \(pid [1-9][0-9]*\) [0-9]+s",line) and not marker:
            pid=self.pid(r.stdout)
            try:
                if not self.identify(pid):raise RuntimeError("unverified watcher")
            except (OSError,ValueError):raise RuntimeError("unverified watcher") from None
            return dict(state="running",pid=pid,logger=logger,marker=marker)
        raise RuntimeError("ambiguous watcher")
    def setstate(self,op,expected):
        r=self.command(op,"luna-keys");assert r.returncode==0,r.stderr
        # During exec startup the runit pid can briefly precede the exec.
        def probe():
            try:
                got=self.observe()
                return got if got["state"]==expected else False
            except RuntimeError:return False
        return wait(probe,"watcher "+expected)
    def reload_candidate(self,fail=False,stop_intent=False):
        """Experimental fixture controller. Not authorized production motor."""
        plan=self.observe();orig=self.script.read_bytes()
        if plan["state"] in {"absent","down"}:
            atomic(self.script,new.read_bytes())
            assert self.observe()==plan
            return "kept-"+plan["state"]
        prev_state=self.state.read_bytes()
        intent=self.intent.read_text()
        runhash=sha(self.paths["luna-keys"]/"run")
        # Reobserve before any operation, then use fixture cooperating intent.
        # Cannot guarantee atomicity with noncooperating external sv commands.
        assert self.observe()==plan and sha(self.paths["luna-keys"]/"run")==runhash
        self.setstate("down","down")
        if stop_intent:self.intent.write_text("1:stopped")
        try:
            if self.intent.read_text()!=intent:raise RuntimeError("new stop intent")
            assert sha(self.paths["luna-keys"]/"run")==runhash
            atomic(self.script,new.read_bytes())
            self.setstate("up","running")
            ready=self.ready(NEW,"coste_no_verificado",old_pid=plan["pid"])
            time.sleep(.25) # synchronous synthetic notification follows state flush
            if fail:raise RuntimeError("induced readiness refusal")
            assert self.intent.read_text()==intent
            return "guarded-live"
        except Exception:
            # Never emit success after failed readiness/change of intent.
            if self.observe()["state"]=="running":self.setstate("down","down")
            atomic(self.script,orig);atomic(self.state,prev_state)
            if self.intent.read_text()==intent:
                self.setstate("up","running")
                self.ready(OLD,"activa")
                time.sleep(.25)
                return "rolled-back"
            return "kept-new-stop"
    def data_intact(self):
        assert all((self.root/n).read_bytes()==v for n,v in self.before_data.items())
        assert self.pid(self.status("luna-telegram"))==self.telegram_pid 
        assert self.supervisors["luna-telegram"].poll() is None
        assert self.pid(self.status("luna-automejora"))==self.automejora_pid
    def close(self):
        for name,proc in self.supervisors.items():
            if proc.poll() is not None:continue
            try:
                self.command("cont",name);self.command("exit",name)
                proc.wait(timeout=10)
            except Exception:
                # only our own fixture supervisor process group
                os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=4)

def scenario(name,fn,**kwargs):
    c=Case.__new__(Case)
    try:
        c.__init__(name,**kwargs)
        fn(c);c.data_intact()
    finally:
        if hasattr(c,"supervisors"):c.close()

def absent(c):
    assert c.reload_candidate()=="kept-absent"
    assert not c.calls and c.observe()["state"]=="absent"
    print("LUNA_QA_RUNIT_WATCHER_ABSENT_STAYS_ABSENT",flush=True)
def stopped(c):
    c.setstate("down","down")
    assert "normally up" in c.status("luna-keys").split(";",1)[0]
    assert c.observe()["logger"]
    oldcalls=list(c.calls)
    assert c.reload_candidate()=="kept-down" and c.calls==oldcalls
    assert c.observe()["state"]=="down" and c.observe()["logger"]
    print("LUNA_QA_RUNIT_WATCHER_VOLUNTARY_STOP_LOGGER_PRESERVED",flush=True)
def persistent(c):
    assert c.observe()["state"]=="down" and c.observe()["marker"] and c.observe()["logger"]
    assert c.reload_candidate()=="kept-down" and not c.calls
    assert c.observe()["marker"]
    print("LUNA_QA_RUNIT_WATCHER_PERSISTENT_STOP_PRESERVED",flush=True)
def live(c):
    previous=c.observe();before=len(c.records());notices=sum(e["event"]=="notice" for e in c.records())
    assert c.reload_candidate()=="guarded-live"
    now=c.observe();after=c.records()[before:]
    assert now["pid"]!=previous["pid"]
    assert len([e for e in after if e["event"]=="start"])==1
    assert not any(e["event"] in {"brave_probe","notice","socket_denied"} for e in after)
    assert c.calls==[("down","luna-keys"),("up","luna-keys")]
    assert sum(e["event"]=="notice" for e in c.records())==notices
    print("LUNA_QA_RUNIT_WATCHER_ONE_GUARDED_RELOAD_QUIET",flush=True)
def rollback(c):
    before=len(c.records())
    assert c.reload_candidate(fail=True)=="rolled-back"
    assert sha(c.script)==OLD and c.observe()["state"]=="running"
    after=c.records()[before:]
    assert [e["sha"] for e in after if e["event"]=="start"]==[NEW,OLD]
    assert not any(e["event"] in {"notice","socket_denied"} for e in after)
    assert c.calls==[("down","luna-keys"),("up","luna-keys"),("down","luna-keys"),("up","luna-keys")]
    print("LUNA_QA_RUNIT_WATCHER_READINESS_FAILURE_ROLLBACK_QUIET",flush=True)
def new_stop(c):
    before=len(c.records())
    assert c.reload_candidate(stop_intent=True)=="kept-new-stop"
    assert sha(c.script)==OLD and c.observe()["state"]=="down" and c.observe()["logger"]
    assert c.calls==[("down","luna-keys")]
    assert not any(e["event"]=="start" for e in c.records()[before:])
    print("LUNA_QA_RUNIT_WATCHER_NEW_COOPERATIVE_STOP_PRESERVED",flush=True)
def unverified(c):
    try:c.reload_candidate()
    except RuntimeError:pass
    else:raise AssertionError("unverified process accepted")
    assert not c.calls and sha(c.script)==OLD
    print("LUNA_QA_RUNIT_WATCHER_UNVERIFIED_PROCESS_REJECTED",flush=True)
def paused(c):
    c.command("pause","luna-keys")
    prefix="run: "+str(c.paths["luna-keys"])+": "
    wait(lambda:"paused" in c.status("luna-keys").split(";",1)[0].removeprefix(prefix),"paused")
    original=list(c.calls)
    try:c.reload_candidate()
    except RuntimeError:pass
    else:raise AssertionError("paused accepted")
    assert c.calls==original and sha(c.script)==OLD
    c.command("cont","luna-keys")
    print("LUNA_QA_RUNIT_WATCHER_PAUSED_REJECTED",flush=True)
def fresh(c):
    # Initial healthy startup must be quiet even without old state.
    time.sleep(.2)
    assert not any(e["event"] in {"notice","brave_probe","socket_denied"} for e in c.records())
    assert c.read_state()["brave"]["estado"]=="coste_no_verificado"
    print("LUNA_QA_RUNIT_WATCHER_FRESH_START_QUIET",flush=True)
def genuine(c):
    wait(lambda:any(e["event"]=="notice" for e in c.records()),"genuine failure alert")
    assert c.read_state()["groq"]["estado"]=="rechazada"
    assert not any(e["event"] in {"brave_probe","socket_denied"} for e in c.records())
    assert sum(e["event"]=="notice" for e in c.records())==1
    print("LUNA_QA_RUNIT_WATCHER_GENUINE_AUTH_FAILURE_RETAINED",flush=True)

scenario("absent",absent,worker=False)
scenario("stopped",stopped)
scenario("persistent",persistent,initially_down=True)
scenario("live",live)
scenario("rollback",rollback)
scenario("new-stop",new_stop)
scenario("unverified",unverified,bad=True)
scenario("paused",paused)
scenario("fresh",fresh,guarded=True)
scenario("genuine",genuine,guarded=True,reject=True)
print("LUNA_QA_RUNIT_WATCHER_10_CASES_LAB_ONLY_NO_PRODUCTION",flush=True)
