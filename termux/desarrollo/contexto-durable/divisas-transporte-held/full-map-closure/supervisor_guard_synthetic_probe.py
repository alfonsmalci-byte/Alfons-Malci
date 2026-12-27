import os,sys,signal,subprocess,time,socket,json
from pathlib import Path
sys.path.insert(0,'/input/candidate')
from run_script_env_gate_qa import verify_runsv_environment as guard
from runit_identity_qa import process_identity
home=Path('/work/host_candidate_home');prefix=Path('/work/host_candidate_prefix');service=prefix/'var/service/luna-keys';service.mkdir(parents=True,mode=0o700);home.mkdir(mode=0o700)
runsv=Path('/input/runsv');boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();procs=[]
for fam in [socket.AF_INET,socket.AF_INET6,socket.AF_UNIX]:
 try:socket.socket(fam,socket.SOCK_STREAM)
 except PermissionError:pass
 else:raise AssertionError('socket allowed')
assert not Path('/workspace').exists() and not Path('/home/agent').exists()
def start(mode,wrong=False):
 p=subprocess.Popen([str(runsv),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=service,env={'HOME':str(home) if not wrong else '/work/foreign','PREFIX':str(prefix),'PATH':'/usr/bin:/bin'},start_new_session=True);procs.append(p)
 assert p.stdout.read(1)==b'R';return p
def close(p):
 if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
 p.wait(timeout=3)
def scan():
 out=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdecimal():continue
  try:
   if p.stat().st_uid==os.getuid() and (p/'comm').read_text().strip()=='runsv' and (p/'cwd').resolve(strict=True)==service and (p/'exe').resolve(strict=True)==runsv:out.append(p)
  except (FileNotFoundError,ProcessLookupError):continue
 return out
def rejection(want):
 try:guard(service,runsv,home,prefix)
 except RuntimeError as e:assert str(e)==want,(str(e),want);return True
 raise AssertionError('guard accepted')
try:
 assert rejection('supervisor no único') and len(scan())==0
 p=start('window');tok=process_identity(p.pid,boot);assert len(scan())==1 and guard(service,runsv,home,prefix)
 p.stdin.write(b'F');p.stdin.flush();assert p.stdout.read(1)==b'C'
 found=scan();assert len(found)==2;others=[x for x in found if int(x.name)!=p.pid];assert len(others)==1
 parent=next(x for x in (others[0]/'status').read_text().splitlines() if x.startswith('PPid:')).split()[1];assert int(parent)==p.pid
 assert rejection('supervisor no único')
 p.stdin.write(b'E');p.stdin.flush();deadline=time.monotonic()+3
 while time.monotonic()<deadline:
  if len(scan())==1 and guard(service,runsv,home,prefix):break
  time.sleep(.02)
 else:raise AssertionError('child did not exec')
 assert process_identity(p.pid,boot)==tok
 q=start('duplicate');assert len(scan())==2;other=Path('/proc')/str(q.pid);assert int(next(x for x in (other/'status').read_text().splitlines() if x.startswith('PPid:')).split()[1])!=p.pid
 for _ in range(5):
  t=time.monotonic();assert rejection('supervisor no único');assert time.monotonic()-t<.12;time.sleep(.02)
 z=start('duplicate');assert len(scan())==3;t=time.monotonic();assert rejection('supervisor no único');assert time.monotonic()-t<.12;close(z)
 close(q);assert guard(service,runsv,home,prefix)
 close(p);assert len(scan())==0
 r=start('duplicate',wrong=True);assert rejection('entorno heredado no coincide');close(r)
 # A prior matching fork cannot be accepted if only the child remains.
 p=start('window');p.stdin.write(b'F');p.stdin.flush();assert p.stdout.read(1)==b'C';assert len(scan())==2
 import threading
 def lose_parent():time.sleep(.04);os.kill(p.pid,signal.SIGTERM)
 t=threading.Thread(target=lose_parent);t.start()
 try:assert rejection('supervisor no único')
 finally:t.join();p.wait(timeout=2);os.killpg(p.pid,signal.SIGTERM)

 print(json.dumps({'zero_rejected':True,'unique_accepted':True,'real_fork_same_exe_cwd_comm':2,'fork_child_ppid_matches':True,'old_guard_window_rejected':True,'unique_after_exec_same_identity_accepted':True,'persistent_unrelated_two_rejected_5':True,'wrong_env_rejected':True,'three_rejected':True,'parent_replaced_by_child_rejected':True,'actual_upstream_binary':False,'native_device':False,'net_sockets_denied':3},sort_keys=True),flush=True)
finally:
 for p in reversed(procs):
  try:close(p)
  except (OSError,subprocess.TimeoutExpired):pass
