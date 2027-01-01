"""Fresh actual joint commit/steady recovery; disposable synthetic fixture."""
import os,signal,sys,json,hashlib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android'
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect
import owner_joint_transaction as j
import owner_steady_commit as s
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
 if mode=='commit-crash':
  assert j.apply(*args)
  assert len(s.prepare(*args))==64
  s.finish(*args,checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('crash not reached')
 elif mode=='identity-crash':
  s.finish(*args,identity_checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('identity crash not reached')
 elif mode=='resume':
  assert s.finish(*args);print('OWNER_STEADY_NATIVE_FRESH_COMMIT_RESUMED',flush=True)
 else:raise AssertionError('mode')
