"""Fresh actual owner-layout joint transaction, opaque opens trapped."""
import os,sys,signal,hashlib,json
from pathlib import Path
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
from owner_runsv_proof_held import Observation
import owner_opaque_joint_held as oj
import owner_opaque_steady_held as steady
import owner_queue_bounded_held as bt
import owner_queue_observe_held as queue
import owner_opaque_source_transaction_held as src
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=='android'
home,prefix,runsv,python,gate=map(Path,sys.argv[1:6]);fd=int(sys.argv[6]);releasepin,mode,pin,tlspin=sys.argv[7:11];layout=_inspect(home,prefix);key=j.read(home/'.luna-release/authority.key',32);kp=j.sha(key);original=(here/'boot-original.sh').read_bytes()
work=home/'.luna-release/queue-tls-work';raw=j.read(work/'authority.json',4096);assert j.sha(raw)==tlspin
authority=json.loads(raw);assert j.canon(authority)==raw and set(authority)=={'helper','ca'}
def factory(token):
 assert queue.token_id(token)==71
 return bt.BoundedTransport(token,work/'cert.pem',authority['ca'],work/'loopback-only.py',authority['helper'],work,python)
def deny(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  n=os.path.basename(os.fsdecode(args[0]));assert not (n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md'))),'OPAQUE_OPEN_FORBIDDEN'
 if event=='subprocess.Popen':
  exe,argv,cwd,env=args
  assert mode in ('prepare','nonempty-prepare') and str(cwd)==str(work) and len(argv)==11 and list(argv[:6])==[str(python),'-I','-S','-B','-c',bt.BOOTSTRAP]
  assert argv[8:10]==[authority['helper'],authority['ca']] and argv[10] in bt.ALLOWED and env=={'HOME':str(work),'TMPDIR':str(work),'PATH':'/system/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
 elif event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden')
sys.addaudithook(deny)
with j.joined(layout.root) as token:
 args=(layout,runsv,python,gate,fd,token,original,key,kp,releasepin)
 if mode in ('prepare','negative-prepare','nonempty-prepare'):
  with Observation(layout,runsv,python,pin,gate_path=gate,gate_fd=fd) as witness:
   assert not witness.children and witness.check_drained()
   if mode=='negative-prepare':
    import owner_opaque_process_scope_held as procs
    try:oj.prepare(witness,home/'.luna-release/known-stage',token,original,key,kp,releasepin,consent=lambda:True,transport_factory=factory)
    except procs.Held as e:assert str(e)=='unadmitted process references Luna root or opaque source';print('OPAQUE_JOINT_NATIVE_REAL_UNADMITTED_PROCESS_REFUSED_BEFORE_MUTATION',flush=True)
    else:raise AssertionError('unadmitted process accepted')
   elif mode=='nonempty-prepare':
    try:oj.prepare(witness,home/'.luna-release/known-stage',token,original,key,kp,releasepin,consent=lambda:True,transport_factory=factory)
    except queue.Held as e:assert str(e)=='queue not empty; no confirmation sent'
    else:raise AssertionError('nonempty queue admitted')
    assert not (layout.root/src.MARK).exists() and not (layout.root/'estado_entrega_telegram.json').exists()
    assert src.prepared_without_marker(layout,gate,fd,token,key,kp)
    print('DYNAMIC_OUTER_NONEMPTY_QUEUE_HELD_BEFORE_SOURCE_MARKER_PASS',flush=True)
   else:
    p=oj.prepare(witness,home/'.luna-release/known-stage',token,original,key,kp,releasepin,consent=lambda:True,transport_factory=factory);assert len(p)==64
    print('OPAQUE_JOINT_NATIVE_DURABLE_PREPARE_ACTUAL_RUNSV_PASS',flush=True)
 elif mode=='commit-crash':
  assert oj.apply(*args) and len(steady.prepare(*args))==64
  steady.finish(*args,checkpoint=lambda:os.kill(os.getpid(),signal.SIGKILL));raise AssertionError('not killed')
 elif mode=='resume':
  assert steady.finish(*args);print('OPAQUE_JOINT_NATIVE_FRESH_SOURCE_RELEASE_RESUME_PASS',flush=True)
 else:raise AssertionError('mode')
