#!/usr/bin/env python3
"""HELD QA only: old degraded local-cycle startup; no old full autonomous cycle."""
import hashlib
import os
import stat
import sys
import time
import types
from pathlib import Path

PINS={
 "adaptive_lifecycle_seal_qa":"70c5ad9d14419017ecc1984ba0a396414ec070772565db26cf074dcd70b90eb2",
 "adaptive_managed_maintenance_qa":"d6709c49aff1420fb0b53ea5b9b5c0cef5f0a1e16634d2a83a47a7e43f95c129",
 "runit_identity_qa":"e84df5eca7c1331f5dd577f3a9f59ba966f73a4348cee8f017605fef56da570e",
 "runit_identity_strict_qa":"65e952606fe555630ad6e9d114c786d2f72ba7f891bf36de1cbd43246d1b807b",
 "run_script_env_gate_qa":"cc16c6422bdd769fa41852c7c2967aa1a569be03c8387855e1e544fbed755367",
 "adaptive_idle_boundary_qa":"9d9169bc02d2fc62db6e64f1cc249b1a237c7678f36a86157d49826f994e2486",
 "adaptive_old_localcycle_boundary_qa":"d669b0d52d552dc3c18e04b2d574aa132e1f5cc30173b773d8374d41bae95af5",
 "adaptive_old_localcycle_runtime_qa":"10605fc0ce3f72df2519f8e37c656393ba5333fffa2834bb53eb82edba93228e",
 "adaptive_worker_socket_filter_qa":"ae2e71f3a4d0080eb5272bac5cecbd1875502487ed1e117fb68d56d53628205c",
}

def trusted_module(name,pin,base):
    path=base/(name+".py")
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.getuid() or before.st_nlink!=1 or stat.S_IMODE(before.st_mode)!=0o600:
        raise RuntimeError("trusted helper metadata")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        seen=os.fstat(f.fileno());raw=f.read(512*1024+1)
        if (seen.st_dev,seen.st_ino)!=(before.st_dev,before.st_ino) or len(raw)>512*1024 or len(raw)!=seen.st_size:
            raise RuntimeError("trusted helper size")
    if hashlib.sha256(raw).hexdigest()!=pin:raise RuntimeError("trusted helper pin")
    mod=types.ModuleType(name);mod.__file__=str(path);sys.modules[name]=mod
    exec(compile(raw,str(path),"exec"),mod.__dict__)
    return mod

def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or len(sys.argv)!=3:return 75
    base=Path(__file__).resolve().parent
    try:
        for name,pin in PINS.items():trusted_module(name,pin,base)
        g=sys.modules["adaptive_lifecycle_seal_qa"]
        q=sys.modules["adaptive_idle_boundary_qa"]
        o=sys.modules["adaptive_old_localcycle_boundary_qa"]
        rt=sys.modules["adaptive_old_localcycle_runtime_qa"]
        if sys.modules["adaptive_worker_socket_filter_qa"].install() is not True:raise RuntimeError("no filter")
        print("OLD_LOCAL_ACTUAL_SOCKET_DENY_PASS",flush=True)
        path=Path(sys.argv[1]);pin=sys.argv[2];c=o.load_config(path,pin)
        who=q.identity(c,path,pin,os.getpid())
    except (OSError,ValueError,TypeError,RuntimeError,ImportError):
        print("OLD_LOCAL_IDENTITY_OR_FILTER_HELD",flush=True);return 75
    end=time.monotonic()+c["idle_timeout"]
    while time.monotonic()<end:
        try:
            if q.identity(c,path,pin,os.getpid())!=who:raise q.IdleHeld("old identity changed")
            phase=o.state(c,path,pin,who)
            if phase=="IDLE":o.record_idle(c,path,pin,who)
            elif phase in ("INITIAL","RESTORED"):
                with g.fixture_locks(Path(c["root"])):
                    if q.identity(c,path,pin,os.getpid())!=who or o.state(c,path,pin,who)!=phase:raise q.IdleHeld("old state changed")
                    proof=rt.start_verify(c,path,pin,who,phase)
                    q.write_json(base/"actions"/f"old-{phase}-{os.getpid()}.json",proof)
                print("OLD_LOCAL_ACTUAL_DEGRADED_LOCAL_CYCLE_STARTUP",phase,flush=True)
                # Explicit degraded local-cycle-only process; no full maintenance
                # cycle, repair, promotion, notification or periodic work.
                while True:time.sleep(.25)
            else:raise q.IdleHeld("old unexpected state")
        except (g.Held,q.strict.Transient,OSError,ValueError,TypeError,ImportError):pass
        time.sleep(.15)
    return 75

if __name__=="__main__":raise SystemExit(main())
