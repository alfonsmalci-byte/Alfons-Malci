import os,sys,signal,subprocess,time,socket,json
from pathlib import Path
sys.path.insert(0,'/input')
from run_script_env_gate_qa import verify_runsv_environment as guard
from runit_identity_qa import process_identity
home=Path('/work/upstream_home');prefix=Path('/work/upstream_prefix');home.mkdir(mode=0o700);service=prefix/'var/service/luna-keys';service.mkdir(parents=True,mode=0o700);run=service/'run';run.write_text('#!/bin/sh\nexec /usr/bin/sleep 30\n');run.chmod(0o700);(service/'down').touch();boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();procs=[]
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
def start(exe):
 p=subprocess.Popen([str(exe),str(service)],cwd=service,env={'HOME':str(home),'PREFIX':str(prefix),'PATH':'/usr/bin:/bin'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);procs.append(p)
 wait(lambda:(service/'supervise/control').exists() and len(scan(exe))==1 and guard(service,exe,home,prefix));return p
def close(p):
 if p.poll() is None:
  try:cmd(b'x')
  except OSError:pass
  try:p.wait(timeout=2)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=2)
try:
 plain=Path('/input/plain/runsv');p=start(plain);assert guard(service,plain,home,prefix);cmd(b'u');wait(lambda:len(scan(plain))==1 and guard(service,plain,home,prefix));close(p)
 # start real verified-source supervisor compiled with the QA-only exec wrap
 exe=Path('/input/upstream/runsv');p=start(exe);tok=process_identity(p.pid,boot);cmd(b'u');wait(lambda:(service/'.qa-before-exec').exists());found=scan(exe);assert len(found)==2
 child=[x for x in found if int(x.name)!=p.pid];assert len(child)==1 and int(next(x for x in (child[0]/'status').read_text().splitlines() if x.startswith('PPid:')).split()[1])==p.pid
 try:guard(service,exe,home,prefix)
 except RuntimeError as e:assert str(e)=='supervisor no único'
 else:raise AssertionError('ambiguous supervisor accepted')
 (service/'.qa-release-exec').touch();wait(lambda:len(scan(exe))==1 and guard(service,exe,home,prefix));assert process_identity(p.pid,boot)==tok
 close(p)
 print(json.dumps({'actual_source_runsv_host_plain_accepts':True,'actual_source_runsv_host_linker_wrap':True,'same_exe_comm_cwd_candidates':2,'child_ppid_matches':True,'actual_guard_rejects_before_exec':True,'accepts_after_exec_same_token':True,'native_termux_binary':False,'native_device':False,'net_sockets_denied':3},sort_keys=True),flush=True)
finally:
 for p in reversed(procs):
  try:close(p)
  except (OSError,subprocess.TimeoutExpired):pass
