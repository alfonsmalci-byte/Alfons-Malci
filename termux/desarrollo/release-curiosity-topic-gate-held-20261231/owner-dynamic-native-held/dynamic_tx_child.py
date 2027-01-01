"""Fresh transaction child for actual synthetic commit/rollback SIGKILL."""
import os,sys,signal,json
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
helpers,custody,bounded,home,prefix,gate=map(Path,sys.argv[1:7]);fd=int(sys.argv[7]);mode=sys.argv[8];releasepin=sys.argv[9];pin=json.loads(sys.argv[10])
sys.path[:0]=[str(here),str(custody),str(bounded),str(helpers)]
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
import owner_live_identity_transaction_held as t
layout=_inspect(home,prefix);key=j.read(home/'.luna-release/authority.key',32);kp=j.sha(key)
def no_opaque(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  n=os.path.basename(os.fsdecode(args[0]));assert not (n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md'))),'opaque open'
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation in fresh state child')
sys.addaudithook(no_opaque)
with j.joined(layout.root) as token:
 a=(layout,gate,fd,token,key,kp)
 if mode=='apply-crash':
  t.apply(*a,releasepin=releasepin,checkpoint=lambda _:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('not killed')
 elif mode=='finish-crash':
  t.finish(*a,phase='new',releasepin=releasepin,pin=pin,checkpoint=lambda _:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('not killed')
 elif mode=='rollback-crash':
  def kill(label):
   if label=='dynamic_identity_receipt_archived':os.kill(os.getpid(),signal.SIGKILL)
  t.finish(*a,phase='old',releasepin=releasepin,pin=pin,checkpoint=kill);raise AssertionError('not killed')
 elif mode in ('finish-new','finish-old'):
  assert t.finish(*a,phase=mode.split('-')[1],releasepin=releasepin,pin=pin)
  print('DYNAMIC_IDENTITY_TERMINAL',mode,flush=True)
 else:raise AssertionError('mode')
