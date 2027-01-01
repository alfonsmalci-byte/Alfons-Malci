"""Actual signed Android boot hook exchange, old in-flight process and recovery."""
import fcntl,hashlib,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.platform=='android' and os.getuid()>=10000
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_boot_guard import variants
from boot_guard_exchange import protect,load,paths
from boot_activity import relevant,assert_quiet,Held
runtime=here.parent/'runtime';app=Path('/data/data/com.termux/files/usr');shell=app/'bin/sh';sv=runtime/'bin/sv';python=Path(sys.executable).resolve(strict=True)
assert python.parent==runtime/'bin'
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
original=(here/'boot-original.sh').read_bytes();old,prior,new=variants(original)
if len(sys.argv)>1:
 assert len(sys.argv)==7 and sys.argv[1]=='--protect-child'
 home,prefix,gate=map(Path,sys.argv[2:5]);fd=int(sys.argv[5]);rp=sys.argv[6]
 assert home.parent.name.startswith('luna-boot-exchange-qa.')
 key=sys.stdin.buffer.read(33);assert len(key)==32
 layout=_inspect(home,prefix)
 protect(layout,original,gate,fd,key,hashlib.sha256(key).hexdigest(),rp,owner_confirmed=True,checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL))
 raise AssertionError('crash not reached')
initial=dict(os.environ)
with tempfile.TemporaryDirectory(prefix='luna-boot-exchange-qa.',dir=here.parent) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';boot=home/'.termux/boot';fake=base/'fake-bin'
 for p in (home,prefix,root,boot,fake,prefix/'var/run'):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 hook=boot/'00-luna-telegram';hook.write_bytes(old);hook.chmod(0o700);st=hook.lstat();old_inode=(st.st_dev,st.st_ino)
 gate=root/'admission';gate.write_bytes(b'CLOSED\n');gate.chmod(0o600);fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 started=base/'old-started';wake=fake/'termux-wake-lock'
 wake.write_text('#!'+str(shell)+'\nprintf WAIT > '+str(started)+'\nexec /system/bin/sleep 120\n');wake.chmod(0o700)
 # Old boot is held at its first local command; never reach actual service.
 env={'HOME':str(home),'PREFIX':str(prefix),'PATH':str(fake)+':'+str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','LANG':'C.UTF-8','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib')}
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix)
 (prefix/'var/run/service-daemon.pid').write_text(str(os.getpid())+'\n')
 p=subprocess.Popen([str(hook)],env=env,cwd=home,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def wait(fn,timeout=12):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   if fn():return True
   time.sleep(.05)
  raise AssertionError('boot process condition timeout')
 key=os.urandom(32);kp=hashlib.sha256(key).hexdigest();rp=hashlib.sha256(b'held-native-boot-release').hexdigest()
 args=(layout,original,gate,fd,key,kp,rp)
 try:
  wait(lambda:started.exists());assert p.poll() is None
  assert p.pid in relevant(layout,shell,sv,old_inode)
  print('OWNER_BOOT_NATIVE_DIRECT_OLD_HOOK_PROCESS_IDENTIFIED',flush=True)
  c=subprocess.run([str(python),'-I','-S','-B',str(here/'native_boot_exchange_check.py'),'--protect-child',str(home),str(prefix),str(gate),str(fd),rp],input=key,env=env,pass_fds=(fd,),capture_output=True,timeout=15)
  assert c.returncode==-signal.SIGKILL,(c.returncode,c.stdout,c.stderr)
  assert load(*args)[1]=='new'
  assert protect(*args,owner_confirmed=True)=='guarded-v2'
  assert hook.read_bytes()==new
  _,backup,tx=paths(layout);assert (tx/'slot').read_bytes()==old and ((tx/'slot').stat().st_dev,(tx/'slot').stat().st_ino)==old_inode
  assert (backup/'original.sh').read_bytes()==original and set(x.name for x in boot.iterdir())=={hook.name}
  print('OWNER_BOOT_NATIVE_ACTUAL_SIGKILL_EXCHANGE_RECOVERED_OLD_INODE_PASS',flush=True)
  try:assert_quiet(layout,original,shell,sv,gate,fd,old_inode=old_inode)
  except Held:print('OWNER_BOOT_NATIVE_IN_FLIGHT_OLD_HOOK_HELD_AFTER_EXCHANGE',flush=True)
  else:raise AssertionError('old hook admitted as quiet')
  assert p.poll() is None
  os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
  assert assert_quiet(layout,original,shell,sv,gate,fd,old_inode=old_inode)
  print('OWNER_BOOT_NATIVE_OLD_PROCESS_REAPED_FRESH_QUIET_PASS',flush=True)
  # Run the swapped exact hook. The live test daemon PID exists, and the
  # wake-lock fixture now returns. No service or network is touched.
  wake.write_text('#!'+str(shell)+'\nexit 0\n')
  q=subprocess.run([str(hook)],env=env,cwd=home,capture_output=True,timeout=10)
  assert q.returncode==0 and gate.read_bytes()==b'CLOSED\n'
  assert assert_quiet(layout,original,shell,sv,gate,fd,old_inode=old_inode)
  assert hook.read_bytes()==new and (tx/'slot').read_bytes()==old and (backup/'original.sh').read_bytes()==original
  print('OWNER_BOOT_NATIVE_SWAPPED_EXACT_GUARD_RUN_CLOSED_GATE_PRESERVED_PASS',flush=True)
 finally:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
  os.close(fd);os.environ.clear();os.environ.update(initial)
