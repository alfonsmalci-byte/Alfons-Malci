"""Normal maintenance's real ManagedPolicy identity, exact sources, actual paused child."""
import ast,fcntl,hashlib,importlib, json, os, shutil,sys,tempfile
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
stage=here.parent/'p1-voice-composition-held/stage'
comp=here.parent/'p1-voice-composition-held/composed'
old=here.parent/'p1-helper-identity-held'
new=here/'candidate'
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(stage.parent/'source-map.json').read_bytes()
assert sha(raw)=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==m
regraw=(new/'normal_helper_registry_qa.py').read_bytes()
assert sha(regraw)=='e28a4855bdf5b650c45083f2b53ad8183faae68d8694748b73c8329e2e3d6b26'
pin='0c093dda0cd0c234b4eff959f7b6a9974e07402b56b3dd79bd79ab9d48032a3f'
pkg='5649c7a878ab158d755e8df768ffd4c55527c4bfdd9896758e98cf943a936c26'
baseline_entry=(here/'baseline/normal_maintenance_entry_qa.py').read_bytes()
entry=(new/'normal_maintenance_entry_qa.py').read_bytes()
assert sha(baseline_entry)=='acec7d4638fe788aa26873a0a8c47117abd34a4d8de0ae10297ee5b80626edfd'
assert sha(entry)=='a5950b848b435c0f00beef173d239661c71eedd71f46af3009f67571aa927e85'
def entry_admission(raw):
    body=ast.parse(raw).body
    first=next(i for i,n in enumerate(body) if ast.unparse(n) in ("policy = mp.ManagedPolicy.load(root, root / code.TXN / code.POLICY, sys.argv[1], code.PACKAGE_PIN)","assert 'QA_POLICY' in globals()"))
    last=next(i for i,n in enumerate(body) if ast.unparse(n).startswith("tmp = base /"))
    return compile(ast.Module(body=body[first:last],type_ignores=[]),'<actual-entry-policy-fragment>','exec')
