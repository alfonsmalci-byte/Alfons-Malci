"""Synthetic fixture with genuine f334 map and policy; no product execution."""
import os,sys,stat,tempfile,hashlib,hmac,json,subprocess,fcntl,contextlib,select
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
from steady_admission_held import *
cur=here.parent/'p1-curiosity-private-gate-held'
raw=(cur/'source-map.json').read_bytes();assert sha(raw)==SOURCE
m=json.loads(raw);assert len(m)==206
assert {p.name:sha(p.read_bytes()) for p in (cur/'fixture-stage').glob('*.py')}==m
reg=(cur/'retarget/normal_helper_registry_qa.py').read_bytes();assert sha(reg)==REGISTRY
ns={'__file__':str(cur/'retarget/normal_helper_registry_qa.py'),'__name__':'registry_scope'};exec(compile(reg,ns['__file__'],'exec'),ns)
def put(p,b):
 p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-steady-qa.',dir=here) as t:
 top=Path(t);root=top/'root';base=top/'authority';helpers=top/'helpers'
 for p in (root,base,helpers):p.mkdir(mode=0o700)
 put(helpers/'normal_helper_registry_qa.py',reg)
 for n,h in ns['PINS'].items():
  b=(cur/'retarget'/(n+'.py')).read_bytes();assert sha(b)==h;put(helpers/(n+'.py'),b)
 mods=registry(helpers);g,mp=mods[:2]
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(cur/'fixture-stage'/n).read_bytes();put(root/n,b);put(active/n,b)
 put(active/'manifest.json',g.json_bytes({'version':'8.0.44','creado':'SYNTHETIC_STEADY_QA','files':m}))
 for n in LOCKS:put(root/n,b'')
 extra='test_preserved_probe.py';eb=b'raise AssertionError("MUST_NOT_RUN")\n';put(root/extra,eb)
 policy=mp.make_policy(m,{extra:sha(eb)},PACKAGE,None,{n:0o600 for n in [*m,extra]})
 policy_pin=mp.save_policy(base/'policy.json',policy)
 gate=base/'gate';put(gate,b'OPEN\n');key=os.urandom(32);keypin=sha(key)
 doc=stable_document(root,base,helpers,mods,policy_pin);wire=g.json_bytes(doc);tag=hmac.digest(key,wire,'sha256')
 put(base/'steady.json',wire);put(base/'steady.tag',tag)
 # Prior transition receipt ties startup to mutable data and live recovery PID;
 # this held document must not include either. Real state is synthetic only.
 for n,b in {'.env':b'SYNTHETIC_ONLY=1\n','.telegram_owner':b'10001\n','memoria_telegram_offset.json':b'501','memoria_telegram.json':b'{"turns":[]}', 'recuerdos_luna.json':b'{"recuerdos":[]}'}.items():put(root/n,b)
 assert all(x not in wire for x in (b'cursor',b'history',b'pid',b'.env'))
 def run(role='telegram',supplied_key=key,pin=keypin,expect=True):
  cmd=['unshare','--user','--map-current-user','--net','--',sys.executable,'-I','-S','-B',str(here/'steady_admission_held.py'),str(root),str(base),str(helpers),role,pin]
  result=subprocess.run(cmd,input=supplied_key,capture_output=True,timeout=30,env={'PATH':'/usr/bin:/bin','HOME':str(top),'TMPDIR':str(top),'LANG':'C.UTF-8'})
  if expect:assert result.returncode==0 and b'HELD_STEADY_READONLY_FRESH_PASS' in result.stdout,(result.returncode,result.stdout,result.stderr)
  else:assert result.returncode==2 and b'HELD_STEADY_REFUSED' in result.stdout,(result.returncode,result.stdout,result.stderr)
 def change(path,data,label):
  before=path.read_bytes();mode=stat.S_IMODE(path.stat().st_mode);path.write_bytes(data)
  try:run(expect=False)
  finally:path.write_bytes(before);path.chmod(mode)
  print('STEADY_NEGATIVE_HELD',label,flush=True)
 run()
 # Real fresh process after changing actual files and without old controller;
 # the probe audit hook aborts if it even opens these names.
 put(root/'memoria_telegram_offset.json',b'513');put(root/'memoria_telegram.json',b'{"turns":["synthetic new turn"]}');put(root/'recuerdos_luna.json',b'{"recuerdos":["synthetic note"]}')
 run();run('maintenance');run('channel');run('keys')
 assert (root/'memoria_telegram_offset.json').read_bytes()==b'513' and (root/extra).read_bytes()==eb
 print('STEADY_FRESH_AFTER_MUTABLE_DATA_CHANGE_ALL_FOUR_ROLES_PASS',flush=True)
 # Two fresh read-only roles may share the gate, but a transition cannot
 # take the exclusive lock until both actual processes have exited.
 procs=[]
 try:
  for role in ('telegram','maintenance'):
   cmd=['unshare','--user','--map-current-user','--net','--',sys.executable,'-I','-S','-B',str(here/'steady_admission_held.py'),str(root),str(base),str(helpers),role,keypin,'--hold-synthetic']
   z=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'/usr/bin:/bin','HOME':str(top),'TMPDIR':str(top),'LANG':'C.UTF-8'})
   procs.append(z);z.stdin.write(key);z.stdin.close()
   assert select.select([z.stdout],[],[],10)[0]
   line=z.stdout.readline();assert line==('HELD_STEADY_SHARED_LEASE_READY '+role+'\n').encode(),line
  fd=os.open(gate,os.O_RDONLY)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:pass
   else:raise AssertionError('transition acquired during shared leases')
  finally:os.close(fd)
  put(base/'release-qa',b'RELEASE\n')
  for z in procs:
   assert z.wait(timeout=15)==0 and b'HELD_STEADY_READONLY_FRESH_PASS' in z.stdout.read()
  fd=os.open(gate,os.O_RDONLY)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  finally:os.close(fd)
  print('STEADY_TWO_REAL_SHARED_ROLES_EXCLUSIVE_REFUSED_THEN_FREE_PASS',flush=True)
 finally:
  for z in procs:
   if z.poll() is None:z.kill();z.wait(timeout=5)
  (base/'release-qa').unlink(missing_ok=True)
 run(supplied_key=b'X'*32,expect=False);run(pin='0'*64,expect=False);run('invalid',expect=False)
 print('STEADY_NEGATIVE_HELD', 'wrong key, wrong pin, unauthorized role',flush=True)
 change(base/'steady.json',wire+b' ','receipt altered')
 change(base/'steady.tag',b'X'*32,'tag altered')
 # Even an authenticated changed scope is rejected by the independently
 # recomputed actual policy closure.
 forged=dict(doc,seal='0'*64);data=g.json_bytes(forged);put(base/'steady.json',data);put(base/'steady.tag',hmac.digest(key,data,'sha256'))
 try:run(expect=False)
 finally:put(base/'steady.json',wire);put(base/'steady.tag',tag)
 print('STEADY_NEGATIVE_HELD','authenticated wrong seal',flush=True)
 forged=dict(doc,interpreter=dict(doc['interpreter'],sha256='0'*64));data=g.json_bytes(forged);put(base/'steady.json',data);put(base/'steady.tag',hmac.digest(key,data,'sha256'))
 try:run(expect=False)
 finally:put(base/'steady.json',wire);put(base/'steady.tag',tag)
 print('STEADY_NEGATIVE_HELD','authenticated wrong interpreter',flush=True)

 change(gate,b'CLOSED\n','closed gate')
 fd=os.open(gate,os.O_RDONLY)
 try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);run(expect=False)
 finally:os.close(fd)
 print('STEADY_NEGATIVE_HELD','exclusive transition gate',flush=True)
 change(root/'luna_curiosidad.py',(root/'luna_curiosidad.py').read_bytes()+b' ','altered managed source')
 change(active/'manifest.json',(active/'manifest.json').read_bytes()+b' ','altered seal')
 change(root/extra,eb+b' ','changed preserved extra')
 put(root/'unknown_extra.py',b'raise AssertionError("NOT EXECUTED")\n')
 try:run(expect=False)
 finally:(root/'unknown_extra.py').unlink()
 print('STEADY_NEGATIVE_HELD','unknown executable',flush=True)
 put(root/g.JOURNAL,b'{}')
 try:run(expect=False)
 finally:(root/g.JOURNAL).unlink()
 print('STEADY_NEGATIVE_HELD','pending journal',flush=True)
 q=root/LOCKS[2];old=q.with_name('temp-lock-original');q.rename(old);put(q,b'')
 try:run(expect=False)
 finally:q.unlink();old.rename(q)
 print('STEADY_NEGATIVE_HELD','replaced owner lock inode',flush=True)
 change(helpers/'normal_helper_registry_qa.py',reg+b' ','registry pin')
 run()
 assert (base/'steady.json').read_bytes()==wire and (base/'steady.tag').read_bytes()==tag
 print('STEADY_HELD_READ_ONLY_RESTART_ADMISSION_PASS 16 NEGATIVES FINAL_EXACT',flush=True)
