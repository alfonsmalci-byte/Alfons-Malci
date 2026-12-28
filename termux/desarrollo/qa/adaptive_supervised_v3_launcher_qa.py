#!/usr/bin/env python3
"""Actual synthetic managed automejora runsv launcher, SDK35 x86_64 QA only.
No fixture managed_action module, no production or actual owner service.
"""
import hashlib,os,stat,sys,time,types
from pathlib import Path
PINS={
 "adaptive_lifecycle_seal_qa":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
 "adaptive_managed_maintenance_qa":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
 "runit_identity_qa":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
 "runit_identity_strict_qa":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
 "run_script_env_gate_qa":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
 "adaptive_idle_boundary_qa":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
 "adaptive_code_transaction_qa":"b6e5d13cdf5be221693e9659dcbd7a94e4d0fd51a1dffb71b7ed013f7ff2e3a3",
 "adaptive_direct_routes_qa":"a0e2a720c2c946bafe0ec0c8c68cd6153a4b49f6caa31e6ee0d55d518599e037",
 "adaptive_audit_reporting_hold_qa":"7a441c950337244c5369f7294ea17ed38506e7ccb8d2f3574099aeb8e539faec",
 "adaptive_managed_worker_qa":"9894a1b012c6a74b78e366417720735923e497c1b72a7e62373e45918d119075",
 "adaptive_managed_workers_qa":"c4907d9117e0f4864ffa31d816adbbcbde8415964c38a4473fec817dc41fe3cc",
 "adaptive_cycle_handoff_qa":"32b8cc40e30fb95bffcac83fa7e74dd14a6cb2ed9238b05127edae6464911d9f",
 "adaptive_supervised_v3_native_qa":"e3fa7e4d8c551c60a17c9ae99f0ddff2b2dd58a013f3162b6359235cdd62b1c2",
 "adaptive_worker_socket_filter_qa":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c",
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
    if not sys.flags.isolated or not sys.dont_write_bytecode or len(sys.argv)!=3 or os.getuid()<10000 or os.uname().machine!="x86_64":return 75
    base=Path(__file__).resolve().parent
    try:
        for name,pin in PINS.items():load_trusted(name,pin,base)
        g=sys.modules["adaptive_lifecycle_seal_qa"];q=sys.modules["adaptive_idle_boundary_qa"]
        w=sys.modules["adaptive_managed_worker_qa"];n=sys.modules["adaptive_supervised_v3_native_qa"]
        sf=sys.modules["adaptive_worker_socket_filter_qa"]
        if sf.install() is not True:raise RuntimeError("socket filter")
        path=Path(sys.argv[1]);pin=sys.argv[2];c=q.load_config(path,pin)
        who=q.identity(c,path,pin,os.getpid())
    except (OSError,ValueError,TypeError,RuntimeError,ImportError):
        print("HELD_NATIVE_WORKER_IDENTITY_OR_FILTER",flush=True);return 75
    end=time.monotonic()+c["idle_timeout"]
    worker_started=False
    while time.monotonic()<end:
        try:
            if q.identity(c,path,pin,os.getpid())!=who:raise q.IdleHeld("identity changed")
            phase,_=q.state(c,path,pin)
            if phase=="IDLE":q.record_idle(c,path,pin,who)
            elif phase=="RELEASED":
                # Worker verifies actual release intent and obtains both free
                # installer flocks, releases them BEFORE its own ciclo lock.
                policy=w.verified_released_policy(path,pin)
                started=base/"actions"/"worker-started.json"
                if os.path.lexists(started):
                    print("HELD_SYNTHETIC_WORKER_ALREADY_ATTEMPTED",flush=True);return 75
                q.write_json(started,{"identity":who,"policy_pin":policy.pin,"fixture_only":True})
                worker_started=True
                result=n.run_native_automejora(policy,Path(c["prefix"]),base)
                if q.identity(c,path,pin,os.getpid())!=who or q.state(c,path,pin)[0]!="RELEASED":raise q.IdleHeld("post-worker identity")
                q.write_json(base/"actions"/f"worker-{os.getpid()}.json",
                    {"identity":who,"policy_pin":policy.pin,"actual_native_managed_automejora":result})
                print("NATIVE_RELEASED_ACTUAL_MANAGED_AUTOMEJORA_QA_PASS",flush=True)
                while True:time.sleep(.25)
            else:raise q.IdleHeld("unexpected phase")
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,ImportError,RuntimeError):
            # Once an actual synthetic worker attempted, never blindly
            # replay it on exception or supervised restart.
            if worker_started:
                print("HELD_NATIVE_WORKER_AFTER_ATTEMPT",flush=True);return 75
        time.sleep(.15)
    print("HELD_NATIVE_WORKER_TIMEOUT",flush=True);return 75
if __name__=="__main__":raise SystemExit(main())
