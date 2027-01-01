"""Actual signed runsvdir/runsv in disposable Termux, no Luna consumer or network."""
import os,sys,stat,subprocess,time,tempfile,signal,shlex,hashlib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert hasattr(sys,'getandroidapilevel') and os.getuid()>=10000
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from owner_boot_guard import *
runtime=here.parent/'runtime';app=Path('/data/data/com.termux/files/usr')
assert Path(sys.executable).resolve().parent==runtime/'bin'
assert Path.home()==app.parent/'home'
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
original=(here/'boot-original.sh').read_bytes();old,prior,new=variants(original)
assert hashlib.sha256(new).hexdigest()=='c137477b88b640a61185882ff11e4a8829ab485364c3a8f387bdcd0f7b7c3df7'
with tempfile.TemporaryDirectory(prefix='luna-boot-native-held.',dir=here.parent) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';service=prefix/'var/service/luna-telegram';mark=base/'run-count'
 for p in (root,service,prefix/'var/run',base/'fake-bin'):p.mkdir(parents=True,mode=0o700)
 gate=root/'admission';gate.write_text('CLOSED\n')
 (root/'.luna_adaptive_lifecycle_HELD_QA.json').write_text('{}')
 down=service/'down';down.write_bytes(b'');down.chmod(0o600)
 mark.write_bytes(b'')
 shell=app/'bin/sh'
 run=service/'run';run.write_text('#!'+str(shell)+'\nprintf "%s\\n" RUN >> '+shlex.quote(str(mark))+'\nexec /system/bin/sleep 90\n');run.chmod(0o700)
 # Preserve original boot behavior; only wake-lock is disabled in this
 # disposable lab, with real rm, sv, runsv and runsvdir.
 wake=base/'fake-bin/termux-wake-lock';wake.write_text('#!'+str(shell)+'\nexit 0\n');wake.chmod(0o700)
 env={'HOME':str(home),'PREFIX':str(prefix),'PATH':str(base/'fake-bin')+':'+str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','LANG':'C.UTF-8','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib')}
 bus=runtime/'bin/runsvdir';sv=runtime/'bin/sv';runsv=runtime/'bin/runsv'
 assert all(p.is_file() for p in (bus,sv,runsv))
 logfile=(base/'runsvdir.log').open('wb')
 sup=subprocess.Popen([str(bus),str(service.parent)],cwd=base,env=env,stdout=logfile,stderr=subprocess.STDOUT)
 (prefix/'var/run/service-daemon.pid').write_text(str(sup.pid)+'\n')
 def wait(test,timeout=25):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   assert sup.poll() is None,'runsvdir exited'
   v=test()
   if v:return v
   time.sleep(.05)
  raise AssertionError('supervisor condition timeout')
 def control(cmd,check=True):
  q=subprocess.run([str(sv),'-w','5',cmd,str(service)],env=env,capture_output=True,text=True,timeout=10)
  if check:assert q.returncode==0,(cmd,q.stdout,q.stderr)
  return q
 def child():
  p=Path('/proc')/str(sup.pid)/'task'/str(sup.pid)/'children'
  try:ids=p.read_text().split()
  except FileNotFoundError:
   ids=[]
   for q in Path('/proc').iterdir():
    if not q.name.isdecimal():continue
    try:
     if q.stat().st_uid!=os.getuid() or not os.path.samefile(q/'exe',runsv):continue
     fields=(q/'stat').read_text().rsplit(')',1)[1].split()
     if int(fields[1])==sup.pid:ids.append(q.name)
    except (OSError,ValueError,IndexError):continue
  if len(ids)!=1:return None
  pid=int(ids[0]);link=Path('/proc')/str(pid)/'exe'
  try:
   if not os.path.samefile(link,runsv):return None
   return pid
  except FileNotFoundError:return None
 def boot(raw):
  src=base/'boot.sh';src.write_bytes(raw)
  z=subprocess.run([str(shell),str(src)],env=env,capture_output=True,text=True,timeout=12);assert z.returncode==0,(z.stdout,z.stderr)
 try:
  first=wait(child);wait(lambda:'down:' in control('status',False).stdout)
  assert mark.read_bytes()==b'' and down.exists()
  # Real old guard only checks two old journal names; the new adaptive
  # journal and CLOSED gate do not prevent actual old boot removing down.
  boot(prior)
  wait(lambda:mark.read_bytes()==b'RUN\n')
  assert not down.exists() and 'run:' in control('status').stdout and gate.read_text()=='CLOSED\n'
  print('BOOT_NATIVE_V1_ACTUAL_RUNSV_CONSUMER_BYPASS_REPRODUCED',flush=True)
  down.write_bytes(b'');down.chmod(0o600);control('down')
  wait(lambda:'down:' in control('status',False).stdout)
  # runsvdir actually respawns runsv after sv exit.
  control('exit',False)
  second=wait(lambda:(x:=child()) and x!=first and x)
  wait(lambda:'down:' in control('status',False).stdout)
  assert second!=first and down.exists() and mark.read_bytes()==b'RUN\n'
  boot(new);time.sleep(2)
  assert down.exists() and 'down:' in control('status').stdout and mark.read_bytes()==b'RUN\n'
  print('BOOT_NATIVE_NEW_GUARD_PERSISTENT_DOWN_AFTER_REAL_RUNSVDIR_RESPAWN_PASS',flush=True)
  # Owner disabled while gate open: boot does not silently re-enable.
  gate.write_text('OPEN\n');(root/'.luna_adaptive_lifecycle_HELD_QA.json').unlink()
  boot(new);time.sleep(1)
  assert down.exists() and mark.read_bytes()==b'RUN\n'
  # Synthetic authorized explicit enable: exactly one new child.
  down.unlink();control('up');wait(lambda:mark.read_bytes()==b'RUN\nRUN\n')
  assert 'run:' in control('status').stdout
  down.write_bytes(b'');down.chmod(0o600);control('down')
  wait(lambda:'down:' in control('status',False).stdout)
  print('BOOT_NATIVE_OWNER_ENABLE_EXACT_ONE_NEW_CHILD_PASS',flush=True)
 finally:
  if sup.poll() is None:
   try:control('down',False)
   except BaseException:pass
   sup.send_signal(signal.SIGHUP)
   try:sup.wait(timeout=12)
   except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
  logfile.close()
  if 'second' in locals():
   deadline=time.monotonic()+10
   while time.monotonic()<deadline:
    try:same=os.path.samefile(Path('/proc')/str(second)/'exe',runsv)
    except OSError:same=False
    if not same:break
    time.sleep(.05)
   else:raise AssertionError('owned runsv remained after runsvdir exit')
  # Only test-owned process marked by actual Popen. No user service/PID touched.
 print('BOOT_NATIVE_LAB_RUNSVDIR_ENDED',sup.returncode,flush=True)
