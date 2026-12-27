import os,sys,signal,subprocess,time,socket,json,threading
from pathlib import Path
sys.path.insert(0,'/input/candidate')
from run_script_env_gate_qa import verify_runsv_environment as guard
from runit_identity_qa import process_identity
home=Path('/work/candidate_home');prefix=Path('/work/candidate_prefix');home.mkdir(mode=0o700);service=prefix/'var/service/luna-keys';service.mkdir(parents=True,mode=0o700);run=service/'run';run.write_text('#!/bin/sh\nexec /usr/bin/sleep 30\n');run.chmod(0o700);(service/'down').touch();boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();procs=[]
for fam in [socket.AF_INET,socket.AF_INET6,socket.AF_UNIX]:
 try:socket.socket(fam,socket.SOCK_STREAM)
 except PermissionError:pass
 else:raise AssertionError('socket allowed')
def wait(f,sec=3):
 until=time.monotonic()+sec
 while time.monotonic()<until:
  try:
   if f():return
  except (OSError,ValueError,RuntimeError):pass
  time.sleep(.01)
 raise AssertionError('timeout')
def scan(exe):
 out=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid==os.getuid() and (p/'comm').read_text().strip()=='runsv' and (p/'cwd').resolve(strict=True)==service and (p/'exe').resolve(strict=True)==exe:out.append(p)
  except (FileNotFoundError,ProcessLookupError):continue
 return out
def cmd(c):
 fd=os.open(service/'supervise/control',os.O_WRONLY|os.O_NONBLOCK)
 try:assert os.write(fd,c)==1
 finally:os.close(fd)
def start(exe,wrong=False):
 p=subprocess.Popen([str(exe),str(service)],cwd=service,env={'HOME':str(home) if not wrong else '/work/foreign','PREFIX':str(prefix),'PATH':'/usr/bin:/bin'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);procs.append(p)
 wait(lambda:(service/'supervise/control').exists() and len(scan(exe))==1);return p
def close(p):
 if p.poll() is None:
  try:cmd(b'x')
  except OSError:pass
  try:p.wait(timeout=2)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=2)
def reject(exe,want):
 try:guard(service,exe,home,prefix)
 except RuntimeError as e:assert str(e)==want,(str(e),want);return
 raise AssertionError('guard unexpectedly accepted')
marker=service/'.qa-before-exec';release=service/'.qa-release-exec';exe=Path('/input/upstream/runsv')
try:
 # No candidate and wrong environment remain hard failures.
 reject(exe,'supervisor no único');p=start(exe,wrong=True);reject(exe,'entorno heredado no coincide');close(p)
 p=start(exe);tok=process_identity(p.pid,boot);assert guard(service,exe,home,prefix);cmd(b'u');wait(marker.exists);assert len(scan(exe))==2
 # Only synthetic external release makes the pre-exec child disappear from matching set.
 def go():time.sleep(.05);release.touch()
 t=threading.Thread(target=go);t.start();a=time.monotonic();assert guard(service,exe,home,prefix);elapsed=time.monotonic()-a;t.join();assert .035<=elapsed<.3 and process_identity(p.pid,boot)==tok and len(scan(exe))==1;close(p)
 # Persistent ambiguity never passes and does not change hold or processes.
 marker.unlink();release.unlink();p=start(exe);tok=process_identity(p.pid,boot);cmd(b'u');wait(marker.exists);assert len(scan(exe))==2
 a=time.monotonic();reject(exe,'supervisor no único');timeout=time.monotonic()-a;assert .18<=timeout<.4 and len(scan(exe))==2 and (service/'down').exists() and process_identity(p.pid,boot)==tok
 release.touch();wait(lambda:len(scan(exe))==1);assert guard(service,exe,home,prefix);close(p)
 print(json.dumps({'actual_source_fork_window_accepted_after_unique_same_token':True,'wait_s':elapsed,'persistent_fork_rejected':True,'timeout_s':timeout,'zero_rejected':True,'wrong_env_rejected':True,'hold_preserved':True,'native_device':False,'native_termux_binary':False},sort_keys=True),flush=True)
finally:
 for p in reversed(procs):
  try:close(p)
  except (OSError,subprocess.TimeoutExpired):pass
