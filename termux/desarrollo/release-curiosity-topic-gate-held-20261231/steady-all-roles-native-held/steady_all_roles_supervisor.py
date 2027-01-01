"""One real concurrent held service cycle after the durable recovery issuer exited."""
import os,sys,stat,subprocess,time,fcntl,shlex,re,json
from pathlib import Path
import fixture_helpers as q
import key_supervisor_binding_qa as b
import integrated_key_role_qa as keys
from normal_telegram_supervisor_qa import WORKER_BOOTSTRAP
here=Path(__file__).parent.resolve()
HELPER='c8a17853b476e40939edd942632ec98c9d9d243de83c16a5012e12f55c086ff2'
WORKERS={'steady_normal_worker.py':'80520eb405975eae5710b0f6d00db431521a29c3630d3ffcf2be4c0ad38bbc92','steady_maintenance_worker.py':'e8f36e49058c22e2a87d8297b77713b335372be416d1b97862d0849074406372'}
WORKERS['steady_channel_key_worker.py']='e432a141c7a014c3585cbf1e13d8dd8df443a6a0209883e3f59de894c6d1d610'
def run(r,base,bundle,key,receiptpin):
 env=q.lab_child_env(r);gate=base/'admission';exe=Path(env['PREFIX'])/'bin/runsv'
 assert b.sha((here/'transition_steady_held.py').read_bytes())==HELPER
 b.put(base/'steady-synthetic-date',str(int(time.time())).encode())
 receipt=(base/'steady.json').read_bytes();tag=(base/'steady.tag').read_bytes();assert b.sha(receipt)==receiptpin
 doc=json.loads(receipt);home=Path(doc['key_home']['path']);assert home.parent==bundle and home.name.startswith('luna-key-home-') and home!=r and home.resolve()==home
 keyenv=dict(env,HOME=str(home),TMPDIR=str(base));account=home/'.config/luna/cuenta.json';account_before=account.read_bytes();kstate=home/'.config/luna/estado_keys.json'
 cstate=r/'estado_actualizaciones.json'
 b.put(base/'steady-cycle',b'2')
 procs=[];fds=[]
 def start(name,file):
  e=keyenv if name=='steady-keys' else env
  worker=here/file;assert b.sha(worker.read_bytes())==WORKERS[file]
  service=base/name;service.mkdir(mode=0o700);b.put(service/'down',b'')
  args=[sys.executable,'-I','-S','-B','-c',WORKER_BOOTSTRAP,str(worker),WORKERS[file],str(r),str(base),str(bundle),str(here),str(service),b.sha(key),receiptpin,HELPER]
  b.put(service/'run',('#!'+str(Path(env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode(),0o700)
  log=base/(name+'.log')
  with log.open('xb') as f:p=subprocess.Popen([str(exe),str(service)],cwd=base,env=e,stdout=f,stderr=subprocess.STDOUT)
  procs.append((p,service,e));sf=b.pidfd(p.pid);fds.append(sf)
  b.poll_until(lambda:(service/'supervise/status').is_file() and (service/'supervise/status').stat().st_size==20)
  b.poll_until(lambda:'down:' in b.sv(e,service,'status'))
  receipt=b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())
  def quiet():
   assert p.poll() is None and not b.ready(sf) and b.proc_receipt(p.pid,exe,[str(exe),str(service)],os.getpid())==receipt
   assert 'down:' in b.sv(e,service,'status') and int.from_bytes((service/'supervise/status').read_bytes()[12:16],'little')==0
   return True
  return p,service,log,sf,quiet,args,e
 def negative(which,expect):
  p,s,log,sf,quiet,args,e=which;assert quiet()
  before=log.read_text();b.sv(e,s,'once')
  b.poll_until(lambda:'STEADY_MAINTENANCE_HELD' in log.read_text()[len(before):],30)
  b.poll_until(lambda:'down:' in b.sv(e,s,'status'))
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
  p,s,log,sf,quiet,args,e=which;assert quiet()
  before=log.read_text();b.sv(e,s,'once')
  try:b.poll_until(lambda:marker in log.read_text()[len(before):],55)
  except BaseException:print('STEADY_COMBINED_FIXTURE_FAILURE',log.read_text()[len(before):][-8000:],flush=True);raise
  status=b.sv(e,s,'status');mat=re.search(r'run: .*?\(pid (\d+)\)',status);assert mat,status
  child=int(mat.group(1));fd=b.pidfd(child);fds.append(fd);wr=b.proc_receipt(child,Path(sys.executable),args,p.pid)
  assert not b.ready(fd) and os.path.samefile(Path('/proc')/str(child)/'cwd',s)
  return before,fd,wr
 def alive(which,witness):
  p,s,log,sf,quiet,args,e=which;prior,fd,wr=witness
  assert not b.ready(fd) and b.proc_receipt(wr['pid'],Path(sys.executable),args,p.pid)==wr
 def finish(which,witness,marker,seconds):
  p,s,log,sf,quiet,args,e=which;prior,fd,wr=witness
  alive(which,witness);b.put(s/'release',b'RELEASE\n')
  try:assert b.ready(fd,seconds*1000);b.poll_until(lambda:'down:' in b.sv(e,s,'status'));keys.original_gone(wr);assert quiet()
  except BaseException:print('STEADY_COMBINED_FIXTURE_FAILURE',log.read_text()[len(prior):][-12000:],flush=True);raise
  d=log.read_text()[len(prior):]
  if d.count(marker)!=1:print('STEADY_COMBINED_FIXTURE_FAILURE',d[-12000:],flush=True)
  assert d.count(marker)==1 and not any(x.startswith(('STEADY_MAINTENANCE_HELD','STEADY_NORMAL_HELD','STEADY_CHANNEL_HELD','STEADY_KEYS_HELD')) for x in d.splitlines()),d
  return d
 try:
  tg=start('steady-telegram','steady_normal_worker.py')
  ch=start('steady-channel','steady_channel_key_worker.py')
  kw=start('steady-keys','steady_channel_key_worker.py')
  maint=start('steady-maintenance','steady_maintenance_worker.py')
  before={n:(r/n).read_bytes() for n in ('.telegram_owner','memoria_telegram.json')}
  wtg=enter(tg,'STEADY_NORMAL_ACTUAL_POLL 501 504')
  assert (r/q.m.CURSOR).read_text()=='504'
  chbefore=cstate.read_bytes();wch=enter(ch,'STEADY_CHANNEL_ACTUAL_LEASE 2')
  wk=enter(kw,'STEADY_KEYS_ACTUAL_LEASE 2')
  wm=enter(maint,'STEADY_MAINTENANCE_ACTUAL_QA_HOLDS_LEASE')
  for role,w in ((tg,wtg),(ch,wch),(kw,wk),(maint,wm)):alive(role,w)
  for path in (gate,base/'steady-telegram-role',base/'steady-channel-role',base/'steady-keys-role',base/'steady-maintenance-role',r/'.luna_telegram.lock',r/'.luna_canal.lock',r/'.luna_automejora.lock'):denied_lock(path)
  assert cstate.read_bytes()==chbefore and account.read_bytes()==account_before and (r/q.m.CURSOR).read_text()=='504'
  print('STEADY_ALL_FOUR_ACTUAL_ROLES_CONCURRENT_SHARED_EXCLUSION_PASS',flush=True)
  d=finish(ch,wch,'STEADY_CHANNEL_PRODUCT_FINISHED 2 actual',25)
  assert json.loads(cstate.read_bytes())['estado']=='actual'
  alive(kw,wk);alive(maint,wm);alive(tg,wtg);denied_lock(gate)
  d=finish(kw,wk,'STEADY_KEYS_PRODUCT_FINISHED 2',25)
  assert account.read_bytes()==account_before and all(v['estado']=='no_configurada' and not v['configurada'] for v in json.loads(kstate.read_bytes()).values())
  channel_after=cstate.read_bytes();key_after=kstate.read_bytes()
  alive(maint,wm);alive(tg,wtg);denied_lock(gate)
  print('STEADY_FIRST_TWO_ROLES_REAP_MAINT_TELEGRAM_EXCLUDE_TRANSITION',flush=True)
  d=finish(maint,wm,'STEADY_MAINTENANCE_PRODUCT_FINISHED',110)
  for marker in ('NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_BOUND','NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS','NORMAL_MAINTENANCE_ACTUAL_COORDINATOR_SNAPSHOT_AUDIT_REAP_PASS','NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER'):
   lines=[l for l in d.splitlines() if l.startswith(marker)];assert len(lines)==1,marker;print(lines[0],flush=True)
  verifiers=[l for l in d.splitlines() if l.startswith('NORMAL_MAINTENANCE_ACTUAL_VERIFIER 0 ')];assert len(verifiers)==1;print(verifiers[0],flush=True)
  alive(tg,wtg);denied_lock(gate);assert (r/q.m.CURSOR).read_text()=='504'
  print('STEADY_ALL_FOUR_AUDIT_REAP_TELEGRAM_STILL_ACTIVE',flush=True)
  finish(tg,wtg,'STEADY_NORMAL_PRODUCT_FINISHED 501 504',25)
  assert b.sha((base/'steady.json').read_bytes())==receiptpin and (base/'steady.tag').read_bytes()==tag
  assert all((r/n).read_bytes()==v for n,v in before.items()) and json.loads((r/'recuerdos_luna.json').read_text())['extra']=='conservar'
  assert cstate.read_bytes()==channel_after and kstate.read_bytes()==key_after and account.read_bytes()==account_before
  for p,s,lg,sf,quiet,args,e in (tg,ch,kw,maint):
   assert quiet();b.sv(e,s,'exit');assert b.ready(sf,15000);p.wait(timeout=15);assert p.returncode==0
  fd=os.open(gate,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  finally:os.close(fd)
  print('STEADY_ALL_FOUR_ACTUAL_ORDERED_DRAIN_REAPS_CURSOR504_PASS',flush=True)
 finally:
  for p,s,e in procs:
   if not (s/'release').exists():b.put(s/'release',b'RELEASE\n')
  for p,s,e in procs:
   if p.poll() is None:
    try:b.sv(e,s,'exit');p.wait(timeout=15)
    except BaseException:p.terminate();p.wait(timeout=10)
  for fd in fds:os.close(fd)
