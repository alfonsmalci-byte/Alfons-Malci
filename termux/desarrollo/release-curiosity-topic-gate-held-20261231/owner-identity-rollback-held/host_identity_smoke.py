"""Host-only contrast of actual old/new code and identity; no runsv proof."""
import fcntl,hashlib,os,sys,subprocess,tempfile,time
from pathlib import Path
here=Path(__file__).parent.resolve();ws=here.parent
helpers=ws/'p1-date-rollover-held/final-output';sys.path[:0]=[str(here),str(ws/'p1-owner-identity-joint-held'),str(helpers)]
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_stage_qa as a
import adaptive_code_transaction_qa as c
import owner_identity_closure_held as i
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import active_invocations
old=ws/'p1-cumulative-automation/exact43';new=ws/'p1-date-rollover-held/candidate';rawmaps=(helpers/'map.json').read_bytes();delta=(helpers/'delta.literal').read_bytes();oldmap,newmap,_,_=a.maps_and_delta(rawmaps,delta)
def put(p,b):p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(b);p.chmod(0o600)
with tempfile.TemporaryDirectory(prefix='luna-runsv-bank-native-held.',dir=here) as t:
 base=Path(t);root=base/'home/luna';home=root.parent;prefix=base/'usr';release=home/'.luna-release';stage=release/'stage'
 for p in (home,root,prefix,release,stage):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 for n,h in oldmap.items():
  b=(old/n).read_bytes();assert j.sha(b)==h;put(root/n,b)
  for seal in g.SEALS:put(root/seal/n,b)
 for seal in g.SEALS:put(root/seal/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'HOST_ONLY_SAME_BASE','files':oldmap}))
 for n in j.ALL_LOCKS:put(root/n,b'')
 put(root/c.LAB_MARK,c.LAB_MARK_RAW);gate=root/'admission';put(gate,b'CLOSED\n');fd=os.open(gate,os.O_RDWR);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 os.environ['HOME']=str(home);os.environ['PREFIX']=str(prefix);layout=_inspect(home,prefix);python=Path(sys.executable).resolve(strict=True);key=os.urandom(32)
 class HostOnly:
  def check_drained(self):return not any(active_invocations(layout,python).values())
 child=here/'old_owner_normal.py';child.chmod(0o600)
 i.observe_old(layout,python,here,dict(os.environ),gate,fd,HostOnly(),key)
 with j.joined(root) as token:
  def held(*_):j.verify_locks(root,token);j.wx.gate_identity(layout,gate,fd);return True
  r=a.collect_under_lock(token['fd'],oldmap,newmap,{},{});sfd=a.safe_open_dir(stage)
  try:sr=a.build_managed_stage(token['fd'],sfd,r,rawmaps,delta,{},{})
  finally:os.close(sfd)
  seals={n:g.tree_snapshot(root/n,want_version='8.0.43') for n in g.SEALS}
  c.prepare(root,stage,sr,token,expected_seals=seals)
  ip=i.create(layout,key,held);assert set(ip)=={'anchor','plan','receipt'}
  c.apply_code(root,sr,token,held)
  assert i.pending(layout,key,held,apply=True)==ip
  # Deliberately roll back while new receipt is already published; actual source exchange.
  c.rollback(root,sr,token,held)
  c.release(root,sr,token,'old',held,held)
  assert (root/i.JOURNAL).is_file() and (root/i.RECEIPT).is_file() and not (root/g.JOURNAL).exists()
  def killpoint(label):
   if label=='receipt_archived':raise InterruptedError('synthetic host checkpoint')
  try:i.rollback_finish(layout,key,ip,held,killpoint)
  except InterruptedError:pass
  else:raise AssertionError('rollback checkpoint missing')
  assert (root/i.JOURNAL).is_file() and not (root/i.RECEIPT).exists() and (root/i.TX/'rolled-back-receipt').is_file()
  assert i.rollback_finish(layout,key,ip,held) and i.rolled_back(layout,key,ip)
  assert i.rollback_finish(layout,key,ip,held) and i.rolled_back(layout,key,ip)
  assert (root/'memoria_telegram_offset.json').read_text()=='501'
  print('HOST_ACTUAL_OLD_SOURCE_AND_IDENTITY_ROLLBACK_ARCHIVE_RESUME_PASS; NO_RUNSV_OR_NATIVE_PROOF')
 os.close(fd)
