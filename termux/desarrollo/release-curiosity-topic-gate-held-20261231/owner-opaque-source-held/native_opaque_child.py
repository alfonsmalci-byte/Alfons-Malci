"""Actual custody worker; opaque file opens are trapped, no external operations."""
import os,sys,json,signal
from pathlib import Path
here=Path(__file__).parent.resolve();helpers=Path(sys.argv[1]);sys.path[:0]=[str(here),str(helpers)]
import owner_opaque_custody_held as v
import owner_joint_transaction as j
from owner_runtime_layout import _inspect
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
home,prefix,gate=map(Path,sys.argv[2:5]);fd=int(sys.argv[5]);mode=sys.argv[6];layout=_inspect(home,prefix);key=j.read(home/'.luna-release/authority.key',32);kp=j.sha(key)
raw=sys.stdin.buffer.read(131073);assert len(raw)<=131072;cfg=json.loads(raw);old,new,known,prev=(cfg[n] for n in ('old','new','known','prev'))
# A deliberate trap on every opaque file path, including a future managed
# collision. Directory names are distinct and only directory FDs are opened.
collision=cfg['collision']
def deny(event,args):
 if event=='open' and isinstance(args[0],(str,bytes)):
  n=os.path.basename(os.fsdecode(args[0]));assert not (n.startswith('opaque_') and n.endswith(('.py','.sh','.txt','.md')) or (n==collision and mode=='negative-prepare')), 'OPAQUE_OPEN_FORBIDDEN'
 if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden')
sys.addaudithook(deny)
with j.joined(layout.root) as token:
 args=(layout,gate,fd,token,key,kp)
 if mode=='prepare':
  print('OPAQUE_CUSTODY_PREPARED',v.prepare(*args,old,new,known,prev),flush=True)
  doc,states=v.load(*args);print('OPAQUE_COUNTS',json.dumps(v.public_counts(doc),sort_keys=True),flush=True)
 elif mode=='stage':
  import owner_opaque_managed_stage_held as st
  r=st.make(*args,(helpers/'map.json').read_bytes(),(helpers/'delta.literal').read_bytes());assert len(r['managed_new'])==206 and len(r['preserved_known'])==3
  assert r['actual']!=r['source'] and set(n for n in new if r['managed_new'][n]!=new[n])=={'inventario_luna.py','nube_luna.py'}
  print('OPAQUE_KNOWN_STAGE_ACTUAL_206_TWO_LF_PRESERVED_THREE_KNOWN_EXTRAS_OMITTED_PASS',flush=True)
 elif mode=='stage-check':
  import owner_opaque_managed_stage_held as st
  assert len(st.load(*args)['managed_new'])==206;print('OPAQUE_KNOWN_STAGE_REVALIDATED_PASS',flush=True)
 elif mode.startswith('source-'):
  import owner_opaque_source_transaction_held as src
  if mode=='source-prepare':
   print('OPAQUE_SOURCE_PREPARED',src.prepare(*args),flush=True)
  elif mode=='source-crash':
   def killpoint(label):
    if label.startswith('known_source_new:'):os.kill(os.getpid(),signal.SIGKILL)
   src.apply(*args,killpoint);raise AssertionError('not killed')
  elif mode=='source-classify':
   r,c,s,oldseal,newseal=src.inspect(*args);print('OPAQUE_SOURCE_STATES',sum(x=='new' for x in s.values()),sum(x=='old' for x in s.values()),json.dumps(oldseal,sort_keys=True),newseal,flush=True)
  elif mode in ('source-apply','source-rollback'):
   assert (src.apply if mode=='source-apply' else src.rollback)(*args)
   r,c,s,oldseal,newseal=src.inspect(*args);print('OPAQUE_SOURCE_STATES',sum(x=='new' for x in s.values()),sum(x=='old' for x in s.values()),json.dumps(oldseal,sort_keys=True),newseal,flush=True)
  elif mode=='source-inert':
   import owner_opaque_runtime_policy_held as op, adaptive_managed_maintenance_qa as mp, importlib
   policy=op.Policy(*args);assert policy.ready() and len(policy.managed)==206 and len(policy.opaque)==8
   with mp.verified_imports(policy) as finder:
    for name in ('opaque_extra_0','cerebro_local_luna',next(iter(mp.ROLE_VERIFICATION))):
     try:importlib.import_module(name)
     except ImportError as e:assert str(e) in ('preserved module is inert','verification-only module cannot enter runtime')
     else:raise AssertionError('unmanaged module imported')
    try:policy.read_managed(policy.root,'opaque_extra_0.py')
    except op.Held:pass
    else:raise AssertionError('unmanaged byte read')
    import telegram_luna as t,luna_herramientas_v10 as h
    assert t.ROOT==policy.root and h.calcular('17+35*2')=='87' and h.calcular('10*4/2')=='20'
    assert not set(finder.loaded)&set(policy.opaque) and not set(finder.loaded)&set(policy.preserved)
   assert policy.ready();print('OPAQUE_SOURCE_NATIVE_ACTUAL_MANAGED_IMPORT_CALC87_20_UNKNOWN_BLOCKED_PASS',flush=True)
  elif mode=='source-negative':
   try:src.inspect(*args)
   except (src.Held,v.Held,j.Held,j.wx.Held,v.g.Held,OSError,ValueError) as e:print('OPAQUE_NEGATIVE_HELD',type(e).__name__,str(e)[:100],flush=True)
   else:raise AssertionError('negative admitted')
  else:raise AssertionError('source mode')
 elif mode=='negative-prepare':
  try:v.prepare(*args,old,new,known,prev)
  except (v.Held,j.Held,j.wx.Held,v.g.Held,OSError,ValueError) as e:print('OPAQUE_NEGATIVE_HELD',type(e).__name__,str(e)[:100],flush=True)
  else:raise AssertionError('negative admitted')
 elif mode in ('negative-load','classify'):
  if mode=='negative-load':
   try:v.load(*args)
   except (v.Held,j.Held,j.wx.Held,v.g.Held,OSError,ValueError) as e:print('OPAQUE_NEGATIVE_HELD',type(e).__name__,str(e)[:100],flush=True)
   else:raise AssertionError('negative admitted')
  else:
   doc,states=v.load(*args);print('OPAQUE_STATES',json.dumps(states,sort_keys=True),flush=True)
 elif mode=='archive-crash':
  def kill(n):os.kill(os.getpid(),signal.SIGKILL)
  v.transition(*args,'vault',kill);raise AssertionError('not killed')
 elif mode in ('archive','restore'):
  assert v.transition(*args,'vault' if mode=='archive' else 'live');doc,states=v.load(*args)
  print('OPAQUE_STATES',json.dumps(states,sort_keys=True),flush=True)
 else:raise AssertionError('mode')
