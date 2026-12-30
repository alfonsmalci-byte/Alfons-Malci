"""One host path: proven variants + catalog extras, fresh pinned delta,
real old known routes, protected data, both journals, guarded new worker.
No physical or real provider access. Synthetic service wrapper held.
"""
import os,sys,stat,json,tempfile,hashlib,hmac,copy
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
sys.path.insert(0,str(here))
import fixture_helpers as q
import adaptive_actual_descriptor_qa as d
import adaptive_identity_profile_qa as ap
import adaptive_managed_stage_qa as stage
import crash_transition_admission_qa as ta
import key_watcher_admission_qa as kw
import external_key_state_qa as ex
m=q.m; g=q.g; code=q.code
assert len(sys.argv)==6
phase=sys.argv[4];assert phase in ('rollback','commit')
bundle=Path(sys.argv[5]); assert bundle.name.startswith('luna-key-recovery-') and bundle.resolve()==bundle
import recovery_scope_qa as recover
q.KEY=recover.key_read(bundle,sys.stdin.buffer.read(64).decode('ascii'))
r=q.seed()
# Adapt five exact reviewed public LF variants and three exact reviewed extra
# files; no claim that these are the user's full local tree or open opaque code.
actual=dict(q.o)
for n in d.VARIANTS:
 b=(r/n).read_bytes()+b'\n';actual[n]=stage.sha(b)
 assert actual[n] in d.VARIANTS[n]
 q.put(r/n,b);q.put(r/g.SEALS[0]/n,b)
extras={}
for f in (here/'public-extra').iterdir():
 b=f.read_bytes();extras[f.name]=stage.sha(b);assert extras[f.name] in d.EXTRAS[f.name]
 q.put(r/f.name,b);q.put(r/g.SEALS[0]/f.name,b)
