"""HELD QA only: exact no-site automejora idle launcher boundary.
Uses unchanged pinned frozen runit identity/env helpers. Not a generic service
grammar extension, production script, installer, bot, or provider. Journal
unlink remains the sole transaction release boundary; release intent is
evidence of authorized readiness, never sufficient while any hold exists.
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as m
import runit_identity_strict_qa as strict
import run_script_env_gate_qa as envgate

NAME="luna-automejora"
TXN=".luna_adaptive_code_HELD_QA"
PLAN="plan.json"
POLICY="managed-policy-pending.json"
PACKAGE="3937d76dd08196ea0719c6978367e98c439dcb91cbffea9ec6174fe4ac312af6"
OTHER_JOURNALS=(".luna_transaccion_actualizacion.json",".luna_manual_lifecycle_qa.json")
FIELDS={"schema","package","uid","root","home","prefix","service","python","python_real","runsv","launcher","launcher_sha","plan_sha","receipt_sha","policy_pin","idle_timeout","stdlib","runtime_lib"}
TOKEN=re.compile(r"[a-f0-9-]{36}:[0-9]+")
SAFE_ABS=re.compile(r"/[A-Za-z0-9_./-]{1,512}")
class IdleHeld(g.Held):pass

def private_json(path,expected=None):
    path=Path(path)
    with g.directory(path.parent) as fd:raw,mode,_=g.read_at(fd,path.name,g.MAX_MANIFEST)
    if mode!=0o600 or expected is not None and g.sha(raw)!=expected:raise IdleHeld("private receipt pin/mode")
    value=json.loads(raw,object_pairs_hook=g.unique_pairs)
    if not isinstance(value,dict) or g.json_bytes(value)!=raw:raise IdleHeld("noncanonical receipt")
    return value,raw

def write_json(path,value):
    raw=g.json_bytes(value)
    if len(raw)>g.MAX_MANIFEST:raise IdleHeld("receipt bound")
    with g.directory(Path(path).parent) as fd:g.write_private_new(fd,Path(path).name,raw)
    return g.sha(raw)

def load_config(path,pin):
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode) or any(x in sys.modules for x in ("site","sitecustomize","usercustomize")):raise IdleHeld("no-site startup required")
    if not isinstance(pin,str) or not g.DIGEST.fullmatch(pin):raise IdleHeld("config pin")
    path=Path(path);c,_=private_json(path,pin)
    if set(c)!=FIELDS or c["schema"]!=2 or c["uid"]!=os.getuid() or c["package"]!=PACKAGE or type(c["idle_timeout"]) is not int or not 1<=c["idle_timeout"]<=120:
        raise IdleHeld("configuration schema")
    for n in ("launcher_sha","plan_sha","receipt_sha","policy_pin"):
        if not isinstance(c[n],str) or not g.DIGEST.fullmatch(c[n]):raise IdleHeld("digest")
    for n in ("root","home","prefix","service","python","python_real","runsv","launcher"):
        if not isinstance(c[n],str) or not SAFE_ABS.fullmatch(c[n]) or any(x in (".","..") for x in c[n].split("/")[1:]):
            raise IdleHeld("unsafe path")
    for n in ("root","home","prefix","service"):
        with g.directory(Path(c[n])):pass
    if Path(c["root"]).parent!=Path(c["home"]) or Path(c["service"]).name!=NAME:
        raise IdleHeld("root/service identity")
    if Path(c["python"]).parent!=Path(c["prefix"])/"bin" or Path(c["python"]).resolve(strict=True)!=Path(c["python_real"]):
        raise IdleHeld("python identity")
    # New versioned contract; no blanket path widening or legacy fallback.
    # Trusted signed-runtime provenance is external; exact identities are
    # bound by authenticated config and rechecked with every load.
    prefix=Path(c["prefix"]);lib=prefix/"lib";v=sys.version_info
    if not Path("/system/bin/getprop").is_file() or os.getuid()<10000 or tuple(v[:3])!=(3,14,11) or Path(c["python_real"]).parent.parent!=prefix:
        raise IdleHeld("native runtime prefix")
    std=lib/f"python{v.major}.{v.minor}";dyn=std/"lib-dynload";zipfile=lib/f"python{v.major}{v.minor}.zip"
    if os.path.lexists(zipfile):raise IdleHeld("unapproved runtime zip")
    def runtime_identity(p):
        if p.resolve(strict=True)!=p:raise IdleHeld("runtime alias")
        st=p.stat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=c["uid"] or st.st_mode&0o022 or Path(c["root"]) in p.parents or p in Path(c["root"]).parents:
            raise IdleHeld("runtime metadata")
        return {"path":str(p),"dev":st.st_dev,"ino":st.st_ino,"uid":st.st_uid,"mode":stat.S_IMODE(st.st_mode)}
    if c["stdlib"]!=[runtime_identity(std),runtime_identity(dyn)] or c["runtime_lib"]!=runtime_identity(lib):
        raise IdleHeld("runtime identity pin")
    if Path(c["runsv"]).parent!=Path(c["prefix"])/"bin" or Path(c["runsv"]).resolve(strict=True)!=Path(c["runsv"]):
        raise IdleHeld("runsv identity")
    if Path(c["launcher"]).parent!=path.parent or path.name!="config.json" or Path(c["root"]) in path.parents or path.parent==Path(c["root"]):
        raise IdleHeld("launcher location")
    with g.directory(path.parent) as fd:
        raw,mode,_=g.read_at(fd,Path(c["launcher"]).name,g.MAX_FILE)
        if g.sha(raw)!=c["launcher_sha"] or mode!=0o600:raise IdleHeld("launcher pin")
    for folder in ("ready","actions"):
        with g.directory(path.parent/folder):pass
    return c

def expected_argv(c,path,pin):
    return [c["python"],"-I","-S","-B",c["launcher"],str(path),pin]

def expected_run(c,path,pin):
    # All words validated safe ASCII absolute and no whitespace; no shell
    # expansion or optional commands. Existing nonadaptive grammar untouched.
    return ("#!"+c["prefix"]+"/bin/sh\ncd "+c["root"]+" || exit 1\nexport LD_LIBRARY_PATH="+c["runtime_lib"]["path"]+"\nexec "+" ".join(expected_argv(c,path,pin))+"\n").encode("ascii")

def run_hash(c,path,pin):
    service=Path(c["service"])
    if any(os.path.lexists(service/n) for n in ("finish","check")):raise IdleHeld("foreign service hooks")
    with g.directory(service) as fd:
        b,mode,_=g.read_at(fd,"run",65536)
    if b!=expected_run(c,path,pin) or mode!=0o700:raise IdleHeld("trusted run argv differs")
    return g.sha(b)

def proc_argv(proc):
    with (proc/"cmdline").open("rb") as f:raw=f.read(16385)
    if not raw or len(raw)>16384 or not raw.endswith(b"\0"):raise IdleHeld("argv bounds")
    return [os.fsdecode(x) for x in raw[:-1].split(b"\0")]

def identity(c,path,pin,pid,*,environment=True):
    """Actual current process and exact supervisor parent, not just status."""
    if type(pid) is not int or pid<1:raise IdleHeld("PID")
    boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    if not re.fullmatch(r"[a-f0-9-]{36}",boot):raise IdleHeld("boot")
    proc=Path("/proc")/str(pid)
    child=strict.process_identity(pid,boot)
    if proc.stat().st_uid!=c["uid"] or (proc/"exe").resolve(strict=True)!=Path(c["python_real"]) or (proc/"cwd").resolve(strict=True)!=Path(c["root"]) or proc_argv(proc)!=expected_argv(c,path,pin):
        raise IdleHeld("child identity")
    pp=re.findall(r"(?m)^PPid:\s+([1-9][0-9]*)$",(proc/"status").read_text())
    if len(pp)!=1:raise IdleHeld("parent PID")
    parent=Path("/proc")/pp[0];ppid=int(pp[0]);parent_token=strict.process_identity(ppid,boot)
    if parent.stat().st_uid!=c["uid"] or (parent/"exe").resolve(strict=True)!=Path(c["runsv"]) or (parent/"cwd").resolve(strict=True)!=Path(c["service"]):
        raise IdleHeld("parent identity")
    # The previously frozen exact fork-window guard verifies only HOME/PREFIX
    # from the matching supervisor, avoiding arbitrary /proc env reads.
    if environment and envgate.verify_runsv_environment(Path(c["service"]),Path(c["runsv"]),Path(c["home"]),Path(c["prefix"])) is not True:
        raise IdleHeld("supervisor environment")
    if strict.process_identity(pid,boot)!=child or strict.process_identity(ppid,boot)!=parent_token:
        raise IdleHeld("PID changed")
    return {"pid":pid,"start_id":child,"parent_pid":ppid,"parent_start_id":parent_token}

def journal_receipt(c):
    root=Path(c["root"]);j,_=private_json(root/g.JOURNAL)
    if set(j)!={"receipt","sha256"} or j["sha256"]!=c["receipt_sha"] or g.sha(g.json_bytes(j["receipt"]))!=c["receipt_sha"]:
        raise IdleHeld("transition receipt mismatched")
    r=j["receipt"]
    if r.get("schema")!=1 or r.get("package")!=c["package"]:
        raise IdleHeld("transition package")
    return r

def reject_package_shadows(root):
    # Metadata only: direct identifier directories and exact importable
    # package init names, no content reads or recursive private inventory.
    # Namespace directories without init remain outside the verified finder's
    # sys.path; they are not promoted to known managed modules.
    import importlib.machinery
    initials={"__init__.py","__init__.pyc","__init__.pyo"}|{"__init__"+x for x in importlib.machinery.EXTENSION_SUFFIXES}
    with g.directory(Path(root)) as fd:
        names=os.listdir(fd)
        if len(names)>2048:raise IdleHeld("root metadata bound")
        for n in names:
            if not n.isidentifier() or len(n)>128:continue
            st=os.stat(n,dir_fd=fd,follow_symlinks=False)
            if stat.S_ISLNK(st.st_mode):raise IdleHeld("unapproved package alias")
            if not stat.S_ISDIR(st.st_mode):continue
            child=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            try:
                now=os.fstat(child)
                if (now.st_dev,now.st_ino)!=(st.st_dev,st.st_ino):raise IdleHeld("package directory replaced")
                for name in initials:
                    try:os.stat(name,dir_fd=child,follow_symlinks=False)
                    except FileNotFoundError:continue
                    raise IdleHeld("unapproved importable package")
                again=os.stat(n,dir_fd=fd,follow_symlinks=False)
                if (again.st_dev,again.st_ino)!=(now.st_dev,now.st_ino):raise IdleHeld("package directory replaced")
            finally:os.close(child)

def plan_policy(c):
    root=Path(c["root"]);tx=root/TXN
    plan,_=private_json(tx/PLAN,c["plan_sha"])
    if set(plan)!={"schema","package","receipt_sha256","new_seals","policy_pin"} or plan["schema"]!=2 or plan["package"]!=c["package"] or plan["receipt_sha256"]!=c["receipt_sha"] or plan["policy_pin"]!=c["policy_pin"]:
        raise IdleHeld("transition plan identity")
    policy=m.ManagedPolicy.load(root,tx/POLICY,c["policy_pin"],c["package"])
    policy.shadow_guard()
    reject_package_shadows(root)
    actual=g.top_snapshot(root)
    if {n:x["sha256"] for n,x in actual.items()}!={**policy.managed,**policy.preserved} or {n:x["mode"] for n,x in actual.items()}!=policy.modes:
        raise IdleHeld("mixed managed/live map")
    ns=plan["new_seals"]
    if set(ns)!=set(g.SEALS) or policy.previous!=ns[g.SEALS[1]] or policy.seal()!=ns[g.SEALS[0]]:
        raise IdleHeld("managed seal mismatch")
    return plan,policy

def ready_name(identity_record):
    token=identity_record["start_id"]
    if not TOKEN.fullmatch(token):raise IdleHeld("start token")
    return f"ready-{identity_record['pid']}-{token.rsplit(':',1)[1]}.json"

def ready_value(c,pin,who):
    return {"schema":1,"state":"IDLE","config_pin":pin,"package":c["package"],"plan_sha":c["plan_sha"],"receipt_sha":c["receipt_sha"],"policy_pin":c["policy_pin"],"identity":who}

def validate_ready_value(c,pin,value):
    who=value.get("identity")
    if not isinstance(who,dict) or set(who)!={"pid","start_id","parent_pid","parent_start_id"} or type(who["pid"]) is not int or type(who["parent_pid"]) is not int or who["pid"]<1 or who["parent_pid"]<1 or not TOKEN.fullmatch(who["start_id"]) or not TOKEN.fullmatch(who["parent_start_id"]) or value!=ready_value(c,pin,who):
        raise IdleHeld("idle record schema")
    return who

def intent_value(c,pin,ready,ready_sha):
    who=validate_ready_value(c,pin,ready)
    return {"schema":1,"kind":"release-ready","config_pin":pin,"package":c["package"],"plan_sha":c["plan_sha"],"receipt_sha":c["receipt_sha"],"policy_pin":c["policy_pin"],"idle_name":ready_name(who),"idle_sha":ready_sha}

def validate_intent(c,path,pin):
    path=Path(path);intent,_=private_json(path.parent/"release-ready.json")
    if set(intent)!={"schema","kind","config_pin","package","plan_sha","receipt_sha","policy_pin","idle_name","idle_sha"} or not isinstance(intent["idle_name"],str) or not re.fullmatch(r"ready-[1-9][0-9]*-[0-9]+\.json",intent["idle_name"]) or not isinstance(intent["idle_sha"],str) or not g.DIGEST.fullmatch(intent["idle_sha"]):
        raise IdleHeld("release intent schema")
    ready,raw=private_json(path.parent/"ready"/intent["idle_name"],intent["idle_sha"])
    if intent!=intent_value(c,pin,ready,g.sha(raw)):raise IdleHeld("release intent identity")
    return intent

def state(c,path,pin):
    # Structural-only transition verification: no import, no policy.ready()
    # waiver. Both old production journals and any preexisting down/hold are
    # independent blockers. Adaptive journal is the one transaction hold.
    if load_config(path,pin)!=c:raise IdleHeld("configuration changed")
    run_hash(c,path,pin)
    plan,policy=plan_policy(c)
    root=Path(c["root"])
    if any(os.path.lexists(root/n) for n in OTHER_JOURNALS) or os.path.lexists(Path(c["service"])/"down"):
        raise IdleHeld("other hold or journal")
    if os.path.lexists(root/g.JOURNAL):
        r=journal_receipt(c)
        if r.get("managed_new")!=policy.managed or r.get("preserved_top")!=policy.preserved:
            raise IdleHeld("receipt map differs")
        g.validate_new_seals(r,plan["new_seals"])
        # Pending policy must be structurally valid but not steady-ready.
        try:policy.ready()
        except m.PolicyHeld:pass
        else:raise IdleHeld("pending policy mistakenly ready")
        return "IDLE",policy
    # Journal absence alone is never execution authority.
    validate_intent(c,path,pin)
    if policy.ready() is not True:raise IdleHeld("steady policy not ready")
    return "RELEASED",policy

def record_idle(c,path,pin,who):
    if state(c,path,pin)[0]!="IDLE":raise IdleHeld("not pending idle")
    if identity(c,path,pin,who["pid"])!=who:raise IdleHeld("idle identity changed")
    directory=Path(path).parent/"ready"
    if len(os.listdir(directory))>=64:raise IdleHeld("ready record bound")
    target=directory/ready_name(who);value=ready_value(c,pin,who)
    if os.path.lexists(target):
        prior,_=private_json(target)
        if prior!=value:raise IdleHeld("idle record changed")
    else:write_json(target,value)

def verified_idle(c,path,pin,pid):
    if state(c,path,pin)[0]!="IDLE":raise IdleHeld("not idle")
    who=identity(c,path,pin,pid)
    value,raw=private_json(Path(path).parent/"ready"/ready_name(who))
    if value!=ready_value(c,pin,who):raise IdleHeld("stale idle proof")
    if identity(c,path,pin,pid)!=who:raise IdleHeld("idle PID changed")
    return value,g.sha(raw)

class IdleRunitAdapter(strict.RunitAdapter):
    """Automejora-only exact launcher; other legacy script grammar untouched."""
    def __init__(self,path,pin):
        self.config_path=Path(path);self.config_pin=pin;self.config=load_config(path,pin)
        c=self.config
        services=Path(c["service"]).parent
        super().__init__(c["root"],services,services.parent,Path(c["prefix"])/"bin/sv",c["runsv"],c["python_real"],
                         Path(c["root"])/"qa_unused_state.json",
                         run_validator=lambda service,n:envgate.validate_dir(service,n,c["root"],c["prefix"],c["python_real"],runsv=c["runsv"]))
    def _run_hash(self,path,name):
        if name!=NAME:return super()._run_hash(path,name)
        if Path(path)!=Path(self.config["service"]) or load_config(self.config_path,self.config_pin)!=self.config:
            raise IdleHeld("service/config changed")
        return run_hash(self.config,self.config_path,self.config_pin)
    def _identity(self,name,pid):
        if name!=NAME:return super()._identity(name,pid)
        return identity(self.config,self.config_path,self.config_pin,pid)["start_id"]
    def _active_invocations(self,n):
        found=super()._active_invocations(n)
        if n!=NAME:return found
        expected=Path(self.config["launcher"])
        for proc in Path("/proc").iterdir():
            if not proc.name.isdecimal():continue
            try:
                if proc.stat().st_uid!=os.getuid():continue
                try:argv=proc_argv(proc)
                except IdleHeld:continue
                # Direct launcher token, including wrong flags or arguments.
                for word in argv[1:]:
                    if Path(word).name!=expected.name:continue
                    p=Path(word)
                    if not p.is_absolute():p=(proc/"cwd").resolve(strict=True)/p
                    if p.resolve(strict=True)==expected:found.add(int(proc.name));break
            except (FileNotFoundError,ProcessLookupError):continue
            except PermissionError as exc:raise IdleHeld("own process unreadable") from exc
        return found
    def ready(self,n,old_pid,phase):
        if n!=NAME:return super().ready(n,old_pid,phase)
        if phase!="new":return False # no old-phase adaptive launcher trust
        try:
            now=self.observe(n)
            if now["state"]!="running" or now["pid"]==old_pid:return False
            verified_idle(self.config,self.config_path,self.config_pin,now["pid"])
            return True
        except (g.Held,strict.Transient,OSError,ValueError,TypeError,RuntimeError):return False
    def authorize_intent(self,token):
        c=self.config;root=Path(c["root"]);g.require_locks(root,token)
        now=self.observe(NAME)
        if now["state"]!="running":raise IdleHeld("not running")
        ready,ready_sha=verified_idle(c,self.config_path,self.config_pin,now["pid"])
        r=g.journal_read(root,c["receipt_sha"],c["package"],token)
        plan,_=plan_policy(c)
        g.verify_phase(root,r,plan["new_seals"],"new",token)
        intent=intent_value(c,self.config_pin,ready,ready_sha)
        dest=self.config_path.parent/"release-ready.json"
        if os.path.lexists(dest):
            existing=validate_intent(c,self.config_path,self.config_pin)
            if existing==intent:return intent
            # A prior valid intent is stale after supervised restart. Preserve
            # it under exact scoped name; invalid receipts never overwritten.
            old=existing["idle_sha"]
            with g.directory(dest.parent) as fd:
                g.move_noreplace(fd,dest.name,fd,"release-stale-"+old+".json")
        write_json(dest,intent)
        if verified_idle(c,self.config_path,self.config_pin,now["pid"])[0]!=ready:
            raise IdleHeld("idle changed before release intent")
        g.verify_phase(root,r,plan["new_seals"],"new",token)
        return intent
