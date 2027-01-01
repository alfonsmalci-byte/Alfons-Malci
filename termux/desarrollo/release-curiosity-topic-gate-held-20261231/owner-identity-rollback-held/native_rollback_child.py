"""Fresh actual joint commit/steady recovery; disposable synthetic fixture."""
import os,signal,sys,json,hashlib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android'
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
import owner_joint_transaction as j
import owner_steady_commit as s
import owner_identity_rollback as rb
from adaptive_managed_stage_qa import StageReceipt
assert len(sys.argv)==9
home,prefix,runsv,python,gate=map(Path,sys.argv[1:6]);fd=int(sys.argv[6]);releasepin,mode=sys.argv[7:9]
assert home.parent.name.startswith('luna-runsv-bank-native-held.')
payload=sys.stdin.buffer.read(262145);assert 33<len(payload)<=262144
key=payload[:32];d=json.loads(payload[32:])
assert set(d)=={'managed_old','managed_new','preserved_top','full_old','full_new','changed_names','staged_digest'}
sr=StageReceipt(*(tuple(tuple(x) for x in d[n]) for n in ('managed_old','managed_new','preserved_top','full_old','full_new')),tuple(d['changed_names']),d['staged_digest'])
layout=_inspect(home,prefix);original=(here/'boot-original.sh').read_bytes();kp=hashlib.sha256(key).hexdigest()
with j.joined(layout.root) as token:
 args=(layout,runsv,python,gate,fd,sr,token,original,key,kp,releasepin)
 if mode=='rollback-source-crash':
  assert j.apply(*args)
  assert len(s.prepare(*args))==64
  assert len(rb.prepare(*args))==64
  try:s.finish(*args)
  except s.Held as e:assert str(e)=='durable rollback direction'
  else:raise AssertionError('opposite commit admitted')
  rb.restore(*args,after_source=lambda:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('source crash not reached')
 elif mode=='rollback-receipt-crash':
  def checkpoint(label):
   if label=='receipt_archived':os.kill(os.getpid(),signal.SIGKILL)
  rb.restore(*args,identity_checkpoint=checkpoint);raise AssertionError('receipt crash not reached')
 elif mode=='resume':
  assert rb.restore(*args);print('OWNER_IDENTITY_JOINT_ROLLBACK_FRESH_TERMINAL_PASS',flush=True)
 else:raise AssertionError('mode')
