"""Real host/Bionic custody test; all opaque bytes in this fixture synthetic."""
import os,sys,stat,signal,subprocess,tempfile,fcntl,tarfile,json,hashlib
from pathlib import Path
here=Path(__file__).parent.resolve();host='--host' in sys.argv;phase='old' if '--rollback' in sys.argv else 'new'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
if host:
 assert sys.platform=='linux';ws=here.parent;helpers=ws/'p1-date-rollover-held/final-output';lab=here;oldpath=ws/'p1-cumulative-automation/exact43';extraspath=ws/'p1-cumulative-automation/luna-termux-official/composed/public-extra';env0=dict(os.environ)
else:
 assert sys.platform=='android' and os.getuid()>=10000;helpers=here;lab=here.parent;oldpath=lab/'exact43';extraspath=lab/'composed/public-extra';env0=dict(os.environ)
 assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
sys.path[:0]=[str(here),str(helpers)]
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_stage_qa as a
import adaptive_actual_descriptor_qa as d
import owner_joint_transaction as j
old,new,base_hash,delta_map=a.maps_and_delta((helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes());assert len(old)==112 and len(new)==206 and j.sha(g.json_bytes(new))==j.wx.SOURCE

def put(p,b):p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=lab) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';release=home/'.luna-release'
 for p in (home,prefix,root,release):p.mkdir(mode=0o700)
 key=os.urandom(32);put(release/'authority.key',key);put(root/'.luna_synthetic_fixture_ONLY',b'LUNA_ADAPTIVE_QA_SYNTHETIC_20261228\n')
 for n in j.ALL_LOCKS:put(root/n,b'')
 known={};opaque={};opaque_content={};old_bytes_original={}
 for n,h in old.items():
  b=(oldpath/n).read_bytes();assert j.sha(b)==h;old_bytes_original[n]=b
  if n in d.VARIANTS:
   lf=2 if n=='luna_master_system.py' else 1;b=b.rstrip(b'\n')+b'\n'*lf;assert j.sha(b) in d.VARIANTS[n]
  put(root/n,b);put(root/g.SEALS[0]/n,b);known[n]=j.sha(b)
 authority=release/'authority-stage';authority.mkdir(mode=0o700)
 for n,b in a.apply_delta_canonical(old_bytes_original,old,new,base_hash,delta_map).items():put(authority/n,b)
 assert g.top_hashes(authority,allowed=new)==new
 for n in ('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh'):
  b=(extraspath/n).read_bytes();assert j.sha(b) in d.EXTRAS[n];put(root/n,b);put(root/g.SEALS[0]/n,b);known[n]=j.sha(b)
 for idx,n in enumerate([f'opaque_extra_{i}.py' for i in range(7)]+['opaque_legacy.sh']):
  b=f'# synthetic private-looking canary {idx}\nraise RuntimeError("never execute")\n'.encode() if n.endswith('.py') else b'#!/bin/sh\nexit 99\n'
  put(root/n,b);put(root/g.SEALS[0]/n,b);opaque[n]=j.sha(b);opaque_content[root/n]=b;opaque_content[root/g.SEALS[0]/n]=b
 nested={}
 for i in range(73):
  n=f'legacy_archive/part_{i%4}/opaque_nested_{i}.txt';b=f'SYNTHETIC_OPAQUE_CONTENT_{i:03d}'.encode();put(root/g.SEALS[0]/n,b);nested[n]=j.sha(b);opaque_content[root/g.SEALS[0]/n]=b
 full={**known,**opaque,**nested};assert len(full)==196 and len(known)==115
 put(root/g.SEALS[0]/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'QA_OPAQUE_196','files':full}))
 prior={};prior_all={}
 if host:
  for n in old:
   b=(oldpath/n).read_bytes();put(root/g.SEALS[1]/n,b);prior[n]=j.sha(b)
 else:
  z=lab/'old42.tgz';assert j.sha(z.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
  with tarfile.open(z) as ar:
   for e in ar.getmembers():
    assert e.isfile() and '/' not in e.name;b=ar.extractfile(e).read();put(root/g.SEALS[1]/e.name,b);prior[e.name]=j.sha(b)
  assert len(prior)==109
 for i in range(9):
  n=f'legacy_archive/opaque_previous_{i}.md';b=f'SYNTHETIC_PREVIOUS_{i}'.encode();put(root/g.SEALS[1]/n,b);prior_all[n]=j.sha(b);opaque_content[root/g.SEALS[1]/n]=b
 put(root/g.SEALS[1]/'manifest.json',g.json_bytes({'version':'8.0.43' if host else '8.0.42','creado':'QA_OPAQUE_PREVIOUS','files':{**prior,**prior_all}}))
 gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 env=env0 if host else {'PATH':str(lab/'runtime/bin')+':/data/data/com.termux/files/usr/bin:/system/bin','LD_LIBRARY_PATH':str(lab/'runtime/lib')+':/data/data/com.termux/files/usr/lib','LANG':'C.UTF-8'}
 env={**env,'HOME':str(home),'PREFIX':str(prefix)}
 collision=next(iter(sorted(set(new)-set(old))));cfg=j.canon({'old':old,'new':new,'known':known,'prev':prior,'collision':collision});python=Path(sys.executable).resolve(strict=True)
 original_inodes={n:(root/n).stat().st_ino for n in g.SEALS};opaque_inodes={p:p.stat().st_ino for p in opaque_content};v=release/'opaque-vault-held'
 def run(mode,expected=0):
  r=subprocess.run([str(python),'-I','-S','-B',str(here/'native_opaque_child.py'),str(helpers),str(home),str(prefix),str(gate),str(fd),mode],input=cfg,env=env,capture_output=True,timeout=140,pass_fds=(fd,))
  assert r.returncode==expected,(mode,r.returncode,r.stdout[-2000:],r.stderr[-4000:]);assert b'OPAQUE_OPEN_FORBIDDEN' not in r.stderr
  return r.stdout.decode()
 def negative(mode,want):
  out=run(mode);assert 'OPAQUE_NEGATIVE_HELD' in out and want in out,out
 # Real four supervisors with old exact wrappers persistently down, actual
 # original boot guard and no existing product process. All state synthetic.
 import sqlite3,time,ssl,threading
 from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
 from contextlib import ExitStack
 from owner_runtime_layout import _inspect
 from owner_runsv_proof_held import Observation,status,marker,exact_supervisors,pidfd,alive,process,selected_environment
 from owner_wrapper_bank import ROLE
 import boot_guard_exchange as bg
 import owner_opaque_steady_held as steady
 from owner_boot_guard import variants as boot_variants
 assert not host
 runtime=lab/'runtime';app=Path('/data/data/com.termux/files/usr');runsvdir=runtime/'bin/runsvdir';runsv=runtime/'bin/runsv';sv=runtime/'bin/sv';services=prefix/'var/service'
 (prefix/'bin').mkdir();services.mkdir(parents=True,mode=0o700);(prefix/'bin/sh').symlink_to(app/'bin/sh');(prefix/'bin/python').symlink_to(python)
 original=(here/'boot-original.sh').read_bytes();rp=j.sha(b'opaque-owner-joint-synthetic');kp=j.sha(key);launch=release/'launcher.py'
 template=(here/'launcher_fixture.template.py').read_text();text=template.replace('__HELPERS__',repr(str(here))).replace('__HELPER_SHA__',repr(j.sha((here/'owner_opaque_steady_held.py').read_bytes()))).replace('__KEYPIN__',repr(kp)).replace('__RELEASEPIN__',repr(rp));put(launch,text.encode());pin=j.sha(launch.read_bytes())
 raw={};inos={}
 for n,(script,opt,_) in ROLE.items():
  s=services/n;s.mkdir(mode=0o700)
  raw[n]=('#!'+str(prefix/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/'+script+'"'+''.join(' '+x for x in opt)+' 2>&1\n').encode();(s/'run').write_bytes(raw[n]);(s/'run').chmod(0o700);inos[n]=(s/'run').stat().st_ino;put(s/'down',b'')
 data={'.env':b'SYNTHETIC_OWNER_ONLY=not-a-secret\nTELEGRAM_TOKEN=71:'+b's'*35+b'\n','recuerdos_luna.json':json.dumps({'version':1,'recuerdos':['Conservar nota de prueba'],'aprendizajes':[{'pregunta':'año del proyecto','respuesta':'Fecha 2025','fecha':'2026-01-01T00:00:00+00:00','historial':[],'origen':'usuario','variantes':[],'usos':0}],'extra':'conservar'},ensure_ascii=False).encode()}
 for n,b in data.items():put(root/n,b)
 db=root/'memoria-synthetic.sqlite3'
 with sqlite3.connect(db) as con:con.execute('CREATE TABLE fixture(v TEXT)');con.execute('INSERT INTO fixture VALUES (?)',('conservar',));con.commit()
 db.chmod(0o600);data[db.name]=db.read_bytes()
 initial=dict(os.environ);os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix)
 log=(base/'supervisor.log').open('wb');sup=subprocess.Popen([str(runsvdir),str(services)],cwd=base,env=env,stdout=log,stderr=subprocess.STDOUT)
 # Disposable HTTPS fixture; no real Telegram endpoint. Only worker code
 # snapshot remaps its fixed api.telegram.org socket to this loopback port.
 import owner_queue_bounded_held as bt
 queue_work=release/'queue-tls-work';queue_work.mkdir(mode=0o700)
 cert=queue_work/'cert.pem';tlskey=queue_work/'key.pem';helper=queue_work/'loopback-only.py'
 put(cert,(lab/'dynamic-tls-fixture/cert.pem').read_bytes());put(tlskey,(lab/'dynamic-tls-fixture/key.pem').read_bytes())
 secret='71:'+'s'*35;queue_mode=['nonempty'];queue_calls=[]
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   body=json.loads(self.rfile.read(int(self.headers['Content-Length'])));method=self.path.rsplit('/',1)[1]
   assert self.path.startswith('/bot'+secret+'/') and method in bt.ALLOWED and body==bt.ALLOWED[method] and 'offset' not in body
   queue_calls.append(method);r={'getMe':{'id':71,'is_bot':True},'getWebhookInfo':{'url':'','pending_update_count':0},'getUpdates':[{'synthetic':'NOT_EMITTED'}] if queue_mode[0]=='nonempty' else []}[method]
   raw=json.dumps({'ok':True,'result':r}).encode();self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,tlskey);server.socket=ctx.wrap_socket(server.socket,server_side=True)
 thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 code=(here/'owner_queue_observe_held.py').read_bytes()+f"""
import socket
_real=socket.create_connection
def only_loopback(address,*a,**kw):
 assert address==('api.telegram.org',443)
 return _real(('127.0.0.1',{server.server_port}),*a,**kw)
socket.create_connection=only_loopback
""".encode();put(helper,code);tlsdoc=j.canon({'helper':j.sha(code),'ca':j.sha(cert.read_bytes())});put(queue_work/'authority.json',tlsdoc);tlspin=j.sha(tlsdoc)

 def wait(fn,timeout=60):
  end=time.monotonic()+timeout;last=None
  while time.monotonic()<end:
   assert sup.poll() is None
   try:
    x=fn()
    if x:return x
   except (OSError,ValueError,RuntimeError) as e:last=e
   time.sleep(.075)
  raise AssertionError('quiet timeout '+str(last))
 def call(op,n):return subprocess.run([str(sv),'-w','7',op,str(services/n)],env=env,capture_output=True,timeout=12)
 def logs():return (base/'supervisor.log').read_text(errors='replace')
 def check_data(mutable=False):
  assert all((root/n).read_bytes()==b for n,b in data.items() if not (mutable and n=='recuerdos_luna.json'))
  if mutable:
   m=json.loads((root/'recuerdos_luna.json').read_text());assert m['extra']=='conservar' and 'Conservar nota de prueba' in m['recuerdos']
  with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as con:assert con.execute('PRAGMA quick_check').fetchall()==[('ok',)] and con.execute('SELECT v FROM fixture').fetchall()==[('conservar',)]
 def observe():return Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=fd)
 def fresh(mode,expected=0):
  command=[str(python),'-I','-S','-B',str(here/'native_opaque_joint_child.py'),str(home),str(prefix),str(runsv),str(python),str(gate),str(fd),rp,mode,pin,tlspin]
  r=subprocess.run(command,env=env,pass_fds=(fd,),capture_output=True,timeout=180);assert r.returncode==expected,(mode,r.returncode,r.stdout[-2000:],r.stderr[-4000:]);assert b'OPAQUE_OPEN_FORBIDDEN' not in r.stderr;return r.stdout.decode()
 witness=None;complete=False
 try:
  hook,bootbackup,boottx=bg.paths(layout);hook.parent.mkdir(mode=0o700,parents=True);hook.write_bytes(original);hook.chmod(0o700);bootold=hook.stat().st_ino
  assert bg.protect(layout,original,gate,fd,key,kp,rp,owner_confirmed=True)=='guarded-v2' and (boottx/'slot').stat().st_ino==bootold
  assert j.boot_proof(layout,runsv,gate,fd,original,key,kp,rp)
  witness=wait(observe);assert not witness.children and witness.check_drained()
  out=run('prepare');assert 'OPAQUE_CUSTODY_PREPARED' in out
  out=run('stage');assert 'OPAQUE_KNOWN_STAGE_ACTUAL_206_TWO_LF_PRESERVED_THREE_KNOWN_EXTRAS_OMITTED_PASS' in out
  import owner_live_inventory_held as inventory
  report=inventory.capture(root,old,new,witness.check_drained);assert report['known_live']==known and inventory.counts(report,old)['top_opaque_metadata_only']==8
  print('DYNAMIC_OUTER_REPORTED_VECTOR_ACTUAL_DRAINED_INVENTORY_PASS',flush=True)
  prior_child=subprocess.run([str(python),'-I','-S','-B',str(here/'old_owner_dynamic_normal.py'),str(root),'normal'],cwd=root,env=env,capture_output=True,timeout=60)
  assert prior_child.returncode==0 and b'OWNER_LAYOUT_OLD112_ACTUAL_NORMAL_ENTRY_CALC87_EMPTY_CURSOR123_HEALTH_SILENT_FAILURE_NOTICE_JOINED_PASS' in prior_child.stdout and witness.check_drained(),prior_child.stderr[-1500:]
  print('DYNAMIC_OUTER_ACTUAL_OLD_PRODUCT_CURSOR123_REAP_PASS',flush=True)
  witness.__exit__();witness=None
  for n in ('.telegram_owner','memoria_telegram.json'):data[n]=(root/n).read_bytes()
  assert (root/'memoria_telegram_offset.json').read_text()=='123';check_data()
  rogueproc=subprocess.Popen([str(python),'-I','-S','-B','-c','import time;time.sleep(30)',str(root/'opaque_extra_0.py')],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   time.sleep(.2);out=fresh('negative-prepare');assert 'OPAQUE_JOINT_NATIVE_REAL_UNADMITTED_PROCESS_REFUSED_BEFORE_MUTATION' in out and not (root/'.luna_opaque_source_HELD_QA.json').exists();print(out.strip(),flush=True)
  finally:rogueproc.terminate();rogueproc.wait(timeout=5)
  out=fresh('nonempty-prepare');assert 'DYNAMIC_OUTER_NONEMPTY_QUEUE_HELD_BEFORE_SOURCE_MARKER_PASS' in out and not (root/'.luna_opaque_source_HELD_QA.json').exists()
  assert queue_calls==['getMe','getWebhookInfo','getUpdates'];print(out.strip(),flush=True);queue_mode[0]='empty';queue_calls.clear()
  out=fresh('prepare');assert 'OPAQUE_JOINT_NATIVE_DURABLE_PREPARE_ACTUAL_RUNSV_PASS' in out and queue_calls==['getMe','getWebhookInfo','getUpdates','getWebhookInfo'];print(out.strip(),flush=True)
  fresh('commit-crash',-signal.SIGKILL)
  assert not (root/'.luna_opaque_source_HELD_QA.json').exists() and (root/'.luna_identity_migration_HELD_QA/committed').is_file() and gate.read_bytes()==b'CLOSED\n'
  doc,w,gateid=steady.load(layout,gate,fd,original,key,kp,rp)
  with j.joined(root) as tok:
   assert steady.source_ready(layout,gateid,key,kp,doc,released=True,before_start=True,closed_guard=lambda:steady.v.scope(layout,gate,fd,tok)==gateid)
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE);check_data()
  print('OPAQUE_JOINT_NATIVE_REAL_SIGKILL_AFTER_SOURCE_MARKER_UNLINK_GATE_CLOSED_PASS',flush=True)
  out=fresh('resume');assert 'OPAQUE_JOINT_NATIVE_FRESH_SOURCE_RELEASE_RESUME_PASS' in out and gate.read_bytes()==b'OPENED\n';print(out.strip(),flush=True)
  fcntl.flock(fd,fcntl.LOCK_UN)
  rogue=subprocess.run([str(python),'-I','-S','-B',str(launch),'--role','telegram'],env=env,cwd=root,capture_output=True,timeout=30);assert rogue.returncode!=0 and b'OWNER_STEADY_ACTUAL_ROLE_LEASE' not in rogue.stdout
  print('OPAQUE_JOINT_NATIVE_DIRECT_NO_RUNSV_REFUSED_PASS',flush=True)
  roles={n:v[2] for n,v in ROLE.items()};put(release/'qa-message-date',str(int(time.time())).encode())
  tg=next(n for n,v in roles.items() if v=='telegram');assert call('once',tg).returncode==0
  try:wait(lambda:'OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 123 126' in logs(),90)
  except BaseException:print(logs()[-12000:],flush=True);raise
  # Channel holds the actual root channel lock while reading. Finish that
  # admitted role before the maintenance worker needs the same lock.
  def blocked(path):
   x=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    try:fcntl.flock(x,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return True
    else:raise AssertionError('lease missing')
   finally:os.close(x)
  for role in ('channel','keys'):
   n=next(n for n,v in roles.items() if v==role);assert call('once',n).returncode==0
   try:wait(lambda:'OWNER_ACTUAL_'+role.upper()+'_PRODUCT_LEASE' in logs(),45)
   except BaseException:print(logs()[-12000:],flush=True);raise
   assert blocked(gate) and blocked(release/'roles'/role)
   put(release/('qa-'+role+'-release'),b'RELEASE\n')
   try:wait(lambda:status(layout,n)==0 and 'OWNER_STEADY_ACTUAL_ROLE_REAP_READY '+role in logs(),45)
   except BaseException:print(logs()[-12000:],flush=True);raise
  n=next(n for n,v in roles.items() if v=='maintenance');assert call('once',n).returncode==0
  try:wait(lambda:'OWNER_ACTUAL_MAINTENANCE_VERIFIER_LEASE' in logs(),120)
  except BaseException:print(logs()[-12000:],flush=True);raise
  assert blocked(gate) and blocked(release/'roles'/'maintenance') and blocked(release/'roles'/'telegram')
  put(release/'qa-maintenance-release',b'RELEASE\n')
  try:
   wait(lambda:status(layout,n)==0,170)
   assert 'OWNER_STEADY_ACTUAL_ROLE_REAP_READY maintenance' in logs(),'maintenance role exited without the required receipt'
  except BaseException:print(logs()[-12000:],flush=True);raise
  assert blocked(gate)
  mark=release/'qa-telegram-release';put(mark,b'RELEASE\n');wait(lambda:status(layout,tg)==0 and 'OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 123 126' in logs(),45)
  mark.unlink();assert call('once',tg).returncode==0
  try:wait(lambda:'OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 126 129' in logs(),90)
  except BaseException:print(logs()[-12000:],flush=True);raise
  assert blocked(gate) and (root/'memoria_telegram_offset.json').read_text()=='129';put(mark,b'RELEASE\n');wait(lambda:status(layout,tg)==0 and 'OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 126 129' in logs(),45)
  lines=logs().splitlines();assert lines.count('OPAQUE_ACTUAL_TELEGRAM_EIGHT_PRESERVED_PYTHON_IMPORTS_REFUSED')==2
  for line in ('OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 123 126','OWNER_IDENTITY_NEW_TELEGRAM_REPLAY_NOT_REPEATED','OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 126 129'):
   assert lines.count(line)==1;print(line,flush=True)
  print('OPAQUE_JOINT_NATIVE_TWO_REAL_TELEGRAM_RUNSV_UNKNOWN_IMPORTS_REFUSED_PASS',flush=True)
  for line in ('OWNER_ACTUAL_CHANNEL_UNVERIFIED_UPDATE_NOT_DOWNLOADED_OR_INSTALLED_PASS','OWNER_ACTUAL_KEYS_SYNTHETIC_TELEGRAM_ONLY_NO_NETWORK_PASS','OPAQUE_NATIVE_THREE_ACTUAL_MANAGED_WORKERS_INHERITED_PARENT_ROLE_AND_LOCKS_PASS','OWNER_ACTUAL_AUDIT_COORDINATOR_CHILD_WITH_INHERITED_GATES_REAP_PASS'):
   assert lines.count(line)==1;print(line,flush=True)
  for prefix_line in ('OWNER_ACTUAL_MAINTENANCE_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_PASS ','OWNER_ACTUAL_MAINTENANCE_VERIFIER_RESULT 0 '):
   found=[l for l in lines if l.startswith(prefix_line)];assert len(found)==1;print(found[0],flush=True)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);assert os.pwrite(fd,b'CLOSED\n',0)==7;os.fsync(fd);assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
  assert all((v/n).stat().st_ino==i for n,i in original_inodes.items()) and not (root/g.SEALS[1]).exists()
  assert all((root/n).stat().st_ino==opaque_inodes[root/n] and (root/n).read_bytes()==opaque_content[root/n] for n in opaque)
  assert hook.read_bytes()==boot_variants(original)[2] and (boottx/'slot').read_bytes()==original;check_data(mutable=True)
  print('OPAQUE_JOINT_NATIVE_LAST_ROLE_REAP_GATE_RECLOSED_SOURCE_DATA_AND_UNKNOWN_PRESERVED_PASS',flush=True)
  complete=True
 finally:
  if witness is not None:witness.__exit__()
  try:
   if complete:
    # runsvdir handles HUP by signalling its runsv children and exiting
    # immediately (111), not by joining those processes. Keep exact pidfds
    # open across HUP and wait for every actual writer of supervise/status
    # before the disposable directory can be removed.
    assert sup.poll() is None and all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
    ids=exact_supervisors(layout,runsv)
    with ExitStack() as stack:
     claims={}
     for n,pid in ids.items():
      procfd=pidfd(pid);stack.callback(os.close,procfd)
      observed=process(pid,runsv,services/n);assert observed[1]==sup.pid and alive(procfd)
      selected_environment(pid,layout);assert process(pid,runsv,services/n)==observed
      claims[n]=(procfd,observed)
     assert ids==exact_supervisors(layout,runsv) and all(alive(f) and process(ids[n],runsv,services/n)==v for n,(f,v) in claims.items())
     sup.send_signal(signal.SIGHUP);assert sup.wait(timeout=12)==111
     deadline=time.monotonic()+15
     while any(alive(f) for f,v in claims.values()):
      assert time.monotonic()<deadline,'exact disposable runsv child still active after HUP';time.sleep(.025)
     assert all(not alive(f) for f,v in claims.values())
     print('OPAQUE_OPERATIONS_REAL_FOUR_RUNSV_WRITERS_EXITED_AFTER_PARENT_HUP_PASS',flush=True)
   elif sup.poll() is None:
    for n in ROLE:
     try:call('down',n)
     except BaseException:pass
    sup.send_signal(signal.SIGHUP)
    try:sup.wait(timeout=12)
    except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
  finally:
   server.shutdown();server.server_close();thread.join(timeout=3);log.close();os.close(fd);os.environ.clear();os.environ.update(initial)
 print('OPAQUE_JOINT_NATIVE_DISPOSABLE_SUPERVISOR_ENDED',sup.returncode,flush=True)
assert complete and not base.exists()
print('OPAQUE_OPERATIONS_NATIVE_SYNTHETIC_TREE_CLEANUP_AFTER_ALL_WRITERS_PASS',flush=True)
