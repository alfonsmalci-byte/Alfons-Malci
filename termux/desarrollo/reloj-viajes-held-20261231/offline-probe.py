import os,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(root))
def deny(event,args):
    if event.startswith("socket.") or event in {"subprocess.Popen","os.system","os.exec","os.spawn","os.posix_spawn"}:
        raise AssertionError("OFFLINE_PROBE_NETWORK_OR_PROCESS_DENIED")
sys.addaudithook(deny)
suite=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:])
r=unittest.TextTestRunner(verbosity=2).run(suite)
print("CALENDAR_GATE",len(r.failures),len(r.errors),r.testsRun,flush=True)
raise SystemExit(0 if r.wasSuccessful() else 1)
