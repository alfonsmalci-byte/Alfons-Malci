#!/usr/bin/env python3
"""Actual supervised no-site bounded-worker launcher; disposable QA only."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode) or any(x in sys.modules for x in ("site","sitecustomize","usercustomize")):
    raise SystemExit(75)
# Early path shape before other stdlib imports. Actual directory identity and
# signed-prefix expectation rechecked by authenticated config; external
# verified invocation is the security boundary, not this internal check.
prefix=sys.prefix
if prefix!=sys.base_prefix or tuple(sys.version_info[:3])!=(3,14,11):raise SystemExit(75)
stdlib=prefix+"/lib/python3.14";dyn=stdlib+"/lib-dynload";zipfile=prefix+"/lib/python314.zip"
if list(sys.path)!=[zipfile,stdlib,dyn]:raise SystemExit(75)
import os
if os.path.lexists(zipfile):raise SystemExit(75)
sys.path[:]=[stdlib,dyn]
import hashlib,stat,time,types,importlib
from pathlib import Path
PINS={
 "adaptive_lifecycle_seal_qa":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
 "adaptive_managed_maintenance_qa":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
 "runit_identity_qa":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
 "runit_identity_strict_qa":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
 "run_script_env_gate_qa":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
 "adaptive_idle_boundary_no_site_qa":"9e892b7af835f709ea956b70da12b94324619944a916b2d2b9f1623d394fdeb2",
 "adaptive_worker_socket_filter_qa":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c",
 "adaptive_managed_workers_no_site_qa":"435c8a650072c93cec25ee21897ba31f92d452b735ec5e639f97d1b3261b34e7",
}
def load_trusted(name,pin,base):
    path=base/(name+".py");before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.getuid() or before.st_nlink!=1 or stat.S_IMODE(before.st_mode)!=0o600:raise RuntimeError("trusted helper metadata")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        seen=os.fstat(f.fileno());raw=f.read(512*1024+1)
        if (seen.st_dev,seen.st_ino)!=(before.st_dev,before.st_ino) or len(raw)>512*1024 or len(raw)!=seen.st_size:raise RuntimeError("trusted helper size")
    if hashlib.sha256(raw).hexdigest()!=pin:raise RuntimeError("trusted helper pin")
    mod=types.ModuleType(name);mod.__file__=str(path);sys.modules[name]=mod
    exec(compile(raw,str(path),"exec"),mod.__dict__)
    return mod
def main():
    if len(sys.argv)!=3 or os.getuid()<10000 or os.uname().machine!="x86_64":return 75
    base=Path(__file__).resolve().parent
    try:
        for name,pin in PINS.items():load_trusted(name,pin,base)
        g=sys.modules["adaptive_lifecycle_seal_qa"];q=sys.modules["adaptive_idle_boundary_no_site_qa"]
        w=sys.modules["adaptive_managed_workers_no_site_qa"];sf=sys.modules["adaptive_worker_socket_filter_qa"]
        if sf.install() is not True:raise RuntimeError("socket filter")
        path=Path(sys.argv[1]);pin=sys.argv[2];c=q.load_config(path,pin)
        who=q.identity(c,path,pin,os.getpid())
        if str(Path(prefix).resolve(strict=True))!=c["prefix"]:raise q.IdleHeld("initial runtime path")
    except (OSError,ValueError,TypeError,RuntimeError,ImportError):
        print("HELD_NO_SITE_SUPERVISOR_IDENTITY_OR_FILTER",flush=True);return 75
    root=Path(c["root"]);end=time.monotonic()+c["idle_timeout"];started=False
    while time.monotonic()<end:
        try:
            if q.identity(c,path,pin,os.getpid())!=who:raise q.IdleHeld("identity changed")
            phase,pol=q.state(c,path,pin)
            if phase=="IDLE":
                if any(n in sys.modules for n in pol.modules):raise q.IdleHeld("unexpected managed import before release")
                q.record_idle(c,path,pin,who)
            elif phase=="RELEASED":
                # Journal absence alone cannot release either installer flock.
                with g.fixture_locks(root):
                    if q.identity(c,path,pin,os.getpid())!=who:raise q.IdleHeld("released identity changed")
                    phase,pol=q.state(c,path,pin)
                    if phase!="RELEASED":raise q.IdleHeld("release not confirmed")
                if q.identity(c,path,pin,os.getpid())!=who:raise q.IdleHeld("released identity changed")
                phase,again=q.state(c,path,pin)
                if phase!="RELEASED" or again.pin!=pol.pin:raise q.IdleHeld("policy changed")
                if any(n in sys.modules for n in again.modules):raise q.IdleHeld("unexpected managed import before verified action")
                # Exact synthetic fixture only; no owner credentials or traffic.
                with g.directory(root) as fd:
                    env,mode,_=g.read_at(fd,".env",128)
                    marker,mm,_=g.read_at(fd,".luna_synthetic_fixture_ONLY",64)
                if env!=b"# synthetic fixture, no credentials\n" or mode!=0o600 or marker!=b"LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n" or mm!=0o600:raise q.IdleHeld("fixture only")
                cfg={"root":c["root"],"policy":str(root/q.TXN/q.POLICY),"pin":c["policy_pin"],"package":c["package"],"base":str(base),"helper":PINS["adaptive_managed_workers_no_site_qa"],"python":c["python_real"],"parent":os.getpid(),"uid":c["uid"],"stdlib":c["stdlib"],"runtime_lib":c["runtime_lib"]}
                worker=w.Worker(cfg)
                if worker.policy.pin!=again.pin:raise q.IdleHeld("worker pin")
                marker=base/"actions"/"worker-started.json"
                if os.path.lexists(marker):raise q.IdleHeld("already attempted")
                q.write_json(marker,{"identity":who,"config_pin":pin,"policy_pin":pol.pin,"fixture_only":True})
                started=True
                with worker.p.verified_imports(worker.policy) as finder:
                    worker.install()
                    web=importlib.import_module("luna_web_real")
                    result=web.lectura_acotada(["http://127.0.0.1/"],"QA")
                    if "Dirección privada" not in result["http://127.0.0.1/"]["error"]:raise q.IdleHeld("bounded worker not completed")
                    if any(n in worker.policy.preserved for n in finder.loaded):raise q.IdleHeld("preserved import")
                    count=len(finder.loaded)
                if q.identity(c,path,pin,os.getpid())!=who or q.state(c,path,pin)[0]!="RELEASED":raise q.IdleHeld("post-worker identity")
                if any(x in sys.modules for x in ("site","sitecustomize","usercustomize")) or sys.path!=[stdlib,dyn]:raise q.IdleHeld("startup path changed")
                q.write_json(base/"actions"/f"worker-{os.getpid()}.json",
                    {"identity":who,"config_pin":pin,"policy_pin":pol.pin,"fixture_only":True,"no_site":True,"managed_imports":count,"actual_bounded_worker":result})
                print("NATIVE_SUPERVISED_NO_SITE_BOUNDED_WORKER_PASS",flush=True)
                while True:time.sleep(.25)
            else:raise q.IdleHeld("phase")
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,ImportError,RuntimeError,KeyError):
            if started:
                print("HELD_NO_SITE_SUPERVISOR_AFTER_ATTEMPT",flush=True);return 75
        time.sleep(.15)
    print("HELD_NO_SITE_SUPERVISOR_TIMEOUT",flush=True);return 75
if __name__=="__main__":raise SystemExit(main())
