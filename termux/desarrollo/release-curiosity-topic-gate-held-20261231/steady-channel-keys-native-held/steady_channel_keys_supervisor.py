"""Actual observer and key watcher with signed steady receipt in one synthetic epoch."""
import os,sys,stat,subprocess,time,fcntl,shlex,re,json
from pathlib import Path
import fixture_helpers as q
import key_supervisor_binding_qa as b
import integrated_key_role_qa as keys
from normal_telegram_supervisor_qa import WORKER_BOOTSTRAP
here=Path(__file__).parent.resolve()
HELPER='c8a17853b476e40939edd942632ec98c9d9d243de83c16a5012e12f55c086ff2'
WORKER='30ac8afff05b3ba5ca35b5e2f1e8e2958dab4aaa177ecf45a670908de8ed2eaf'
def run(r,base,bundle,key,receiptpin):
 env=q.lab_child_env(r);gate=base/'admission';exe=Path(env['PREFIX'])/'bin/runsv'
 worker=here/'steady_channel_key_worker.py'
 assert b.sha(worker.read_bytes())==WORKER and b.sha((here/'transition_steady_held.py').read_bytes())==HELPER
 receipt=(base/'steady.json').read_bytes();tag=(base/'steady.tag').read_bytes();assert b.sha(receipt)==receiptpin
 doc=json.loads(receipt);home=Path(doc['key_home']['path']);assert home.parent==bundle and home.name.startswith('luna-key-home-') and home!=r and home.resolve()==home
 keyenv=dict(env,HOME=str(home),TMPDIR=str(base))
 kstate=home/'.config/luna/estado_keys.json';account=home/'.config/luna/cuenta.json'
 old_account=account.read_bytes();old_kstate=kstate.read_bytes()
 prior={n:(r/n).read_bytes() for n in ('.telegram_owner','memoria_telegram.json','recuerdos_luna.json','experiencia_luna.sqlite3','ciclos_luna.sqlite3')}
 cstate=r/'estado_actualizaciones.json'
 procs=[];fds=[]
 def start(name):
  role='CHANNEL' if name.startswith('steady-channel') else 'KEYS';e=env if role=='CHANNEL' else keyenv
  s=base/name;s.mkdir(mode=0o700);b.put(s/'down',b'')
  args=[sys.executable,'-I','-S','-B','-c',WORKER_BOOTSTRAP,str(worker),WORKER,str(r),str(base),str(bundle),str(here),str(s),b.sha(key),receiptpin,HELPER]
  b.put(s/'run',('#!'+str(Path(e['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode(),0o700);log=base/(name+'.log')
  with log.open('xb') as f:p=subprocess.Popen([str(exe),str(s)],cwd=base,env=e,stdout=f,stderr=subprocess.STDOUT)
  procs.append((p,s,e));sf=b.pidfd(p.pid);fds.append(sf)
  b.poll_until(lambda:(s/'supervise/status').is_file() and (s/'supervise/status').stat().st_size==20)
  b.poll_until(lambda:'down:' in b.sv(e,s,'status'))
  rec=b.proc_receipt(p.pid,exe,[str(exe),str(s)],os.getpid())
  def quiet():
   assert p.poll() is None and not b.ready(sf) and b.proc_receipt(p.pid,exe,[str(exe),str(s)],os.getpid())==rec
   assert 'down:' in b.sv(e,s,'status') and int.from_bytes((s/'supervise/status').read_bytes()[12:16],'little')==0
   return True
  return p,s,log,sf,quiet,args,e,role
 def negative(which,expect):
  p,s,log,sf,quiet,args,e,role=which;assert quiet()
  before=log.read_text();b.sv(e,s,'once')
  b.poll_until(lambda:'STEADY_'+role+'_HELD' in log.read_text()[len(before):],30)
  b.poll_until(lambda:'down:' in b.sv(e,s,'status'));d=log.read_text()[len(before):]
  assert d.count('STEADY_'+role+'_HELD')==1 and expect in d and 'ADMITTED_BEFORE_PRODUCT' not in d and quiet(),d
 def denied_lock(path):
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise AssertionError('missing lease '+path.name)
  finally:os.close(fd)
 def enter(which,cycle):
  p,s,log,sf,quiet,args,e,role=which;assert quiet()
  before=log.read_text();marker=f'STEADY_{role}_ACTUAL_LEASE {cycle}'
  b.sv(e,s,'once')
  try:b.poll_until(lambda:marker in log.read_text()[len(before):],30)
  except BaseException:print('STEADY_CHANNEL_KEYS_FAILURE',log.read_text()[len(before):][-8000:],flush=True);raise
  status=b.sv(e,s,'status');mat=re.search(r'run: .*?\(pid (\d+)\)',status);assert mat,status
  child=int(mat.group(1));fd=b.pidfd(child);fds.append(fd);wr=b.proc_receipt(child,Path(sys.executable),args,p.pid)
  assert not b.ready(fd) and os.path.samefile(Path('/proc')/str(child)/'cwd',s)
  return before,fd,wr
 def alive(which,w):
  p,s,log,sf,quiet,args,e,role=which;_,fd,wr=w
  assert not b.ready(fd) and b.proc_receipt(wr['pid'],Path(sys.executable),args,p.pid)==wr
 def finish(which,w,cycle):
  p,s,log,sf,quiet,args,e,role=which;before,fd,wr=w
  alive(which,w);b.put(s/'release',b'RELEASE\n')
  assert b.ready(fd,25000);b.poll_until(lambda:'down:' in b.sv(e,s,'status'));keys.original_gone(wr);assert quiet()
  d=log.read_text()[len(before):];marker=f'STEADY_{role}_PRODUCT_FINISHED {cycle}'
  assert d.count(marker)==1 and d.count('ADMITTED_BEFORE_PRODUCT')==1 and 'HELD' not in d,d
  (s/'release').unlink();print(next(l for l in d.splitlines() if l.startswith(marker)),flush=True)
  return wr
 try:
  ch=start('steady-channel');chrival=start('steady-channel-rival');kw=start('steady-keys');kwrival=start('steady-keys-rival')
  b.put(base/'steady-cycle',b'1')
  legacy=os.open(r/'.luna_canal.lock',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   fcntl.flock(legacy,fcntl.LOCK_EX|fcntl.LOCK_NB);negative(ch,'legacy consumer busy before product')
  finally:os.close(legacy)
  base_state=cstate.read_bytes()
  def pair(cycle):
   state=cstate.read_bytes();wch=enter(ch,cycle);assert cstate.read_bytes()==state
   wk=enter(kw,cycle);alive(ch,wch);alive(kw,wk)
   for path in (gate,base/'steady-channel-role',base/'steady-keys-role',r/'.luna_canal.lock'):denied_lock(path)
   negative(chrival,'consumer role busy before product');negative(kwrival,'consumer role busy before product')
   assert cstate.read_bytes()==state and account.read_bytes()==old_account and b.sha((base/'steady.json').read_bytes())==receiptpin
   print('STEADY_CHANNEL_KEYS_CONCURRENT_RIVALS_HELD',cycle,flush=True)
   first=finish(ch,wch,cycle)
   alive(kw,wk);denied_lock(gate) # transition still excluded by key watcher lease
   second=finish(kw,wk,cycle)
   return first,second
  a,z=pair(1);actual1=json.loads(cstate.read_bytes());assert actual1['estado']=='disponible_sin_verificar'
  keys1=json.loads(kstate.read_bytes());assert all(v['estado']=='no_configurada' and not v['configurada'] for v in keys1.values())
  # Local synthetic progress only, no owner file or credentials. Verify the
  # receipt does not pin these legitimately mutable states on the next restart.
  actual1['synthetic_historical_field']='PRESERVE';q.put(cstate,json.dumps(actual1,ensure_ascii=False).encode())
  changed=json.loads(kstate.read_bytes());name=next(iter(changed));changed[name]['detalle']='SYNTHETIC_OLD_DETAIL';q.put(kstate,json.dumps(changed,ensure_ascii=False).encode())
  q.put(base/'steady-cycle',b'2')
  c,d=pair(2)
  assert (a['pid'],a['start'])!=(c['pid'],c['start']) and (z['pid'],z['start'])!=(d['pid'],d['start'])
  final=json.loads(cstate.read_bytes());assert final['estado']=='actual' and final['synthetic_historical_field']=='PRESERVE'
  assert json.loads(kstate.read_bytes())==keys1 and account.read_bytes()==old_account
  assert b.sha((base/'steady.json').read_bytes())==receiptpin and (base/'steady.tag').read_bytes()==tag
  assert (r/q.m.CURSOR).read_text()=='501' and all((r/n).read_bytes()==v for n,v in prior.items())
  for p,s,log,sf,quiet,args,e,role in (ch,chrival,kw,kwrival):
   assert quiet();b.sv(e,s,'exit');assert b.ready(sf,15000);p.wait(timeout=15);assert p.returncode==0
  print('STEADY_CHANNEL_KEYS_TWO_RESTARTS_SAME_RECEIPT_STATE_PROGRESS_REAP_PASS',flush=True)
 finally:
  for p,s,e in procs:
   if not (s/'release').exists():b.put(s/'release',b'RELEASE\n')
  for p,s,e in procs:
   if p.poll() is None:
    try:b.sv(e,s,'exit');p.wait(timeout=15)
    except BaseException:p.terminate();p.wait(timeout=10)
  for fd in fds:os.close(fd)
