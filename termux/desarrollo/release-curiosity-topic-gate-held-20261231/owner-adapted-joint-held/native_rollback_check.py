"""Actual signed SDK35 joint rollback direction with Telegram identity, HELD."""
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
import owner_identity_rollback as rb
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
 data={'.env':b'SYNTHETIC_OWNER_ONLY=not-a-secret\n','recuerdos_luna.json':b'{"synthetic":"conservar"}\n'}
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
 def check_data():
  assert all((root/n).read_bytes()==b and (root/n).stat().st_mode==data_modes[n] for n,b in data.items())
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
   cmd=[str(python),'-I','-S','-B',str(here/'native_rollback_child.py'),str(home),str(prefix),str(runsv),str(python),str(gate),str(fd),rp,mode]
   wire=key+j.canon(asdict(sr))
   r=subprocess.run(cmd,input=wire,env=env,pass_fds=(fd,),capture_output=True,timeout=140)
   if mode in ('rollback-source-crash','rollback-receipt-crash'):
    assert r.returncode==-signal.SIGKILL,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
   else:assert r.returncode==0 and b'OWNER_IDENTITY_JOINT_ROLLBACK_FRESH_TERMINAL_PASS' in r.stdout,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
  fresh('rollback-source-crash');assert gate.read_bytes()==b'CLOSED\n' and not (root/g.JOURNAL).exists() and (root/identity.JOURNAL).is_file() and (root/identity.RECEIPT).is_file()
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE);check_data()
  assert g.top_hashes(root,allowed=old_full)==old_full
  assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').stat().st_ino==inos[n] for n in ROLE)
  for n in g.SEALS:g.same_tree(root/n,seals[n])
  print('OWNER_IDENTITY_JOINT_ROLLBACK_SIGKILL_AFTER_SOURCE_UNLINK_OLD_CODE_WRAPPERS_PASS',flush=True)
  fresh('rollback-receipt-crash');assert gate.read_bytes()==b'CLOSED\n' and not (root/identity.RECEIPT).exists() and (root/identity.JOURNAL).is_file() and (root/identity.TX/'rolled-back-receipt').is_file()
  assert j.sha((root/identity.TX/'rolled-back-receipt').read_bytes())==ip['receipt'] and (root/'memoria_telegram_offset.json').read_text()=='501';check_data()
  print('OWNER_IDENTITY_JOINT_ROLLBACK_SIGKILL_AFTER_RECEIPT_ARCHIVED_PASS',flush=True)
  fresh('resume');assert gate.read_bytes()==b'CLOSED\n' and identity.rolled_back(layout,key,ip) and (root/'memoria_telegram_offset.json').read_text()=='501';check_data()
  assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
  assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').stat().st_ino==inos[n] for n in ROLE)
  assert hook.read_bytes()==variants(original)[2] and (boottx/'slot').read_bytes()==original
  assert g.top_hashes(root,allowed=old_full)==old_full
  with j.joined(root) as token:
   assert rb.restore(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   try:steady.finish(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   except steady.Held as e:assert str(e)=='durable rollback direction'
   else:raise AssertionError('opposite commit after rollback admitted')
   try:rb.prepare(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   except (ValueError,RuntimeError,FileNotFoundError):pass
   else:raise AssertionError('rollback after source release admitted')
  print('OWNER_IDENTITY_JOINT_ROLLBACK_TERMINAL_IDEMPOTENT_OPPOSITE_COMMIT_HELD_PASS',flush=True)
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
 print('OWNER_IDENTITY_ROLLBACK_NATIVE_DISPOSABLE_SUPERVISOR_ENDED',sup.returncode,flush=True)
