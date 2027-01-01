"""Host contrast uses actual shell filesystem effects only, no user/service/network."""
from pathlib import Path
import os,sys,stat,tempfile,subprocess,hashlib
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from owner_boot_guard import *
here=Path(__file__).parent.resolve();raw=(here/'boot-original.sh').read_bytes()
old,prior,new=variants(raw)
assert plan(raw,old)==('legacy',new)
assert plan(raw,prior,True)==('guarded-v1',new) and plan(raw,new,True)==('guarded-v2',new)
for bad,consent in ((prior,False),(new,False),(old+b'# unknown\n',True)):
 try:plan(raw,bad,consent)
 except ValueError:pass
 else:raise AssertionError('unrecognized guard accepted')
with tempfile.TemporaryDirectory(prefix='luna-boot-guard-qa.') as t:
 base=Path(t);home=base/'home';prefix=base/'usr';svdir=prefix/'var/service/luna-telegram'
 svdir.mkdir(parents=True,mode=0o700);(prefix/'var/run').mkdir(parents=True);root=home/'luna';root.mkdir(parents=True,mode=0o700)
 bin=base/'bin';bin.mkdir(mode=0o700);log=base/'calls'
 # Do not fake rm: actual shell removes the real sentinel in baseline.
 # Never start a real extra service. Fake only the sv/daemon notifications.
 for name in ('sv','service-daemon','termux-wake-lock'):
  q=bin/name;q.write_text('#!/bin/sh\nprintf "%s\\n" "'+name+'" >> "$QA_LOG"\n');q.chmod(0o700)
 # Actual existing process identity used by legacy kill -0, no signal sent.
 (prefix/'var/run/service-daemon.pid').write_text(str(os.getpid())+'\n')
 gate=root/'admission';gate.write_text('CLOSED\n')
 down=svdir/'down';log.write_text('')
 env={'HOME':str(home),'PREFIX':str(prefix),'PATH':str(bin)+':/usr/bin:/bin','QA_LOG':str(log),'LANG':'C.UTF-8'}
 def run(body):
  script=base/'script';script.write_bytes(body)
  q=subprocess.run(['/bin/sh','-n',str(script)],env=env,capture_output=True,timeout=5);assert q.returncode==0
  log.write_text('');q=subprocess.run(['/bin/sh',str(script)],env=env,capture_output=True,timeout=5)
  assert q.returncode==0,(q.stdout,q.stderr);return log.read_text().splitlines()
 # Actual old and previous guard fail with new adaptive journal/closed gate.
 for label,body in [('legacy',old),('guarded-v1',prior)]:
  down.write_bytes(b'');(root/'.luna_adaptive_lifecycle_HELD_QA.json').write_text('{}')
  calls=run(body);assert not down.exists() and 'sv' in calls
  print('BOOT_BASELINE_ACTUAL_DOWN_REMOVED',label,flush=True)
 # Revised hook respects both installer hold and deliberate owner disabled state.
 for state,journal in [('CLOSED\n',True),('OPEN\n',False),('',False)]:
  gate.write_text(state)
  jp=root/'.luna_adaptive_lifecycle_HELD_QA.json'
  if journal:jp.write_text('{}')
  else:jp.unlink(missing_ok=True)
  down.write_bytes(b'');before=down.stat()
  calls=run(new);after=down.stat()
  assert (before.st_dev,before.st_ino,before.st_size)==(after.st_dev,after.st_ino,after.st_size) and 'sv' not in calls
 # When owner has enabled service persistently, leave it enabled; don't
 # create a down sentinel or request a duplicate explicit start.
 down.unlink();calls=run(new);assert not down.exists() and 'sv' not in calls
 print('BOOT_REVISED_REAL_FILESYSTEM_PRESERVES_DOWN_ALL_STATES',flush=True)
print('BOOT_REVISED_SHA',hashlib.sha256(new).hexdigest(),flush=True)
