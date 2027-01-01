"""Actual four legacy runsv identities and drain on signed disposable Android.
No product daemon, external network, production action or private data.
"""
import fcntl,hashlib,os,signal,subprocess,sys,tempfile,time
from dataclasses import replace
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.platform=='android' and os.getuid()>=10000
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import *
from owner_wrapper_bank import ROLE
import owner_wrapper_exchange as wx
runtime=here.parent/'runtime';app=Path('/data/data/com.termux/files/usr')
assert Path(sys.executable).resolve().parent==runtime/'bin'
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
runsvdir=runtime/'bin/runsvdir';runsv=runtime/'bin/runsv';sv=runtime/'bin/sv';python=Path(sys.executable).resolve(strict=True)
old_env=dict(os.environ)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=here.parent) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';services=prefix/'var/service'
 for p in (home,root,prefix,prefix/'bin',services):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 (prefix/'bin/sh').symlink_to(app/'bin/sh');(prefix/'bin/python').symlink_to(python)
 release=home/'.luna-release';release.mkdir(mode=0o700)
 launch=release/'launcher.py';launch.write_bytes(b'raise SystemExit(73)\n');launch.chmod(0o600);pin=hashlib.sha256(launch.read_bytes()).hexdigest()
 gate=root/'admission';gate.write_bytes(b'CLOSED\n');gate.chmod(0o600)
 fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 raw={};originals={}
 for n,(script,args,_) in ROLE.items():
  p=root/script;p.write_text('import time\ntime.sleep(180)\n');p.chmod(0o600)
  s=services/n;s.mkdir(mode=0o700)
  raw[n]=('#!'+str(prefix/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/'+script+'"' + ''.join(' '+x for x in args)+' 2>&1\n').encode()
  (s/'run').write_bytes(raw[n]);(s/'run').chmod(0o700)
  originals[n]=(s/'run').lstat().st_ino
 # One originally disabled role must not acquire a child during observation.
 disabled='luna-keys';(services/disabled/'down').write_bytes(b'');(services/disabled/'down').chmod(0o600)
 env={'HOME':str(home),'PREFIX':str(prefix),'PATH':str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','LANG':'C.UTF-8','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib')}
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix)
 log=(base/'supervisor.log').open('wb');sup=subprocess.Popen([str(runsvdir),str(services)],cwd=base,env=env,stdout=log,stderr=subprocess.STDOUT)
 def wait(test,timeout=25):
  end=time.monotonic()+timeout;last=None
  while time.monotonic()<end:
   assert sup.poll() is None,'runsvdir disappeared'
   try:
    v=test()
    if v:return v
   except (OSError,Held,ValueError) as e:last=e
   time.sleep(.075)
  raise AssertionError('condition timeout: '+str(last))
 def call(op,n):
  r=subprocess.run([str(sv),'-w','7',op,str(services/n)],env=env,capture_output=True,timeout=12)
  assert r.returncode==0,(op,n,r.stdout,r.stderr)
 def refuse(fn,label):
  try:fn()
  except (Held,OSError,ValueError):print(label,flush=True)
  else:raise AssertionError(label+' accepted')
 def observe():return Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=fd)
 rogue=None;witness=None;others=[]
 try:
  witness=wait(observe);assert len(witness.bank)==4 and len(witness.children)==3
  assert [p.name for p in witness.proofs if p.disabled]==[disabled]
  assert all(p.child or p.disabled for p in witness.proofs)
  print('OWNER_RUNSV_NATIVE_FOUR_AUTHENTICATED_REAL_SUPERVISORS_THREE_CHILDREN_ONE_DISABLED_PASS',flush=True)
  wrong=replace(layout,home=base/'not-home');refuse(lambda:selected_environment(witness.supervisors['luna-telegram'],wrong),'OWNER_RUNSV_NATIVE_WRONG_EXPECTED_HOME_REFUSED')
  # Independent gate descriptor cannot exploit another holder's lock.
  rival=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:refuse(lambda:Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=rival),'OWNER_RUNSV_NATIVE_WRONG_GATE_FD_REFUSED')
  finally:os.close(rival)
  refuse(witness.check_drained,'OWNER_RUNSV_NATIVE_ACTIVE_DRAIN_REFUSED')
  rogue=subprocess.Popen([str(python),str(root/'telegram_luna.py')],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  wait(lambda:len(active_invocations(layout,python)['luna-telegram'])==2)
  refuse(witness.check_before,'OWNER_RUNSV_NATIVE_UNSUPERVISED_DUPLICATE_REFUSED')
  rogue.terminate();rogue.wait(timeout=10);rogue=None
  assert wait(witness.check_before)
  # Actual externally owned runit drain, restricted to these synthetic services.
  for n in ROLE:
   p=services/n/'down'
   if not p.exists():p.write_bytes(b'');p.chmod(0o600)
   call('down',n)
  assert wait(witness.check_drained)
  assert all(not alive(f) for f in witness.children.values())
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
  print('OWNER_RUNSV_NATIVE_ALL_FOUR_PERSISTENT_DOWN_ACTUAL_THREE_REAPS_PASS',flush=True)
  # Bind real reaps, bank, boot, source and launcher before changing anything.
  # The test authority is in-memory and synthetic; it is not a production signer.
  key=os.urandom(32);kp=hashlib.sha256(key).hexdigest()
  releasepin=hashlib.sha256(b'held-native-test-release').hexdigest()
  descriptorpin=hashlib.sha256(b'held-native-test-descriptor').hexdigest()
  original=(here/'boot-original.sh').read_bytes()
  boot=home/'.termux/boot';boot.mkdir(mode=0o700,parents=True);hook=boot/'00-luna-telegram';hook.write_bytes(original);hook.chmod(0o700)
  refuse(lambda:wx.prepare(witness,original,key,kp,releasepin,descriptorpin),'OWNER_WRAPPER_NATIVE_LEGACY_BOOT_REFUSED_BEFORE_PREPARE')
  assert not wx.tx_path(layout).exists()
  hook.unlink()
  receiptpin=wx.prepare(witness,original,key,kp,releasepin,descriptorpin);assert len(receiptpin)==64
  tx=wx.tx_path(layout);assert all((tx/'backup'/n).read_bytes()==raw[n] for n in ROLE)
  witness.__exit__();witness=None
  print('OWNER_WRAPPER_NATIVE_JOURNAL_AUTHENTICATED_ACTUAL_REAPS_ORIGINAL_BACKUPS_PASS',flush=True)
  def states():return wx.classify(layout,runsv,python,gate,fd,original,key,kp,releasepin,descriptorpin)[2]
  def fresh(mode):
   cmd=[str(python),'-I','-S','-B',str(here/'native_wrapper_exchange_child.py'),str(home),str(prefix),str(runsv),str(python),str(gate),str(fd),releasepin,descriptorpin]
   ee={**env,'LUNA_QA_WRAPPER_TARGET':mode}
   r=subprocess.run(cmd,input=key,env=ee,pass_fds=(fd,),capture_output=True,timeout=45)
   if mode=='crash-first':assert r.returncode==-signal.SIGKILL,(r.returncode,r.stdout,r.stderr)
   else:assert r.returncode==0 and ('NATIVE_WRAPPER_CHILD_TRANSITION_'+mode.upper()).encode() in r.stdout,(r.returncode,r.stdout,r.stderr)
   return r
  assert set(states().values())=={'old'}
  fresh('crash-first')
  actual=states();assert list(actual.values()).count('new')==1 and list(actual.values()).count('old')==3
  assert all(marker(layout,n) and status(layout,n)==0 for n in ROLE)
  print('OWNER_WRAPPER_NATIVE_ACTUAL_SIGKILL_ONE_EXCHANGE_MIXED_STATE_AUTHENTICATED_PASS',flush=True)
  # A new process can recover from authenticated durable journal, without
  # access to the old observation or its pidfds. Gate remains closed.
  fresh('old');assert set(states().values())=={'old'}
  assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').lstat().st_ino==originals[n] for n in ROLE)
  print('OWNER_WRAPPER_NATIVE_FRESH_PROCESS_ROLLBACK_SAME_OLD_INODES_PASS',flush=True)
  fresh('new');assert set(states().values())=={'new'}
  assert all((services/n/'run').read_bytes()==wx.render_run(layout,n,pin) and marker(layout,n) for n in ROLE)
  fresh('old');assert set(states().values())=={'old'}
  assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').lstat().st_ino==originals[n] for n in ROLE)
  assert all((tx/'backup'/n).read_bytes()==raw[n] for n in ROLE)
  print('OWNER_WRAPPER_NATIVE_FOUR_EXCHANGES_AND_FULL_ROLLBACK_PASS',flush=True)
  # Authenticated receipt cannot be used with an unrelated release pin or key.
  refuse(lambda:wx.classify(layout,runsv,python,gate,fd,original,b'X'*32,kp,releasepin,descriptorpin),'OWNER_WRAPPER_NATIVE_WRONG_KEY_REFUSED')
  refuse(lambda:wx.classify(layout,runsv,python,gate,fd,original,key,kp,'0'*64,descriptorpin),'OWNER_WRAPPER_NATIVE_WRONG_RELEASE_REFUSED')
  tag=tx/'journal.tag';t=tag.read_bytes();tag.write_bytes(bytes([t[0]^1])+t[1:]);refuse(states,'OWNER_WRAPPER_NATIVE_TAMPERED_HMAC_REFUSED');tag.write_bytes(t)
  assert set(states().values())=={'old'}
  p=services/disabled/'down';p.unlink();refuse(states,'OWNER_WRAPPER_NATIVE_MISSING_DOWN_REFUSED');p.write_bytes(b'');p.chmod(0o600)
  assert set(states().values())=={'old'}
  p=services/'luna-telegram'/'run';p.write_bytes(raw['luna-telegram']+b'# unverified\n');refuse(states,'OWNER_WRAPPER_NATIVE_UNKNOWN_RUN_REFUSED');p.write_bytes(raw['luna-telegram'])
  refuse(states,'OWNER_WRAPPER_NATIVE_RESTORED_BYTES_STALE_INODE_RECEIPT_REFUSED')
  assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').lstat().st_ino==originals[n] for n in ROLE)
  assert gate.read_bytes()==b'CLOSED\n' and launch.read_bytes()==b'raise SystemExit(73)\n'
  print('OWNER_WRAPPER_NATIVE_ORIGINALS_BACKUPS_AND_GATE_PRESERVED_PASS',flush=True)
 finally:
  if rogue is not None and rogue.poll() is None:rogue.terminate();rogue.wait(timeout=10)
  if witness is not None:witness.__exit__()
  if sup.poll() is None:
   for n in ROLE:
    p=services/n/'down'
    if not p.exists():p.write_bytes(b'');p.chmod(0o600)
    try:call('down',n)
    except BaseException:pass
   sup.send_signal(signal.SIGHUP)
   try:sup.wait(timeout=12)
   except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
  log.close();os.close(fd);os.environ.clear();os.environ.update(old_env)
 print('OWNER_RUNSV_NATIVE_DISPOSABLE_SUPERVISOR_ENDED',sup.returncode,flush=True)
