"""HELD QA old-state degraded local-cycle startup boundary.
Exact public old code and recursive seals are verified before a separate
limited old automejora syntax and local derived-cache cycle fixture. Full autonomous cycle stays
HELD. No provider, production startup, repair or unknown tests.
"""
from pathlib import Path
import os,stat
import adaptive_lifecycle_seal_qa as g
import adaptive_idle_boundary_qa as q

FIELDS={"schema","kind","package","uid","root","home","prefix","service","python","python_real","runsv","launcher","launcher_sha","receipt_sha","idle_timeout"}
MARK=".luna_synthetic_fixture_ONLY"
NAME="luna-automejora"

def load_config(path,pin):
    path=Path(path);c,_=q.private_json(path,pin)
    if set(c)!=FIELDS or c["schema"]!=1 or c["kind"]!="old-running-fixture" or c["package"]!=q.PACKAGE or c["uid"]!=os.getuid() or c["idle_timeout"]!=120:
        raise q.IdleHeld("old config")
    for n in ("launcher_sha","receipt_sha"):
        if not isinstance(c[n],str) or not g.DIGEST.fullmatch(c[n]):raise q.IdleHeld("old digest")
    for n in ("root","home","prefix","service","python","python_real","runsv","launcher"):
        if not isinstance(c[n],str) or not q.SAFE_ABS.fullmatch(c[n]) or any(x in (".","..") for x in c[n].split("/")[1:]):raise q.IdleHeld("old path")
    root=Path(c["root"])
    for n in ("root","home","prefix","service"):
        with g.directory(Path(c[n])):pass
    if root.parent!=Path(c["home"]) or Path(c["service"]).name!=NAME or root.name!="luna" or not any(p.name.startswith("luna-old-local-") for p in root.parents):
        raise q.IdleHeld("old synthetic boundary")
    with g.directory(root) as fd:
        raw,mode,_=g.read_at(fd,MARK,64)
        if raw!=b"LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n" or mode!=0o600:raise q.IdleHeld("not synthetic")
    if Path(c["python"]).parent!=Path(c["prefix"])/"bin" or Path(c["python"]).resolve(strict=True)!=Path(c["python_real"]):
        raise q.IdleHeld("old python")
    if Path(c["runsv"]).parent!=Path(c["prefix"])/"bin" or Path(c["runsv"]).resolve(strict=True)!=Path(c["runsv"]):
        raise q.IdleHeld("old runsv")
    if path.name!="old-config.json" or Path(c["launcher"]).parent!=path.parent or root in path.parents or path.parent==root:
        raise q.IdleHeld("old launcher path")
    with g.directory(path.parent) as fd:
        raw,mode,_=g.read_at(fd,Path(c["launcher"]).name,g.MAX_FILE)
        if g.sha(raw)!=c["launcher_sha"] or mode!=0o600:raise q.IdleHeld("old launcher pin")
    for folder in ("ready","actions"):
        with g.directory(path.parent/folder):pass
    return c

def old_exact(c,path):
    root=Path(c["root"])
    r,_=q.private_json(Path(path).parent/"old-receipt.json",c["receipt_sha"])
    if r.get("schema")!=1 or r.get("package")!=c["package"] or len(r.get("managed_old",{}))!=112 or len(r.get("managed_new",{}))!=204 or len(r.get("preserved_top",{}))!=10:
        raise q.IdleHeld("old fixture receipt")
    # Reject unknown or importable top paths from names before opening them.
    with g.directory(root) as fd:
        names=os.listdir(fd)
        if len(names)>2048 or {n for n in names if n.endswith((".py",".sh"))}!=set(r["old_top"]) or any(n.lower().endswith((".pyc",".pyo",".so",".pyd",".dll",".dylib")) for n in names):raise q.IdleHeld("old unknown or compiled shadow")
    if g.top_snapshot(root)!=r["old_top"]:raise q.IdleHeld("old raw map")
    for n,x in r["old_seals"].items():g.same_tree(root/n,x)
    q.reject_package_shadows(root)
    for name,x in r["old_seals"][g.SEALS[0]]["files"].items():
        if "/" not in name:continue
        p=root/name
        with g.directory(p.parent) as fd:raw,mode,_=g.read_at(fd,p.name,g.MAX_FILE)
        if g.entry(raw,mode)!=x:raise q.IdleHeld("old preserved nested public bytes")
    return r

def exact_transition(c,path,r,*,pending):
    root=Path(c["root"]);t=root/q.TXN
    binder,_=q.private_json(Path(path).parent/"old-transition.json")
    if set(binder)!={"schema","package","receipt_sha","plan_sha"} or binder["schema"]!=1 or binder["package"]!=c["package"] or binder["receipt_sha"]!=c["receipt_sha"] or not isinstance(binder["plan_sha"],str) or not g.DIGEST.fullmatch(binder["plan_sha"]):
        raise q.IdleHeld("old transition binding")
    plan,_=q.private_json(t/q.PLAN,binder["plan_sha"])
    if set(plan)!={"schema","package","receipt_sha256","new_seals","policy_pin"} or plan["schema"]!=2 or plan["package"]!=c["package"] or plan["receipt_sha256"]!=c["receipt_sha"]:
        raise q.IdleHeld("old transition plan")
    g.validate_new_seals(r,plan["new_seals"])
    g.verify_backup(t/"backup",r)
    if pending and q.journal_receipt(c)!=r:raise q.IdleHeld("old pending receipt")
    return binder

def ready_value(c,pin,who,binder):
    return {"schema":1,"kind":"old-idle-fixture","config_pin":pin,"receipt_sha":c["receipt_sha"],"plan_sha":binder["plan_sha"],"identity":who}

