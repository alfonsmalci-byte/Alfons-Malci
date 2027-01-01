"""Actual signed SDK35 source/seal + four wrapper joint transaction, HELD."""
import fcntl,hashlib,os,signal,subprocess,sys,tempfile,time,tarfile,json,sqlite3
from pathlib import Path
from dataclasses import asdict
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android'
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import Observation,Held,status,marker
from owner_wrapper_bank import ROLE
import owner_joint_transaction as j
import owner_steady_commit as steady
import owner_identity_closure_held as identity
import boot_guard_exchange as bg
from owner_boot_guard import variants
import adaptive_managed_stage_qa as a
import adaptive_code_transaction_qa as c
import adaptive_lifecycle_seal_qa as g
import adaptive_actual_descriptor_qa as d
lab=here.parent;runtime=lab/'runtime';app=Path('/data/data/com.termux/files/usr');python=Path(sys.executable).resolve(strict=True)
assert python.parent==runtime/'bin' and os.getuid()>=10000
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
old=lab/'exact43';old42=lab/'old42.tgz';rawmaps=(here/'map.json').read_bytes();delta=(here/'delta.literal').read_bytes();oldmap,newmap,base_hash,delta_map=a.maps_and_delta(rawmaps,delta)
assert len(oldmap)==112 and len(newmap)==206 and j.sha(g.json_bytes(newmap))==j.wx.SOURCE
assert j.sha(old42.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
runsvdir=runtime/'bin/runsvdir';runsv=runtime/'bin/runsv';sv=runtime/'bin/sv';original=(here/'boot-original.sh').read_bytes()
initial=dict(os.environ)
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=lab) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';services=prefix/'var/service';release=home/'.luna-release';stage=release/'stage';authority=release/'authority-stage'
 for p in (home,root,prefix,prefix/'bin',services,release,stage,authority):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 (prefix/'bin/sh').symlink_to(app/'bin/sh');(prefix/'bin/python').symlink_to(python)
 key=os.urandom(32);kp=j.sha(key);rp=j.sha(b'held-native-steady-release')
 put(release/'authority.key',key)
 launch=release/'launcher.py'
 template=(here/'launcher_fixture.template.py').read_text()
 text=template.replace('__HELPERS__',repr(str(here))).replace('__HELPER_SHA__',repr(j.sha((here/'owner_steady_commit.py').read_bytes()))).replace('__KEYPIN__',repr(kp)).replace('__RELEASEPIN__',repr(rp))
 put(launch,text.encode());pin=j.sha(launch.read_bytes())
 old_bytes={n:(old/n).read_bytes() for n in oldmap};assert {n:j.sha(b) for n,b in old_bytes.items()}==oldmap
 canonical=a.apply_delta_canonical(old_bytes,oldmap,newmap,base_hash,delta_map);assert {n:j.sha(b) for n,b in canonical.items()}==newmap
 for n,b in canonical.items():put(authority/n,b)
 accepted_variants=d.VARIANTS;extra_names=('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh');extra={}
 for n,b in old_bytes.items():
  if n in accepted_variants:b+=b'\n';assert j.sha(b) in accepted_variants[n]
  put(root/n,b);put(root/g.SEALS[0]/n,b)
 for n in extra_names:
  b=(lab/'composed/public-extra'/n).read_bytes();assert j.sha(b) in d.EXTRAS[n];extra[n]=j.sha(b);put(root/n,b);put(root/g.SEALS[0]/n,b)
 old_actual={n:j.sha((root/n).read_bytes()) for n in oldmap};old_full={**old_actual,**extra}
 assert len([n for n in oldmap if old_actual[n]!=oldmap[n]])==5 and len(extra)==3
 put(root/g.SEALS[0]/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'QA_JOINT_PUBLIC_VARIANTS','files':old_full}))
 with tarfile.open(old42) as z:
  prior={}
  for x in z.getmembers():
   assert x.isfile() and '/' not in x.name;b=z.extractfile(x).read();prior[x.name]=j.sha(b);put(root/g.SEALS[1]/x.name,b)
 assert len(prior)==109;put(root/g.SEALS[1]/'manifest.json',g.json_bytes({'version':'8.0.42','creado':'QA_JOINT_PUBLIC109','files':prior}))
 for n in j.ALL_LOCKS:put(root/n,b'')
 put(root/c.LAB_MARK,c.LAB_MARK_RAW)
 data={'.env':b'SYNTHETIC_OWNER_ONLY=not-a-secret\n','recuerdos_luna.json':json.dumps({'version':1,'recuerdos':['Conservar nota de prueba'],'aprendizajes':[{'pregunta':'año del proyecto','respuesta':'Fecha 2025','fecha':'2026-01-01T00:00:00+00:00','historial':[],'origen':'usuario','variantes':[],'usos':0}],'extra':'conservar'},ensure_ascii=False).encode()}
 for n,b in data.items():put(root/n,b)
 db=root/'memoria-synthetic.sqlite3'
 with sqlite3.connect(db) as con:con.execute('CREATE TABLE fixture(v TEXT)');con.execute('INSERT INTO fixture VALUES (?)',('conservar',));con.commit()
 db.chmod(0o600);data[db.name]=db.read_bytes()
 data_modes={n:(root/n).stat().st_mode for n in data}
 gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 raw={};inos={}
 for n,(script,opt,_) in ROLE.items():
  s=services/n;s.mkdir(mode=0o700)
  raw[n]=('#!'+str(prefix/'bin/sh')+'\ncd "$HOME/luna" || exit 1\nexec "$PREFIX/bin/python" "$HOME/luna/'+script+'"' + ''.join(' '+x for x in opt)+' 2>&1\n').encode()
  (s/'run').write_bytes(raw[n]);(s/'run').chmod(0o700);inos[n]=(s/'run').stat().st_ino;put(s/'down',b'')
 # All services initially held: actual source code is never executed by this
 # transaction test. Earlier native gate independently proved live reaps.
 env={'HOME':str(home),'PREFIX':str(prefix),'PATH':str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','LANG':'C.UTF-8','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib')}
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix)
 log=(base/'supervisor.log').open('wb');sup=subprocess.Popen([str(runsvdir),str(services)],cwd=base,env=env,stdout=log,stderr=subprocess.STDOUT)
 def wait(fn,timeout=25):
  end=time.monotonic()+timeout;last=None
  while time.monotonic()<end:
   assert sup.poll() is None
   try:
    v=fn()
    if v:return v
   except (OSError,ValueError,RuntimeError) as e:last=e
   time.sleep(.075)
  raise AssertionError('quiet timeout '+str(last))
 def observe():return Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=fd)
 def check_data(mutable=False):
  assert all((root/n).read_bytes()==b and (root/n).stat().st_mode==data_modes[n] for n,b in data.items() if not (mutable and n=='recuerdos_luna.json'))
  if mutable:
   m=json.loads((root/'recuerdos_luna.json').read_text());assert m['extra']=='conservar' and 'Conservar nota de prueba' in m['recuerdos']
  with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as con:assert con.execute('PRAGMA quick_check').fetchall()==[('ok',)] and con.execute('SELECT v FROM fixture').fetchall()==[('conservar',)]
 def call(op,n):
  return subprocess.run([str(sv),'-w','7',op,str(services/n)],env=env,capture_output=True,timeout=12)
 witness=None
 try:
  hook,bootbackup,boottx=bg.paths(layout);hook.parent.mkdir(mode=0o700,parents=True);hook.write_bytes(original);hook.chmod(0o700);bootold=hook.stat().st_ino
  assert bg.protect(layout,original,gate,fd,key,kp,rp,owner_confirmed=True)=='guarded-v2'
  assert (boottx/'slot').stat().st_ino==bootold and (bootbackup/'original.sh').read_bytes()==original
  assert j.boot_proof(layout,runsv,gate,fd,original,key,kp,rp)
  witness=wait(observe);assert not witness.children and witness.check_drained()
  with j.joined(root) as pretoken:
   pre=a.collect_under_lock(pretoken['fd'],oldmap,newmap,accepted_variants,extra);assert dict(pre.full_top)==old_full
  identity.observe_old(layout,python,here,env,gate,fd,witness,key,old_map=j.sha(g.json_bytes(old_full)))
  for n in ('.telegram_owner','memoria_telegram.json'):
   data[n]=(root/n).read_bytes();data_modes[n]=(root/n).stat().st_mode
  with j.joined(root) as token:
   base_receipt=a.collect_under_lock(token['fd'],oldmap,newmap,accepted_variants,extra);sfd=a.safe_open_dir(stage)
   try:sr=a.build_managed_stage(token['fd'],sfd,base_receipt,rawmaps,delta,accepted_variants,extra)
   finally:os.close(sfd)
   expected_new=dict(sr.managed_new);assert set(expected_new)==set(newmap) and set(n for n in newmap if expected_new[n]!=newmap[n])=={'inventario_luna.py','nube_luna.py'} and dict(sr.preserved_top)==extra
   seals={n:g.tree_snapshot(root/n,want_version='8.0.43' if n==g.SEALS[0] else None) for n in g.SEALS}
   profile=j.make_profile(sr,seals);ppin=j.ap.pin(profile)
   p=j.prepare(witness,stage,sr,token,original,key,kp,rp,seals,profile=profile);assert len(p)==64 and j.load_profile(layout,ppin)==profile
   def held():
    j.verify_locks(root,token);assert witness.check_drained() and j.wx.gate_identity(layout,gate,fd)
    return True
   ip=identity.create(layout,key,held,profile);assert set(ip)=={'anchor','plan','receipt'} and (root/identity.JOURNAL).exists()
  witness.__exit__();witness=None;check_data()
  print('OWNER_STEADY_NATIVE_JOINT_JOURNAL_DURABLE_PASS',flush=True)
  print('OWNER_ADAPTED_JOINT_EXACT_FIVE_LF_THREE_EXTRAS_TWO_RETAINED_PROFILE_BOUND',flush=True)
  def fresh(mode):
   cmd=[str(python),'-I','-S','-B',str(here/'native_steady_child.py'),str(home),str(prefix),str(runsv),str(python),str(gate),str(fd),rp,mode]
   wire=key+j.canon(asdict(sr))
   r=subprocess.run(cmd,input=wire,env=env,pass_fds=(fd,),capture_output=True,timeout=140)
   if mode in ('commit-crash','identity-crash'):assert r.returncode==-signal.SIGKILL,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
   else:assert r.returncode==0 and b'OWNER_STEADY_NATIVE_FRESH_COMMIT_RESUMED' in r.stdout,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
  fresh('commit-crash')
  assert not (root/g.JOURNAL).exists() and gate.read_bytes()==b'CLOSED\n'
  doc,_,_=steady.load(layout,gate,fd,original,key,kp,rp);assert (root/identity.JOURNAL).exists() and (root/identity.RECEIPT).exists()
  pro=j.profile_path(layout);correct=pro.read_bytes();altered=json.loads(correct);altered['managed_new']['inventario_luna.py']=newmap['inventario_luna.py'];pro.write_bytes(j.canon(altered))
  try:steady.load(layout,gate,fd,original,key,kp,rp)
  except (ValueError,RuntimeError):pass
  else:raise AssertionError('adaptation profile tamper admitted')
  pro.write_bytes(correct);assert steady.load(layout,gate,fd,original,key,kp,rp)[0]==doc
  print('OWNER_ADAPTED_PROFILE_CANONICAL_VARIANT_SUBSTITUTION_REFUSED',flush=True)
  try:steady.source_ready(layout,doc)
  except steady.mp.PolicyHeld as e:assert str(e)=='pending transition'
  else:raise AssertionError('identity journal did not hold source')
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE);check_data()
  print('OWNER_STEADY_NATIVE_SIGKILL_AFTER_SOURCE_JOURNAL_UNLINK_CLOSED_GATE_PASS',flush=True)
  fresh('identity-crash');assert gate.read_bytes()==b'CLOSED\n' and not (root/identity.JOURNAL).exists() and (root/identity.TX/'committed').is_file()
  assert (root/'memoria_telegram_offset.json').read_text()=='501' and identity.historical(layout,key,ip)
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE);check_data()
  print('OWNER_IDENTITY_SIGKILL_AFTER_IDENTITY_COMMIT_BEFORE_OPEN_PASS',flush=True)
  fresh('resume');assert gate.read_bytes()==b'OPENED\n' and not (root/identity.JOURNAL).exists() and (root/identity.TX/'committed').is_file()
  assert (root/'memoria_telegram_offset.json').read_text()=='501'
  assert identity.historical(layout,key,ip)
  # Actual historical commit tamper held before service admission; restore exact fixture bytes.
  marker_path=root/identity.TX/'committed';original_marker=marker_path.read_bytes();marker_path.write_bytes(original_marker+b' ')
  try:identity.historical(layout,key,ip)
  except (ValueError,RuntimeError):pass
  else:raise AssertionError('tampered identity commit admitted')
  marker_path.write_bytes(original_marker);assert identity.historical(layout,key,ip)
  plan_path=root/identity.TX/'plan';assert plan_path.read_bytes()==original_marker
  fake=json.loads(original_marker);fake['receipt_sha']='0'*64;fake=j.canon(fake)
  plan_path.write_bytes(fake);marker_path.write_bytes(fake)
  try:identity.historical(layout,key,ip)
  except (ValueError,RuntimeError):pass
  else:raise AssertionError('forged matching plan+marker admitted')
  plan_path.write_bytes(original_marker);marker_path.write_bytes(original_marker);assert identity.historical(layout,key,ip)
  print('OWNER_IDENTITY_FRESH_RECOVERY_COMMITTED_BEFORE_GATE_OPEN_PASS',flush=True)
  # The actual child shared this file description; release the exclusive
  # transition lock before admitting ordinary runsv children.
  fcntl.flock(fd,fcntl.LOCK_UN)
  print('OWNER_STEADY_NATIVE_FRESH_RECOVERY_OPENED_FIXED_LENGTH_GATE_PASS',flush=True)
  rogue=subprocess.run([str(python),'-I','-S','-B',str(launch),'--role','telegram'],env=env,cwd=root,capture_output=True,timeout=30)
  assert rogue.returncode!=0 and b'OWNER_STEADY_ACTUAL_ROLE_LEASE' not in rogue.stdout
  print('OWNER_STEADY_NATIVE_DIRECT_LAUNCH_WITHOUT_RUNSV_REFUSED',flush=True)
  roles={n:v[2] for n,v in ROLE.items()}
  put(release/'qa-message-date',str(int(time.time())).encode())
  def logs():return (base/'supervisor.log').read_text(errors='replace')
  n=next(n for n,v in roles.items() if v=='telegram');assert call('once',n).returncode==0
  try:wait(lambda:'OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 501 504' in logs(),60)
  except BaseException:print(logs()[-12000:],flush=True);raise
  for role in ('channel','keys','maintenance'):
   n=next(n for n,v in roles.items() if v==role);assert call('once',n).returncode==0
  try:wait(lambda:all('OWNER_STEADY_ACTUAL_ROLE_LEASE '+r in logs() for r in roles.values()),90)
  except BaseException:print(logs()[-12000:],flush=True);raise
  try:wait(lambda:'OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 501 504' in logs() and all('OWNER_ACTUAL_'+r+'_PRODUCT_LEASE' in logs() for r in ('CHANNEL','KEYS')) and 'OWNER_ACTUAL_MAINTENANCE_VERIFIER_LEASE' in logs(),120)
  except BaseException:print(logs()[-12000:],flush=True);raise
  assert (root/'memoria_telegram_offset.json').read_text()=='504' and identity.historical(layout,key,ip)
  assert all(status(layout,n)>0 and marker(layout,n) for n in ROLE)
  def blocked(path):
   x=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    try:fcntl.flock(x,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return True
    else:raise AssertionError('lease missing')
   finally:os.close(x)
  assert blocked(gate) and all(blocked(release/'roles'/r) for r in roles.values())
  print('OWNER_STEADY_NATIVE_ACTUAL_FOUR_RUNSV_WRAPPERS_SHARED_GATE_AND_ROLE_EXCLUSION_PASS',flush=True)
  ordered=[(next(n for n,v in roles.items() if v==r),r) for r in ('channel','keys','maintenance','telegram')]
  for n,r in ordered[:-1]:
   put(release/('qa-'+r+'-release'),b'RELEASE\n')
   try:wait(lambda:status(layout,n)==0 and 'OWNER_STEADY_ACTUAL_ROLE_REAP_READY '+r in logs(),150 if r=='maintenance' else 45)
   except BaseException:print(logs()[-12000:],flush=True);raise
   assert blocked(gate)
  n,r=ordered[-1];put(release/('qa-'+r+'-release'),b'RELEASE\n')
  wait(lambda:status(layout,n)==0 and 'OWNER_STEADY_ACTUAL_ROLE_REAP_READY '+r in logs(),150 if r=='maintenance' else 45)
  # A fresh actual runsv process again admits the historical receipt after
  # the first Telegram worker advanced its cursor and durable receipt.
  tg=next(n for n,v in roles.items() if v=='telegram');mark=release/'qa-telegram-release';mark.unlink()
  assert call('once',tg).returncode==0
  wait(lambda:'OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 504 507' in logs(),60)
  assert 'OWNER_IDENTITY_NEW_TELEGRAM_REPLAY_NOT_REPEATED' in logs() and (root/'memoria_telegram_offset.json').read_text()=='507'
  assert blocked(gate);put(mark,b'RELEASE\n');wait(lambda:status(layout,tg)==0 and 'OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 504 507' in logs(),45)
  assert identity.historical(layout,key,ip)
  # Export only actual observed, exact synthetic child markers. The earlier
  # successful guest had these assertions but kept the lines in supervisor.log;
  # the CI host then correctly failed when the markers were absent.
  lines=logs().splitlines()
  for line in ('OWNER_ACTUAL_CHANNEL_UNVERIFIED_UPDATE_NOT_DOWNLOADED_OR_INSTALLED_PASS','OWNER_ACTUAL_KEYS_NO_CONFIG_NO_NETWORK_PRIVATE_STATE_PASS','OWNER_ACTUAL_AUDIT_COORDINATOR_CHILD_WITH_INHERITED_GATES_REAP_PASS'):
   assert lines.count(line)==1,(line,lines.count(line));print(line,flush=True)
  maintenance=[l for l in lines if l.startswith('OWNER_ACTUAL_MAINTENANCE_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_PASS ')];assert len(maintenance)==1;print(maintenance[0],flush=True)
  verifiers=[l for l in lines if l.startswith('OWNER_ACTUAL_MAINTENANCE_VERIFIER_RESULT 0 ')];assert len(verifiers)==1;print(verifiers[0],flush=True)
  assert lines.count('OWNER_ADAPTED_EXTRA_IMPORT_REFUSED')==2
  print('OWNER_ADAPTED_EXTRA_IMPORT_REFUSED_TWO_ACTUAL_PRODUCTS_PASS',flush=True)
  for line in ('OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 501 504','OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 501 504','OWNER_IDENTITY_NEW_TELEGRAM_REPLAY_NOT_REPEATED','OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL 504 507','OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED 504 507'):
   assert lines.count(line)==1,(line,lines.count(line));print(line,flush=True)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert os.pwrite(fd,b'CLOSED\n',0)==7;os.fsync(fd)
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
  assert g.top_hashes(root,allowed={**expected_new,**extra})=={**expected_new,**extra}
  assert hook.read_bytes()==variants(original)[2] and (boottx/'slot').read_bytes()==original and gate.read_bytes()==b'CLOSED\n'
  # Telegram normal product may update the mutable history; only owner
  # and explicitly preserved unrelated data are compared here.
  assert (root/'memoria_telegram.json').read_bytes()==data['memoria_telegram.json']
  check_data(mutable=True)
  print('OWNER_STEADY_NATIVE_LAST_ROLE_REAP_GATE_RECLOSED_SOURCE_DATA_AND_BACKUPS_PRESERVED_PASS',flush=True)
 finally:
  if witness is not None:witness.__exit__()
  if sup.poll() is None:
   for n in ROLE:
    try:call('down',n)
    except BaseException:pass
   sup.send_signal(signal.SIGHUP)
   try:sup.wait(timeout=12)
   except subprocess.TimeoutExpired:sup.terminate();sup.wait(timeout=8)
  log.close();os.close(fd);os.environ.clear();os.environ.update(initial)
 print('OWNER_STEADY_NATIVE_DISPOSABLE_SUPERVISOR_ENDED',sup.returncode,flush=True)
