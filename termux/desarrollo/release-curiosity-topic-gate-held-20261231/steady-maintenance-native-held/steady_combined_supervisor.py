"""One real concurrent held service cycle after the durable recovery issuer exited."""
import os,sys,stat,subprocess,time,fcntl,shlex,re,json
from pathlib import Path
import fixture_helpers as q
import key_supervisor_binding_qa as b
import integrated_key_role_qa as keys
from normal_telegram_supervisor_qa import WORKER_BOOTSTRAP
here=Path(__file__).parent.resolve()
HELPER='a6a7c83f50db17486639acbb924de508c461ede6d7838de2ed5f31502a1834a2'
WORKERS={'steady_normal_worker.py':'80520eb405975eae5710b0f6d00db431521a29c3630d3ffcf2be4c0ad38bbc92','steady_maintenance_worker.py':'ca718b2a2e6175728f6e8a5a64429c7f39f53d6173be182b1d850efdf21560cc'}
def run(r,base,bundle,key,receiptpin):
 env=q.lab_child_env(r);gate=base/'admission';exe=Path(env['PREFIX'])/'bin/runsv'
 assert b.sha((here/'transition_steady_held.py').read_bytes())==HELPER
 b.put(base/'steady-synthetic-date',str(int(time.time())).encode())
 procs=[];fds=[]
 def start(name,file):
  worker=here/file;assert b.sha(worker.read_bytes())==WORKERS[file]
  service=base/name;service.mkdir(mode=0o700);b.put(service/'down',b'')
  args=[sys.executable,'-I','-S','-B','-c',WORKER_BOOTSTRAP,str(worker),WORKERS[file],str(r),str(base),str(bundle),str(here),str(service),b.sha(key),receiptpin,HELPER]
  b.put(service/'run',('#!'+str(Path(env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode(),0o700)
  log=base/(name+'.log')
  with log.open('xb') as f:p=subprocess.Popen([str(exe),str(service)],cwd=base,env=env,stdout=f,stderr=subprocess.STDOUT)
  procs.append((p,service));sf=b.pidfd(p.pid);fds.append(sf)
  b.poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
  b.poll_until(lambda:'down:' in b.sv(env,service,'status'))
  receipt=b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())
  def quiet():
   assert p.poll() is None and not b.ready(sf) and b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())==receipt
   assert 'down:' in b.sv(env,service,'status') and int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
   return True
  return p,service,log,sf,quiet,args
 def negative(which,expect):
  p,s,log,sf,quiet,args=which;assert quiet()
  before=log.read_text();b.sv(env,s,'once')
  b.poll_until(lambda:'STEADY_MAINTENANCE_HELD' in log.read_text()[len(before):],30)
  b.poll_until(lambda:'down:' in b.sv(env,s,'status'))
  d=log.read_text()[len(before):]
  assert d.count('STEADY_MAINTENANCE_HELD')==1 and expect in d and 'STEADY_MAINTENANCE_ADMITTED_BEFORE_PRODUCT' not in d and quiet(),d
 def denied_lock(path):
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise AssertionError('missing lease '+path.name)
  finally:os.close(fd)
 def enter(which,marker):
  p,s,log,sf,quiet,args=which;assert quiet()
  before=log.read_text();b.sv(env,s,'once')
  try:b.poll_until(lambda:marker in log.read_text()[len(before):],55)
  except BaseException:print('STEADY_COMBINED_FIXTURE_FAILURE',log.read_text()[len(before):][-8000:],flush=True);raise
  status=b.sv(env,s,'status');mat=re.search(r'run: .*?\(pid (\d+)\)',status);assert mat,status
  child=int(mat.group(1));fd=b.pidfd(child);fds.append(fd);wr=b.proc_receipt(child,Path(sys.executable),args,p.pid)
  assert not b.ready(fd) and os.path.samefile(Path('/proc')/str(child)/'cwd',s)
  return before,fd,wr
 def alive(which,witness):
  p,s,log,sf,quiet,args=which;prior,fd,wr=witness
  assert not b.ready(fd) and b.proc_receipt(wr['pid'],Path(sys.executable),args,p.pid)==wr
 def finish(which,witness,marker,seconds):
  p,s,log,sf,quiet,args=which;prior,fd,wr=witness
  alive(which,witness);b.put(s/'release',b'RELEASE\n')
  try:assert b.ready(fd,seconds*1000);b.poll_until(lambda:'down:' in b.sv(env,s,'status'));keys.original_gone(wr);assert quiet()
  except BaseException:print('STEADY_COMBINED_FIXTURE_FAILURE',log.read_text()[len(prior):][-12000:],flush=True);raise
  d=log.read_text()[len(prior):]
  if d.count(marker)!=1:print('STEADY_COMBINED_FIXTURE_FAILURE',d[-12000:],flush=True)
  assert d.count(marker)==1 and 'STEADY_MAINTENANCE_HELD' not in d,d
  return d
 try:
  tg=start('steady-telegram','steady_normal_worker.py');maint=start('steady-maintenance','steady_maintenance_worker.py');rival=start('steady-maintenance-rival','steady_maintenance_worker.py')
  receipt=(base/'steady.json').read_bytes();assert b.sha(receipt)==receiptpin
  before={n:(r/n).read_bytes() for n in ('.telegram_owner','memoria_telegram.json')}
  wtg=enter(tg,'STEADY_NORMAL_ACTUAL_POLL 501 504')
  assert (r/q.m.CURSOR).read_text()=='504';alive(tg,wtg)
  for path in (gate,base/'steady-telegram-role',r/'.luna_telegram.lock'):denied_lock(path)
  legacy=os.open(r/'.luna_automejora.lock',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   fcntl.flock(legacy,fcntl.LOCK_EX|fcntl.LOCK_NB);negative(maint,'legacy consumer busy before product')
  finally:os.close(legacy)
  wm=enter(maint,'STEADY_MAINTENANCE_ACTUAL_QA_HOLDS_LEASE')
  alive(tg,wtg);alive(maint,wm)
  for path in (gate,base/'steady-telegram-role',base/'steady-maintenance-role',r/'.luna_telegram.lock',r/'.luna_automejora.lock'):denied_lock(path)
  assert (r/q.m.CURSOR).read_text()=='504';negative(rival,'consumer role busy before product')
  print('STEADY_ACTUAL_TELEGRAM_MAINTENANCE_CONCURRENT_LEASES_RIVAL_HELD',flush=True)
  d=finish(maint,wm,'STEADY_MAINTENANCE_PRODUCT_FINISHED',110)
  for marker in ('NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_BOUND','NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS','NORMAL_MAINTENANCE_ACTUAL_COORDINATOR_SNAPSHOT_AUDIT_REAP_PASS','NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER'):
   lines=[l for l in d.splitlines() if l.startswith(marker)];assert len(lines)==1,marker;print(lines[0],flush=True)
  verifiers=[l for l in d.splitlines() if l.startswith('NORMAL_MAINTENANCE_ACTUAL_VERIFIER 0 ')];assert len(verifiers)==1;print(verifiers[0],flush=True)
  alive(tg,wtg);denied_lock(gate);assert (r/q.m.CURSOR).read_text()=='504'
  print('STEADY_MAINTENANCE_ACTUAL_AUDIT_REAP_TELEGRAM_STILL_ACTIVE',flush=True)
  finish(tg,wtg,'STEADY_NORMAL_PRODUCT_FINISHED 501 504',25)
  assert b.sha((base/'steady.json').read_bytes())==receiptpin and all((r/n).read_bytes()==v for n,v in before.items())
  assert json.loads((r/'recuerdos_luna.json').read_text())['extra']=='conservar'
  for p,s,lg,sf,quiet,args in (tg,maint,rival):
   assert quiet();b.sv(env,s,'exit');assert b.ready(sf,15000);p.wait(timeout=15);assert p.returncode==0
  print('STEADY_COMBINED_ACTUAL_ROLES_REAP_CURSOR504_PASS',flush=True)
 finally:
  for p,s in procs:
   if not (s/'release').exists():b.put(s/'release',b'RELEASE\n')
  for p,s in procs:
   if p.poll() is None:
    try:b.sv(env,s,'exit');p.wait(timeout=15)
    except BaseException:p.terminate();p.wait(timeout=10)
  for fd in fds:os.close(fd)