def intent_value(c,pin,who,binder,ready_sha):
    return {"schema":1,"kind":"old-release-ready-fixture","config_pin":pin,"receipt_sha":c["receipt_sha"],"plan_sha":binder["plan_sha"],"identity":who,"ready_sha":ready_sha}

def state(c,path,pin,who):
    if load_config(path,pin)!=c:raise q.IdleHeld("old config changed")
    q.run_hash(c,path,pin)
    root=Path(c["root"])
    if any(os.path.lexists(root/n) for n in q.OTHER_JOURNALS) or os.path.lexists(Path(c["service"])/"down"):raise q.IdleHeld("other hold")
    r=old_exact(c,path)
    pending=os.path.lexists(root/g.JOURNAL);archived=os.path.lexists(root/q.TXN)
    if not pending and not archived:
        if os.path.lexists(Path(path).parent/"old-transition.json"):raise q.IdleHeld("unexpected initial transition")
        return "INITIAL"
    if not archived:raise q.IdleHeld("missing transaction")
    binder=exact_transition(c,path,r,pending=pending)
    if pending:return "IDLE"
    ready,raw=q.private_json(Path(path).parent/"ready"/q.ready_name(who))
    if ready!=ready_value(c,pin,who,binder):raise q.IdleHeld("old ready mismatch")
    intent,_=q.private_json(Path(path).parent/"old-release-ready.json")
    if intent!=intent_value(c,pin,who,binder,g.sha(raw)):raise q.IdleHeld("old intent mismatch")
    return "RESTORED"

def record_idle(c,path,pin,who):
    if state(c,path,pin,who)!="IDLE" or q.identity(c,path,pin,who["pid"])!=who:raise q.IdleHeld("old idle")
    binder,_=q.private_json(Path(path).parent/"old-transition.json")
    p=Path(path).parent/"ready"/q.ready_name(who);v=ready_value(c,pin,who,binder)
    if os.path.lexists(p):
        if q.private_json(p)[0]!=v:raise q.IdleHeld("old ready receipt changed")
    else:q.write_json(p,v)

def verified_idle(c,path,pin,pid):
    who=q.identity(c,path,pin,pid)
    if state(c,path,pin,who)!="IDLE":raise q.IdleHeld("not restored old idle")
    binder,_=q.private_json(Path(path).parent/"old-transition.json")
    value,raw=q.private_json(Path(path).parent/"ready"/q.ready_name(who))
    if value!=ready_value(c,pin,who,binder) or q.identity(c,path,pin,pid)!=who:raise q.IdleHeld("stale old ready")
    return who,binder,g.sha(raw)

class OldAdapter(q.IdleRunitAdapter):
    def __init__(self,path,pin):
        self.config_path=Path(path);self.config_pin=pin;self.config=load_config(path,pin)
        c=self.config;services=Path(c["service"]).parent
        q.strict.RunitAdapter.__init__(self,c["root"],services,services.parent,Path(c["prefix"])/"bin/sv",c["runsv"],c["python_real"],Path(c["root"])/"qa_unused_state.json",
              run_validator=lambda s,n:q.envgate.validate_dir(s,n,c["root"],c["prefix"],c["python_real"],runsv=c["runsv"]))
    def _run_hash(self,path,name):
        if name!=NAME:return q.strict.RunitAdapter._run_hash(self,path,name)
        if Path(path)!=Path(self.config["service"]) or load_config(self.config_path,self.config_pin)!=self.config:raise q.IdleHeld("old config changed")
        return q.run_hash(self.config,self.config_path,self.config_pin)
    def _identity(self,name,pid):
        if name!=NAME:return q.strict.RunitAdapter._identity(self,name,pid)
        return q.identity(self.config,self.config_path,self.config_pin,pid)["start_id"]
    def _active_invocations(self,n):
        found=q.strict.RunitAdapter._active_invocations(self,n)
        if n!=NAME:return found
        expected=Path(self.config["launcher"])
        for proc in Path("/proc").iterdir():
            if not proc.name.isdecimal():continue
            try:
                if proc.stat().st_uid!=os.getuid():continue
                try:argv=q.proc_argv(proc)
                except q.IdleHeld:continue
                for word in argv[1:]:
                    if Path(word).name!=expected.name:continue
                    p=Path(word)
                    if not p.is_absolute():p=(proc/"cwd").resolve(strict=True)/p
                    if p.resolve(strict=True)==expected:found.add(int(proc.name));break
            except (FileNotFoundError,ProcessLookupError):continue
            except PermissionError as exc:raise q.IdleHeld("own process unreadable") from exc
        return found
    def ready(self,n,old_pid,phase):
        if n!=NAME or phase!="old":return False
        try:
            now=self.observe(n)
            if now["state"]!="running" or now["pid"]==old_pid:return False
            verified_idle(self.config,self.config_path,self.config_pin,now["pid"])
            return True
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,RuntimeError):return False
    def authorize_old(self,token):
        c=self.config;p=self.config_path;pin=self.config_pin;root=Path(c["root"]);g.require_locks(root,token)
        now=self.observe(NAME)
        if now["state"]!="running":raise q.IdleHeld("old not running")
        who,binder,readysha=verified_idle(c,p,pin,now["pid"])
        r=old_exact(c,p);assert g.journal_read(root,c["receipt_sha"],c["package"],token)==r
        plan,_=q.private_json(root/q.TXN/q.PLAN,binder["plan_sha"])
        g.verify_phase(root,r,plan["new_seals"],"old",token)
        intent=intent_value(c,pin,who,binder,readysha)
        q.write_json(p.parent/"old-release-ready.json",intent)
        if verified_idle(c,p,pin,now["pid"])!=(who,binder,readysha):raise q.IdleHeld("old identity changed")
        g.verify_phase(root,r,plan["new_seals"],"old",token)
        return intent
