"""Fresh actual owner-layout joint transaction, opaque opens trapped."""
import os,sys,signal,hashlib
from pathlib import Path
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import Observation
import owner_opaque_joint_held as oj
import owner_opaque_steady_held as steady
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android'
home,prefix,runsv,python,gate=map(Path,sys.argv[1:6]);fd=int(sys.argv[6]);releasepin,mode,pin=sys.argv[7:10];layout=_inspect(home,prefix);key=j.read(home/'.luna-release/authority.key',32);kp=j.sha(key);original=(here/'boot-original.sh').read_bytes()
def deny(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  n=os.path.basename(os.fsdecode(args[0]));assert not (n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md'))),'OPAQUE_OPEN_FORBIDDEN'
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden')
sys.addaudithook(deny)
with j.joined(layout.root) as token:
 args=(layout,runsv,python,gate,fd,token,original,key,kp,releasepin)
 if mode in ('prepare','negative-prepare'):
  with Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=fd) as witness:
   assert not witness.children and witness.check_drained()
   if mode=='negative-prepare':
    import owner_opaque_process_scope_held as procs
    try:oj.prepare(witness,home/'.luna-release/known-stage',token,original,key,kp,releasepin)
    except procs.Held as e:assert str(e)=='unadmitted process references Luna root or opaque source';print('OPAQUE_JOINT_NATIVE_REAL_UNADMITTED_PROCESS_REFUSED_BEFORE_MUTATION',flush=True)
    else:raise AssertionError('unadmitted process accepted')
   else:
    p=oj.prepare(witness,home/'.luna-release/known-stage',token,original,key,kp,releasepin);assert len(p)==64
    print('OPAQUE_JOINT_NATIVE_DURABLE_PREPARE_ACTUAL_RUNSV_PASS',flush=True)
 elif mode=='commit-crash':
  assert oj.apply(*args) and len(steady.prepare(*args))==64
  steady.finish(*args,checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('not killed')
 elif mode=='resume':
  assert steady.finish(*args);print('OPAQUE_JOINT_NATIVE_FRESH_SOURCE_RELEASE_RESUME_PASS',flush=True)
 else:raise AssertionError('mode')