q.put(r/g.SEALS[0]/'manifest.json',g.json_bytes({'version':'8.0.43','creado':'QA_PUBLIC_VARIANT_112_PLUS_3','files':{**actual,**extras}}))
q.o={**actual,**extras} # exact fixture runtime receipt for already-known writers
before_seals={n:g.tree_snapshot(r/n) for n in g.SEALS}
closure=q.actual_closure(r,'late' if phase=='rollback' else 'active')
watcher=kw.Watcher(r,'late' if phase=='rollback' else 'sleep',actual['gestor_keys_luna.py'])
try:
 assert closure.verify() and m.code_map(r)==q.o
 before=m.snapshot(r)
 witness=json.loads((r/'old-closure-receipt.json').read_bytes())
 assert witness['empty'] and witness['closed'] and witness['cursor']==before['cursor']==501
 for f in ('owner','history','cursor'):assert witness[f+'_sha256']==before['files'][{'owner':m.OWNER,'history':m.HISTORY,'cursor':m.CURSOR}[f]]
 # The historical watcher can be active even after all root locks and
 # the other three routes are finished. Refuse before any data copy/code.
 with q.joined(r) as (_,check):
  check()
  try:watcher.verify_closed()
  except ex.Held:pass
  else:raise AssertionError('pre-admitted watcher missed')
  assert not (r/m.JOURNAL).exists() and not (r/g.JOURNAL).exists()
  print('FOUR_ROOT_LOCKS_HELD_EXACT_WATCHER_PREVENTS_TRANSITION',watcher.mode,flush=True)
 watcher.drain()
 def closed():return closure.verify() and watcher.verify_closed()
 env=q.lab_child_env(r);a=ta.TransitionAdmission(r,here,closed,env,Path(env['PREFIX'])/'bin/sh',q.KEY)
 with q.joined(r) as (token,lock_verify):
  expected_private=None; scope_anchor=None
  def base_verify():lock_verify();return a.verify()
  def verify():
   assert base_verify()
   if expected_private is not None:
    assert ex.snapshot(watcher.home,base_verify)==expected_private
    doc,docmode,_=g.read_at(scope_fd,'scope.json',8192)
    mac,macmode,_=g.read_at(scope_fd,'scope.tag',32)
    assert docmode==macmode==0o600 and doc==scope_anchor and hmac.compare_digest(mac,hmac.digest(q.KEY,doc,'sha256'))
   return True
  with tempfile.TemporaryDirectory(prefix='luna-adaptive-stage-qa.') as td:
   tmp=Path(td)
   for n in ('stage','home','tmp'):(tmp/n).mkdir(mode=0o700)
   # This stage validates actual code and seals on native x86_64.
   # It does NOT fabricate an ARM/OCR runtime descriptor.
   rawmaps=(here/'map.json').read_bytes();delta=(here/'delta.literal').read_bytes()
   rid,lids=d.context(r,tmp/'stage',token)
   old,new,_,_=stage.maps_and_delta(rawmaps,delta)
   rootfd=token['fd'];selected=d.select_extras(rootfd,old,new)
   base=stage.collect_under_lock(rootfd,old,new,d.VARIANTS,selected)
   old_seals,listed=d.seals_and_live(rootfd,old,new,base)
   sfd=stage.safe_open_dir(tmp/'stage')
   try:sr=stage.build_managed_stage(rootfd,sfd,base,rawmaps,delta,d.VARIANTS,selected)
   finally:os.close(sfd)
   d.shadow_guard(rootfd,old,new)
   stage.verify_receipt(rootfd,base,old,new,d.VARIANTS,selected)
   assert d.seals_and_live(rootfd,old,new,base)==(old_seals,listed) and d.context(r,tmp/'stage',token)==(rid,lids)
   d.stage_exact(tmp/'stage',sr)
   profile={'schema':1,'package':stage.DELTA_PIN,'managed_old':dict(sr.managed_old),'managed_new':dict(sr.managed_new),'preserved_top':dict(sr.preserved_top),'old_seals':old_seals}
   pin=ap.pin(profile)
   assert dict(sr.managed_old)==actual and dict(sr.preserved_top)==extras and old_seals==before_seals
   assert {n for n in q.n if dict(sr.managed_new)[n]!=q.n[n]}=={'inventario_luna.py','nube_luna.py'}
   print('NATIVE_ADAPTED_STAGE_EXACT_FIVE_VARIANTS_THREE_EXTRAS_OCR_ARM_HELD',flush=True)
   # No fixture data or profile leaves this private host.
   raw=m.canon({'schema':2,'snapshot':before,'bot':42,'closed':True,'empty_cursor':501,'old_pin':m.OLD_PIN,'new_pin':m.NEW_PIN,'new_map_pin':m.NEW_MAP_PIN,'old_map_pin':m.OLD_MAP_PIN,'code_mode':'adapted','adaptation_pin':pin})
   tag=hmac.digest(q.KEY,raw,'sha256')
   backup,restored,data_tag,data=q.protected_backup(r,verify)
   # Two known external names only, exact role and adaptation pins; no
   # directory walk or real owner bytes. Retain authenticated local copy.
   extbackup=Path(tempfile.mkdtemp(prefix='luna-key-copy-'))
   extrestore=Path(tempfile.mkdtemp(prefix='luna-key-home-'))
   (extrestore/'.config/luna').mkdir(parents=True,mode=0o700)
   extdir=extrestore/'.config/luna'
   exraw,extag,extdata=ex.backup(watcher.home,extbackup,base_verify,q.KEY,pin,watcher.pin)
   expected_private=ex.snapshot(watcher.home,base_verify)
   scope_dir=Path(tempfile.mkdtemp(prefix='luna-key-scope-'))
   scope_fd=os.open(scope_dir,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
   scope_anchor=m.canon({'schema':1,'adaptation':pin,'identity_anchor_sha':m.sha(raw),'role':watcher.pin,'external_manifest_sha':m.sha(exraw),'external_tag':extag.hex()})
   g.write_private_new(scope_fd,'scope.json',scope_anchor,0o600)
   g.write_private_new(scope_fd,'scope.tag',hmac.digest(q.KEY,scope_anchor,'sha256'),0o600)
   assert set(extdata)==({'estado_keys.json'} if phase=='rollback' else {'estado_keys.json','cuenta.json'})
   assert ex.restore(extbackup,extdir,exraw,extag,q.KEY,pin,watcher.pin)==extdata
   assert ex.snapshot(extrestore,base_verify)[1]==extdata
   # Refuse wrong role, tag, or authenticated but unknown names before write.
   empty=Path(tempfile.mkdtemp(prefix='luna-key-restore-empty-'))
   for role,external_test_tag in (('0'*64,extag),(watcher.pin,b'X'*32)):
    try:ex.restore(extbackup,empty,exraw,external_test_tag,q.KEY,pin,role)
    except ex.Held:pass
    else:raise AssertionError('wrong external receipt accepted')
    assert not list(empty.iterdir())
   assert verify()
   print('AUTHENTICATED_EXTERNAL_STATE_COPY_RESTORE_EXACT_OPTIONAL_EMAIL',phase,flush=True)
   m.begin(r,raw,tag,q.KEY,verify,profile=profile)
   code.prepare(r,tmp/'stage',sr,token,expected_seals=old_seals)
   plan=code.read_plan(r/code.TXN)
   a.stage(plan['policy_pin'])
   a.held_attempt('adapted_entry_before_code')
   code.apply_code(r,sr,token,verify)
   m.apply(r,raw,tag,q.KEY,verify,profile=profile)
   assert q.data_read(r,verify)==data and m.snapshot(r)==before
   a.held_attempt('adapted_entry_both_journals')
   assert watcher.verify_closed()
   code_receipt=recover.read_private(r/g.JOURNAL,g.MAX_MANIFEST)
   recover.put(bundle/'code-receipt.json',code_receipt)
   checkpoint={'schema':1,'pid':os.getpid(),'phase':phase,'root':str(r),'admission':str(a.base),
      'profile':profile,'identity':raw.decode('ascii'),'identity_tag':tag.hex(),
      'code_receipt_sha':m.sha(code_receipt),'plan_sha':m.sha(recover.read_private(r/code.TXN/code.PLAN,g.MAX_MANIFEST)),
      'data_backup':str(backup),'data_tag':data_tag.hex(),'data_map_sha':m.sha(q.manifest(data)),
      'watcher_home':str(watcher.home),'watcher_role':str(watcher.receipt_dir),'role_pin':watcher.pin,
      'role_observed':{'pidfd_exit':watcher.exited(),'parent_reap':watcher.proc.returncode},
      'external_backup':str(extbackup),'scope_dir':str(scope_dir),'scope_pin':m.sha(scope_anchor)}
   recover.store(bundle/'controller.json',checkpoint,q.KEY)
   if phase=='commit':
    code.release(r,sr,token,'new',lambda *_:verify(),lambda _:verify())
    assert not (r/g.JOURNAL).exists() and (r/m.JOURNAL).exists()
   else:assert (r/g.JOURNAL).exists() and (r/m.JOURNAL).exists()
   a.held_attempt('adapted_controller_before_death')
   assert verify()
   print('ADAPTED_CONTROLLER_READY_FOR_KILL',phase,flush=True)
   import time
   time.sleep(120)
   raise AssertionError('controller should have been killed')
finally:
 watcher.cleanup();closure.cleanup()
