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
import boot_guard_exchange as bg
from owner_boot_guard import variants
import adaptive_managed_stage_qa as a
import adaptive_code_transaction_qa as c
import adaptive_lifecycle_seal_qa as g
lab=here.parent;runtime=lab/'runtime';app=Path('/data/data/com.termux/files/usr');python=Path(sys.executable).resolve(strict=True)
assert python.parent==runtime/'bin' and os.getuid()>=10000
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
old=lab/'exact43';old42=lab/'old42.tgz';rawmaps=(here/'map.json').read_bytes();delta=(here/'delta.literal').read_bytes();oldmap,newmap,_,_=a.maps_and_delta(rawmaps,delta)
assert len(oldmap)==112 and len(newmap)==206 and j.sha(g.json_bytes(newmap))==j.wx.SOURCE
assert j.sha(old42.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
runsvdir=runtime/'bin/runsvdir';runsv=runtime/'bin/runsv';sv=runtime/'bin/sv';original=(here/'boot-original.sh').read_bytes()
initial=dict(os.environ)
def put(p,b):
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=lab) as t:
 base=Path(t);home=base/'home';prefix=base/'usr';root=home/'luna';services=prefix/'var/service';release=home/'.luna-release';stage=release/'stage'
 for p in (home,root,prefix,prefix/'bin',services,release,stage):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 (prefix/'bin/sh').symlink_to(app/'bin/sh');(prefix/'bin/python').symlink_to(python)
 launch=release/'launcher.py';put(launch,b'raise SystemExit(73)\n');pin=j.sha(launch.read_bytes())
 for n,h in oldmap.items():
  b=(old/n).read_bytes();assert j.sha(b)==h;put(root/n,b);put(root/g.SEALS[0]/n,b)
 put(root/g.SEALS[0]/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'QA_JOINT_PUBLIC112','files':oldmap}))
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
 witness=None;key=os.urandom(32);kp=j.sha(key);rp=j.sha(b'held-native-joint-release')
 try:
  hook,bootbackup,boottx=bg.paths(layout);hook.parent.mkdir(mode=0o700,parents=True);hook.write_bytes(original);hook.chmod(0o700);bootold=hook.stat().st_ino
  assert bg.protect(layout,original,gate,fd,key,kp,rp,owner_confirmed=True)=='guarded-v2'
  assert (boottx/'slot').stat().st_ino==bootold and (bootbackup/'original.sh').read_bytes()==original
  assert j.boot_proof(layout,runsv,gate,fd,original,key,kp,rp)
  witness=wait(observe);assert not witness.children and witness.check_drained()
  with j.joined(root) as token:
   base_receipt=a.collect_under_lock(token['fd'],oldmap,newmap,{},{});sfd=a.safe_open_dir(stage)
   try:sr=a.build_managed_stage(token['fd'],sfd,base_receipt,rawmaps,delta,{},{})
   finally:os.close(sfd)
   assert dict(sr.managed_new)==newmap
   seals={n:g.tree_snapshot(root/n,want_version='8.0.43' if n==g.SEALS[0] else None) for n in g.SEALS}
   p=j.prepare(witness,stage,sr,token,original,key,kp,rp,seals);assert len(p)==64
  witness.__exit__();witness=None;check_data()
  print('OWNER_JOINT_NATIVE_EXACT_SOURCE_AND_FOUR_WRAPPER_JOURNALS_DURABLE_PASS',flush=True)
  def fresh(mode):
   cmd=[str(python),'-I','-S','-B',str(here/'native_joint_child.py'),str(home),str(prefix),str(runsv),str(python),str(gate),str(fd),rp,mode]
   wire=key+j.canon(asdict(sr))
   r=subprocess.run(cmd,input=wire,env=env,pass_fds=(fd,),capture_output=True,timeout=120)
   if mode=='crash':assert r.returncode==-signal.SIGKILL,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
   else:assert r.returncode==0 and b'OWNER_JOINT_NATIVE_FRESH_PROCESS_FULL_ROLLBACK' in r.stdout,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
  fresh('crash')
  with j.joined(root) as token:
   doc,tx,r,ns,states=j.load(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   assert j.source_phase(root,r,ns,token,'new') and list(states.values()).count('new')==1 and list(states.values()).count('old')==3
   assert all(status(layout,n)==0 and marker(layout,n) for n in ROLE)
  check_data()
  print('OWNER_JOINT_NATIVE_SIGKILL_NEW_206_SOURCE_MIXED_1_3_WRAPPERS_RECOGNIZED_PASS',flush=True)
  # Joint HMAC and source plan must both be valid before recovery.
  with j.joined(root) as token:
   checkargs=(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   def held(fn,label):
    try:fn()
    except (ValueError,RuntimeError,OSError):print(label,flush=True)
    else:raise AssertionError(label+' accepted')
   tag=release/'joint-held.tag';saved=tag.read_bytes();tag.write_bytes(bytes([saved[0]^1])+saved[1:]);held(lambda:j.load(*checkargs),'OWNER_JOINT_NATIVE_BAD_HMAC_HELD');tag.write_bytes(saved)
   plan=root/c.TXN/c.PLAN;sp=plan.read_bytes();plan.write_bytes(sp+b' ');held(lambda:j.load(*checkargs),'OWNER_JOINT_NATIVE_SOURCE_PLAN_TAMPER_HELD');plan.write_bytes(sp)
   assert list(j.load(*checkargs)[4].values()).count('new')==1
  fresh('rollback')
  with j.joined(root) as token:
   doc,tx,r,ns,states=j.load(layout,runsv,python,gate,fd,sr,token,original,key,kp,rp)
   assert j.source_phase(root,r,ns,token,'old') and set(states.values())=={'old'}
   for n,v in seals.items():g.same_tree(root/n,v)
   assert all((services/n/'run').read_bytes()==raw[n] and (services/n/'run').stat().st_ino==inos[n] and marker(layout,n) for n in ROLE)
   assert {n:j.sha((root/n).read_bytes()) for n in oldmap}==oldmap
   assert set(p.name for p in root.glob('*.py'))==set(oldmap)
   before=gate.read_bytes()
   try:j.load(layout,runsv,python,gate,fd,sr,token,original,key,kp,'0'*64)
   except (ValueError,RuntimeError):print('OWNER_JOINT_NATIVE_WRONG_RELEASE_HELD',flush=True)
   else:raise AssertionError('wrong release accepted')
  assert before==b'CLOSED\n' and hook.read_bytes()==variants(original)[2] and (boottx/'slot').read_bytes()==original;check_data()
  print('OWNER_JOINT_NATIVE_FRESH_RECOVERY_112_OLD_TWO_SEALS_FOUR_WRAPPERS_DATA_INTACT_PASS',flush=True)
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
 print('OWNER_JOINT_NATIVE_DISPOSABLE_SUPERVISOR_ENDED',sup.returncode,flush=True)
