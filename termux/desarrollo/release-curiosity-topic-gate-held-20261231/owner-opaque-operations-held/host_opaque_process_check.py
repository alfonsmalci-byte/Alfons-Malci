"""Real host process negatives; never open the synthetic opaque canary."""
import os,sys,subprocess,tempfile,time
from pathlib import Path
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
import owner_opaque_process_scope_held as p
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=here) as t:
 base=Path(t);root=base/'home/luna';root.mkdir(parents=True);opaque={'opaque_extra_0.py'}
 assert p.quiet(root,opaque)
 for cwd,args in ((root,[]),(base,[str(root/'opaque_extra_0.py')])):
  c=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(30)',*args],cwd=cwd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   time.sleep(.15)
   try:p.quiet(root,opaque)
   except p.Held as e:assert str(e)=='unadmitted process references Luna root or opaque source'
   else:raise AssertionError('unadmitted process accepted')
  finally:c.terminate();c.wait(timeout=5)
  assert p.quiet(root,opaque)
 print('HOST_ACTUAL_OPAQUE_REFERENCE_AND_ROOT_CWD_TWO_PROCESSES_HELD_REAP_PASS')
