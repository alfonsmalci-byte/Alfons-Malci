"""Fresh runsv workers after issuer exit, exact synthetic fixture only."""
import os,sys,stat,subprocess,time,fcntl,shlex,re,sqlite3
from contextlib import closing
from pathlib import Path
import fixture_helpers as q
import key_supervisor_binding_qa as b
import integrated_key_role_qa as keys
from normal_telegram_supervisor_qa import WORKER_BOOTSTRAP
here=Path(__file__).parent.resolve()
WORKER_PIN='06bf02a3d7946c7d8b14e333489a24a6ed53fca0e97d9fc94aa759df46e04664'
HELPER_PIN='742c7d0ec5d58b264614422bb311760e41c30e45ba7f0edc156452ec822b5f15'
def database_state(r):
 def rows(name,queries):
  path=r/name
  assert path.is_file() and not path.is_symlink()
  with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
   assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
   return [db.execute(q).fetchall() for q in queries]
 events,errors=rows('experiencia_luna.sqlite3',('SELECT * FROM eventos ORDER BY herramienta,estado','SELECT * FROM fallos ORDER BY huella'))
 cases,cycles=rows('ciclos_luna.sqlite3',('SELECT * FROM casos ORDER BY version,entrada','SELECT * FROM ciclo ORDER BY id'))
 return dict(events={row[:2]:row[2:] for row in events},errors=errors,cases={row[:2]:row[2:] for row in cases},cycles=cycles)
def database_progress(before,after,turns):
 ek=('calcular','ok');ck=('aritmetica-exacta-816','10*4/2')
 assert before['errors']==after['errors'] and before['cycles']==after['cycles']
 old=before['events'].get(ek,(0,0));new=after['events'][ek]
 assert new[0]==old[0]+turns and 0<=new[1]-old[1]<=3600000*turns
 assert {k:v for k,v in before['events'].items() if k!=ek}=={k:v for k,v in after['events'].items() if k!=ek}
 assert {k:v for k,v in before['cases'].items() if k!=ck}=={k:v for k,v in after['cases'].items() if k!=ck}
 old=before['cases'].get(ck);new=after['cases'][ck]
 if old is None:
  assert new[0:2]==('20','pendiente') and new[2]>0 and new[3]==0
 elif old[1]=='verificado':
  assert new[0:2]==old[0:2] and new[2]>=old[2] and new[3]==min(1000000000,old[3]+turns)
 else:assert new==old
 return True
