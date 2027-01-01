"""Host-only contrast of actual old/new code and identity; no runsv proof."""
import fcntl,hashlib,os,sys,subprocess,tempfile,time
from pathlib import Path
here=Path(__file__).parent.resolve();ws=here.parent
helpers=ws/'p1-date-rollover-held/final-output';sys.path[:0]=[str(here),str(helpers)]
import adaptive_lifecycle_seal_qa as g
import adaptive_actual_descriptor_qa as d
import adaptive_managed_stage_qa as a
import adaptive_code_transaction_qa as c
import owner_identity_closure_held as i
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import active_invocations
old=ws/'p1-cumulative-automation/exact43';new=ws/'p1-date-rollover-held/candidate';rawmaps=(helpers/'map.json').read_bytes();delta=(helpers/'delta.literal').read_bytes();oldmap,newmap,base_hash,delta_map=a.maps_and_delta(rawmaps,delta)
def put(p,b):p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=here) as t:
 base=Path(t);root=base/'home/luna';home=root.parent;prefix=base/'usr';release=home/'.luna-release';stage=release/'stage';authority=release/'authority-stage'
 for p in (home,root,prefix,release,stage,authority):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 old_bytes={n:(old/n).read_bytes() for n in oldmap};assert {n:j.sha(b) for n,b in old_bytes.items()}==oldmap
 canonical=a.apply_delta_canonical(old_bytes,oldmap,newmap,base_hash,delta_map);assert {n:j.sha(b) for n,b in canonical.items()}==newmap
 for n,b in canonical.items():put(authority/n,b)
 accepted=d.VARIANTS;extra={};extra_path=ws/'p1-cumulative-automation/luna-termux-official/composed/public-extra'
 for n,b in old_bytes.items():
  if n in accepted:b+=b'\n';assert j.sha(b) in accepted[n]
  put(root/n,b)
  for seal in g.SEALS:put(root/seal/n,b)
 for n in ('cerebro_local_luna.py','desplegar_luna_oracle.sh','instalar_servicio_termux.sh'):
  b=(extra_path/n).read_bytes();assert j.sha(b) in d.EXTRAS[n];extra[n]=j.sha(b);put(root/n,b)
  for seal in g.SEALS:put(root/seal/n,b)
 old_actual={n:j.sha((root/n).read_bytes()) for n in oldmap};full={**old_actual,**extra}
 for seal in g.SEALS:put(root/seal/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'HOST_ONLY_ADAPTED','files':full}))
 for n in j.ALL_LOCKS:put(root/n,b'')
 put(root/c.LAB_MARK,c.LAB_MARK_RAW);put(root/'.env',b'SYNTHETIC_OWNER_ONLY=not-a-secret\n');gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix);python=Path(sys.executable).resolve(strict=True);key=os.urandom(32)
 class HostOnly:
  def check_drained(self):return not any(active_invocations(layout,python).values())
 child=here/'old_owner_normal.py';child.chmod(0o600)
 i.observe_old(layout,python,here,dict(os.environ),gate,fd,HostOnly(),key,old_map=j.sha(g.json_bytes(full)))
 with j.joined(root) as token:
  def held(*_):j.verify_locks(root,token);j.wx.gate_identity(layout,gate,fd);return True
  r=a.collect_under_lock(token['fd'],oldmap,newmap,accepted,extra);sfd=a.safe_open_dir(stage)
  try:sr=a.build_managed_stage(token['fd'],sfd,r,rawmaps,delta,accepted,extra)
  finally:os.close(sfd)
  seals={n:g.tree_snapshot(root/n,want_version='8.0.43') for n in g.SEALS}
  profile=j.make_profile(sr,seals);assert j.check_descriptor(sr,seals,profile)==j.sha(g.json_bytes(dict(sr.managed_new)))
  j.wx.put(j.profile_path(layout),j.canon(profile),0o600);assert j.load_profile(layout,j.ap.pin(profile))==profile
  c.prepare(root,stage,sr,token,expected_seals=seals)
  ip=i.create(layout,key,held,profile);assert set(ip)=={'anchor','plan','receipt'}
  c.apply_code(root,sr,token,held)
  assert i.pending(layout,key,held,apply=True)==ip
  c.release(root,sr,token,'new',held,held)
  assert (root/i.JOURNAL).is_file() and (root/i.RECEIPT).is_file() and not (root/g.JOURNAL).exists()
  assert i.finish(layout,key,ip,held)
  assert i.historical(layout,key,ip)
  assert j.ap.verify_phase(root,profile,'commit')
  print('HOST_ACTUAL_ADAPTED_IDENTITY_AFTER_SOURCE_RELEASE_PASS; NO_RUNSV_OR_NATIVE_PROOF')
 # Fresh product process after original and identity transaction exited.
 put(release/'qa-message-date',str(int(time.time())).encode());put(release/'qa-telegram-release',b'RELEASE\n');fcntl.flock(fd,fcntl.LOCK_UN)
 cmd="""import sys,os,hashlib
from pathlib import Path
sys.path[:0]=sys.argv[1:3]
import adaptive_managed_maintenance_qa as mp
import adaptive_code_transaction_qa as c
import owner_telegram_fixture as t
from owner_runtime_layout import _inspect
root=Path.home()/'luna';plan=c.read_plan(root/c.TXN);pol=mp.ManagedPolicy.load(root,root/c.TXN/c.POLICY,plan['policy_pin'],c.PACKAGE_PIN)
def check():return pol.ready()
t.run(pol,check,root.parent/'.luna-release')
"""
 for start in (501,504):
  r=subprocess.run([str(python),'-I','-S','-B','-c',cmd,str(here),str(helpers)],env=dict(os.environ),cwd=root,capture_output=True,timeout=60)
  assert r.returncode==0,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
  assert (root/'memoria_telegram_offset.json').read_text()==str(start+3) and i.historical(layout,key,ip)
  print(r.stdout.decode()[-1500:])
 cmd=cmd.replace('import owner_telegram_fixture as t','import owner_channel_keys_fixture as t').replace("t.run(pol,check,root.parent/'.luna-release')","t.run(pol,check,root.parent/'.luna-release',sys.argv[3])")
 for role in ('channel','keys'):
  put(release/('qa-'+role+'-release'),b'RELEASE\n')
  r=subprocess.run([str(python),'-I','-S','-B','-c',cmd,str(here),str(helpers),role],env=dict(os.environ),cwd=root,capture_output=True,timeout=60)
  assert r.returncode==0,(r.returncode,r.stdout[-2000:],r.stderr[-4000:])
  print(r.stdout.decode()[-1500:])
 os.close(fd)
