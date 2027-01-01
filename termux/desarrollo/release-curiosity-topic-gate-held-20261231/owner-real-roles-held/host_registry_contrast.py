"""Fresh host processes, exact registry before imports vs unsafe preload."""
import subprocess,sys
from pathlib import Path
h=Path(__file__).parent.resolve().parent/'p1-date-rollover-held/final-output'
base='import sys,pathlib,types,hashlib\nh=pathlib.Path(sys.argv[1]);sys.path.insert(0,str(h));\n'
old=base+"import adaptive_managed_maintenance_qa as mp, adaptive_managed_workers_qa as wk\ntry:wk.load_helpers(h)\nexcept wk.Held as e:assert str(e)=='unowned helper preload';print('HOST_UNOWNED_BASELINE_HELD')\nelse:raise AssertionError()"
new=base+"p=h/'normal_helper_registry_qa.py';raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='cc4dd2edddb536d1102fbe6e6abe9de29f0c4bd669e23398c1159592028cd12a'\nreg=types.ModuleType('owner_reviewed_helper_registry');reg.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),reg.__dict__);mods=reg.bind_launchers(h)\nimport adaptive_lifecycle_seal_qa as g,adaptive_managed_maintenance_qa as mp,adaptive_managed_workers_qa as wk,managed_audit_launch_qa as au\nassert wk.load_helpers(h)==au.load_helpers(h)==(g,mp)==tuple(mods[:2]);print('HOST_AUTHENTICATED_REGISTRY_FIRST_SHARED_IDENTITY_PASS')"
for cmd in (old,new):
 r=subprocess.run([sys.executable,'-I','-S','-B','-c',cmd,str(h)],capture_output=True,timeout=10);assert r.returncode==0,(r.stdout,r.stderr);print(r.stdout.decode().strip())