with tempfile.TemporaryDirectory(prefix='luna-old-normal-home.') as rootstr,tempfile.TemporaryDirectory(prefix='luna-maintenance-normal-qa.') as basestr:
 root=Path(rootstr);base=Path(basestr);helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root);os.environ['TMPDIR']=str(base);tempfile.tempdir=str(base)
 ns={'__file__':str(helpers/'normal_helper_registry_qa.py'),'__name__':'normal_registry'}
 exec(compile(regraw,ns['__file__'],'exec'),ns)
 for n,h in ns['PINS'].items():
  src=(new if n=='adaptive_managed_workers_qa' else old if n=='managed_audit_launch_qa' else comp)/(n+'.py')
  b=src.read_bytes();assert sha(b)==h
  dest=helpers/src.name;dest.write_bytes(b);dest.chmod(0o600)
 g,mp,stage_helper,op,desc,code,ap,pdf,ocr,wk,au=ns['bind_launchers'](helpers)
 mapraw=(comp/'map.json').read_bytes();assert sha(mapraw)==stage_helper.NEW_PIN_MAP
 (helpers/'map.json').write_bytes(mapraw);(helpers/'map.json').chmod(0o600)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(stage/n).read_bytes();assert sha(b)==h
  for d in (root,active):
   (d/n).write_bytes(b);(d/n).chmod(0o600)
 for n in g.LOCKS:(root/n).touch(mode=0o600)
 (active/'manifest.json').write_bytes(g.json_bytes({'version':'8.0.44','creado':'QA_NORMAL_POLICY','files':m}));(active/'manifest.json').chmod(0o600)
 extra='cerebro_local_luna.py';eb=(comp/'public-extra'/extra).read_bytes();assert sha(eb) in desc.EXTRAS[extra]
 (root/extra).write_bytes(eb);(root/extra).chmod(0o600)
 tx=root/code.TXN;tx.mkdir(mode=0o700);policyfile=tx/code.POLICY
 pd=mp.make_policy(m,{extra:sha(eb)},pkg,None,{n:0o600 for n in [*m,extra]})
 pp=mp.save_policy(policyfile,pd);policy=mp.ManagedPolicy.load(root,policyfile,pp,pkg);assert policy.ready() and ap.verify_managed_policy(policy)
 # Same policy source and authentic identity in the exact entry fragments.
 argv=sys.argv;sys.argv=[str(new/'normal_maintenance_entry_qa.py'),pp,str(base)]
 try:
  e=dict(mp=mp,code=code,ap=ap,root=root,base=base,sys=sys,QA_POLICY=policy)
  exec(entry_admission(baseline_entry),e);assert e['policy'] is not policy
  exec(entry_admission(entry),e);assert e['policy'] is policy
 finally:sys.argv=argv
 cfg={'root':str(root),'policy':str(policyfile),'pin':pp,'package':pkg,'base':str(helpers),'helper':pin,'python':str(Path(sys.executable).resolve()),'parent':os.getpid(),'uid':os.getuid()}
 def rejected(fn):
  try:fn()
  except (wk.Held,g.Held,ValueError):pass
  else:raise AssertionError('policy boundary admitted')
 rejected(lambda:wk.Worker(cfg,parent_policy=policy))
 print('PARENT_POLICY_REAL_MISSING_FINDER_HELD',flush=True)
 with mp.verified_imports(policy) as finder:
  legacy=wk.Worker(cfg);assert legacy.policy is not policy
  rejected(legacy.install)
  rejected(lambda:wk.Worker(cfg,parent_policy=legacy.policy))
  # Even a same object must not be used by two verified finders.
  duplicate=mp.VerifiedFinder(policy);sys.meta_path.insert(0,duplicate)
  try:rejected(lambda:wk.Worker(cfg,parent_policy=policy))
  finally:sys.meta_path.remove(duplicate)
  worker=wk.Worker(cfg,parent_policy=policy);assert worker.policy is policy and worker.p is mp and worker.g is g
  worker.install()
  import luna_curiosidad as cur
  C=cur.Curiosidad(root);assert 'pausadas' in C.agregar('pausa')
  calls=[]
  def gate(event,args):
   if event=='subprocess.Popen':
    exe,argv,cwd,env=args
    assert list(argv[1:5])==['-I','-S','-B','-c'] and argv[5]==wk.BOOTSTRAP and Path(cwd)==root
    assert not any('SECRET' in k or 'TOKEN' in k or 'API_KEY' in k for k in env)
    calls.append(1)
   elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external forbidden')
  sys.addaudithook(gate)
  with policy.open_maintenance() as stream:
   fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   with worker.maintenance_handoff(stream):
    answer=C.ciclo_servicio()
    assert 'aplazada' in answer and not calls,answer
    direct=worker.run('curiosity','','')
    assert direct.returncode==0 and ('pausa' in direct.stdout.lower() or 'local' in direct.stdout.lower()),(direct.returncode,direct.stdout)
   print('NORMAL_POLICY_PAUSED_DECISION_AND_DIRECT_CHILD_PASS',flush=True)
   probe=os.open(root/g.LOCKS[1],os.O_RDONLY)
   try:
    try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:pass
    else:raise AssertionError('maintenance lock no longer held')
   finally:os.close(probe)
  assert len(calls)==1,calls
  assert policy.ready() and (root/extra).read_bytes()==eb and not set(finder.loaded)&set(policy.preserved)
  # Actual pinned wrapper with actual ManagedSystem admission. Directed cycle
  # harness isolates just lock/handoff/cleanup, not a full maintenance run.
  scoped=(here/'normal_maintenance_entry_scoped_qa.py').read_bytes()
  assert sha(scoped)=='8c1b9e3bfdf255e7211dd0e3cba3a861626e1306fe0ca4484f795b834be1f354'
  node=next(x for x in ast.parse(scoped).body if isinstance(x,ast.FunctionDef) and x.name=='bind_normal_cycle')
  scope_ns={}
  exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-entry-scope-fragment>','exec'),scope_ns)
  import automejora_luna as a
  Real=mp.adapted_system(a,policy)
  Bound=scope_ns['bind_normal_cycle'](Real,worker,policy)
  # Genuine maintenance entry on contended lock returns before action.
  real_system=Bound(root,prefix=base/'absent-service-prefix',python=sys.executable)
  with policy.open_maintenance() as busy:
   fcntl.flock(busy.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   result=real_system.ciclo(avisar=False)
   assert 'omitido' in result and worker._maintenance.get() is None and real_system._normal_scope is None,result
  class Directed(Real):
   def ciclo(self,fail=False):
    with self._managed_open_lock() as stream:
     fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
     assert self._managed_cycle_entry(stream)
     assert worker._maintenance.get() is stream
     try:self.ciclo()
     except RuntimeError as err:assert str(err)=='nested maintenance cycle'
     else:raise AssertionError('nested cycle accepted')
     if fail:raise RuntimeError('directed error')
     return 'directed lock and scope'
  DirectedBound=scope_ns['bind_normal_cycle'](Directed,worker,policy)
  directed=DirectedBound(root,prefix=base/'absent-service-prefix',python=sys.executable)
  assert directed.ciclo()=='directed lock and scope'
  assert worker._maintenance.get() is None and directed._normal_scope is None
  try:directed.ciclo(fail=True)
  except RuntimeError as err:assert str(err)=='directed error'
  else:raise AssertionError('exception missing')
  assert worker._maintenance.get() is None and directed._normal_scope is None
  with policy.open_maintenance() as free:fcntl.flock(free.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  assert policy.ready() and (root/extra).read_bytes()==eb
  print('NORMAL_SCOPE_REAL_BUSY_LOCK_ADMISSION_NESTED_FAILURE_CLEANUP_PASS',flush=True)
 print('NORMAL_POLICY_REAL_SHARED_FINDER_ENTRY_CHILD_AND_SEAL_PASS',flush=True)