def run(r,base,bundle,key,receiptpin):
 env=q.lab_child_env(r);gate=base/'admission';role=base/'steady-telegram-role';exe=Path(env['PREFIX'])/'bin/runsv'
 worker=here/'steady_normal_worker.py'
 assert b.sha(worker.read_bytes())==WORKER_PIN and b.sha((here/'transition_steady_held.py').read_bytes())==HELPER_PIN
 procs=[];fds=[]
 def start(name):
  service=base/name;service.mkdir(mode=0o700);b.put(service/'down',b'')
  args=[sys.executable,'-I','-S','-B','-c',WORKER_BOOTSTRAP,str(worker),WORKER_PIN,str(r),str(base),str(bundle),str(here),str(service),b.sha(key),receiptpin,HELPER_PIN]
  shell=('#!'+str(Path(env['PREFIX'])/'bin/sh')+'\nexec '+shlex.join(args)+'\n').encode()
  b.put(service/'run',shell,0o700);log=base/(name+'.log')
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
  b.poll_until(lambda:'STEADY_NORMAL_HELD' in log.read_text()[len(before):],30)
  b.poll_until(lambda:'down:' in b.sv(env,s,'status'))
  d=log.read_text()[len(before):]
  assert d.count('STEADY_NORMAL_HELD')==1 and expect in d and 'STEADY_NORMAL_ADMITTED_BEFORE_PRODUCT' not in d and quiet(),d
 def denied_lock(path):
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise AssertionError('missing lease '+path.name)
  finally:os.close(fd)
 def actual(which,rival,start_value):
  p,s,log,sf,quiet,args=which;assert quiet()
  before=log.read_text();b.sv(env,s,'once')
  expected=f'STEADY_NORMAL_ACTUAL_POLL {start_value} {start_value+3}'
  try:b.poll_until(lambda:expected in log.read_text()[len(before):],45)
  except BaseException:print('STEADY_NORMAL_FAILURE_LOG',log.read_text()[len(before):][-8000:],flush=True);raise
  status=b.sv(env,s,'status');mat=re.search(r'run: .*?\(pid (\d+)\)',status);assert mat,status
  child=int(mat.group(1));wf=b.pidfd(child)
  try:
   wr=b.proc_receipt(child,Path(sys.executable),args,p.pid)
   assert not b.ready(wf) and os.path.samefile(Path('/proc')/str(child)/'cwd',s)
   for path in (gate,role,r/'.luna_telegram.lock'):denied_lock(path)
   offset=r/q.m.CURSOR;assert int(offset.read_text())==start_value+3
   negative(rival,'consumer role busy before product')
   assert int(offset.read_text())==start_value+3 and not b.ready(wf)
   assert b.proc_receipt(child,Path(sys.executable),args,p.pid)==wr
   b.put(s/'release',b'RELEASE\n')
   assert b.ready(wf,25000);b.poll_until(lambda:'down:' in b.sv(env,s,'status'));keys.original_gone(wr);assert quiet()
   d=log.read_text()[len(before):]
   assert d.count(expected)==1 and d.count(f'STEADY_NORMAL_PRODUCT_FINISHED {start_value} {start_value+3}')==1 and d.count('STEADY_NORMAL_ADMITTED_BEFORE_PRODUCT')==1 and 'STEADY_NORMAL_HELD' not in d,d
   assert int(offset.read_text())==start_value+3
   if start_value==504:assert d.count('STEADY_NORMAL_DUPLICATE_PREVIOUS_TURN_NOT_REPEATED')==1
   (s/'release').unlink()
   print(expected,flush=True)
   print(f'STEADY_NORMAL_RIVAL_REFUSED_LEASES_REAP_PASS {start_value}',flush=True)
   return wr
  finally:os.close(wf)
 try:
  primary=start('steady-telegram');rival=start('steady-telegram-rival')
  steady=(base/'steady.json').read_bytes();assert b.sha(steady)==receiptpin
  stable_names=('.telegram_owner','recuerdos_luna.json','memoria_telegram.json','estado_actualizaciones.json')
  before={n:(r/n).read_bytes() for n in stable_names}
  data_before=database_state(r)
  b.put(base/'steady-synthetic-date',str(int(time.time())).encode())
  # A legacy consumer must prevent even the injected getMe.
  legacy=os.open(r/'.luna_telegram.lock',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   fcntl.flock(legacy,fcntl.LOCK_EX|fcntl.LOCK_NB);negative(primary,'legacy consumer busy before product')
  finally:os.close(legacy)
  assert (r/q.m.CURSOR).read_text()=='501'
  first=actual(primary,rival,501)
  db_first=database_state(r);assert database_progress(data_before,db_first,1)
  # Restart same supervised service with the same receipt and a changed cursor.
  # New child identity must be distinct; the previous parent is gone.
  second=actual(primary,rival,504)
  db_second=database_state(r);assert database_progress(db_first,db_second,1) and database_progress(data_before,db_second,2)
  print('STEADY_NORMAL_EXPERIENCE_TWO_TURNS_PRESERVED_OLD_ROWS_PASS',flush=True)
  assert (first['pid'],first['start'])!=(second['pid'],second['start'])
  assert b.sha((base/'steady.json').read_bytes())==receiptpin and all((r/n).read_bytes()==v for n,v in before.items())
  for p,s,lg,sf,quiet,args in (primary,rival):
   assert quiet();b.sv(env,s,'exit');assert b.ready(sf,15000);p.wait(timeout=15);assert p.returncode==0
  print('STEADY_NORMAL_TWO_RESTARTS_SAME_RECEIPT_ACTUAL_RUNSV_REAP_PASS',flush=True)
 finally:
  for p,s in procs:
   if p.poll() is None:
    if not (s/'release').exists():b.put(s/'release',b'RELEASE\n')
    try:b.sv(env,s,'exit');p.wait(timeout=15)
    except BaseException:p.terminate();p.wait(timeout=10)
  for fd in fds:os.close(fd)
