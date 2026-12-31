"""QA only: reproduce verification import in a synthetic exact product tree."""
import ast,hashlib,importlib,importlib.util,json,os,pathlib,subprocess,sys,tempfile,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==5 and sys.argv[1] in ('baseline','candidate')
mode,stage_arg,comp_arg,role_arg=sys.argv[1:]
stage,comp,role=map(lambda x:Path(x).resolve(strict=True),(stage_arg,comp_arg,role_arg))
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(stage.parent/'source-map.json').read_bytes()
assert sha(raw)=='ab07e3c7a1c571ae509c842cb17411b29d03a301d0414c54bd4c445ec6ce05d5'
m=json.loads(raw);assert {p.name:sha(p.read_bytes()) for p in stage.glob('*.py')}==m
ledger=(role/'role-ledger.json').read_bytes()
assert sha(ledger)=='925d328f818cd5131eed8e057bf421477b864ea7ae9c173c4cabb4c3703ab3d9'
roles=json.loads(ledger)['roles'];assert {n:v['sha256'] for n,v in roles.items()}==m
assert sum(v['role']=='verification-only' for v in roles.values())==129
sys.path.insert(0,str(comp))
import adaptive_lifecycle_seal_qa as g
adapter=(comp if mode=='baseline' else role)/'adaptive_managed_maintenance_qa.py'
expected={'baseline':'78df57017b477f766625fbe8d9c92ff376e4fa90b018b9ffe4bb25ccf2a38ad7','candidate':'cf492ef10c2697db73f1a3389412c52b944fb213aa7b35054ce18e0d3d0137c4'}[mode]
assert sha(adapter.read_bytes())==expected
spec=importlib.util.spec_from_file_location('adapter',adapter);mp=importlib.util.module_from_spec(spec);spec.loader.exec_module(mp)
if mode=='candidate':assert mp.ROLE_LEDGER_SHA==sha(ledger)
with tempfile.TemporaryDirectory(prefix='luna-role-guard-fixture-') as name:
 base=Path(name);root=base/'root';root.mkdir(mode=0o700);os.environ['HOME']=str(base);os.environ['TMPDIR']=str(base);tempfile.tempdir=str(base)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(stage/n).read_bytes();assert sha(b)==h
  for d in (root,active):
   (d/n).write_bytes(b);(d/n).chmod(0o600)
 manifest=g.json_bytes({'version':'8.0.44','creado':'QA_ROLE_FIXTURE','files':m});(active/'manifest.json').write_bytes(manifest);(active/'manifest.json').chmod(0o600)
 # Synthetic extra is not an authorized product module; no content is executed.
 extra='test_preserved_probe.py';eb=b'raise AssertionError("preserved probe executed")\n'
 (root/extra).write_bytes(eb);(root/extra).chmod(0o600)
 pkg='44282c6ece3558be421843193d114b18f9b16089845e90ccaaae36ba22653080'
 policydata=mp.make_policy(m,{extra:sha(eb)},pkg,None,{n:0o600 for n in [*m,extra]})
 policy_path=base/'policy.json';pin=mp.save_policy(policy_path,policydata)
 policy=mp.ManagedPolicy.load(root,policy_path,pin,pkg);assert policy.ready()
 approved=None
 def hook(event,args):
  if event=='subprocess.Popen':
   assert approved is not None and args[0]==approved[0] and args[1]==approved and args[2]==str(work)
  elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation '+event)
 sys.addaudithook(hook)
 with mp.verified_imports(policy) as finder:
  if mode=='baseline':
   t=importlib.import_module('test_viajes_luna')
   assert 'test_viajes_luna.py' in finder.loaded and str(t.__file__)==str(root/'test_viajes_luna.py')
   print('BASELINE_TEST_MODULE_ADMITTED_IN_OPERATIONAL_CONTEXT',flush=True)
  else:
   v=importlib.import_module('viajes_luna');assert v.__file__==str(root/'viajes_luna.py') and 'viajes_luna.py' in finder.loaded
   for n in ['test_viajes_luna','test_viajes_luna.fake','test_preserved_probe','viajes_luna.fake']:
    try:importlib.import_module(n)
    except ImportError:pass
    else:raise AssertionError('unexpected runtime admission '+n)
   try:finder.exec_module(types.ModuleType('test_viajes_luna'))
   except ImportError:pass
   else:raise AssertionError('direct loader admits test')
   assert not any(n.startswith('test_') for n in finder.loaded)
   print('CANDIDATE_OPERATIONAL_IMPORT_ALLOWED_FOUR_NEGATIVES_AND_LOADER_HELD',flush=True)
 # Remove only loaded synthetic modules in this isolated interpreter.
 for n in finder.loaded:sys.modules.pop(n[:-3],None)
 if mode=='candidate':
  sys.modules['test_viajes_luna']=types.ModuleType('test_viajes_luna')
  try:
   with mp.verified_imports(policy):raise AssertionError('preload accepted')
  except mp.PolicyHeld:pass
  finally:sys.modules.pop('test_viajes_luna',None)
  # The exact operational partition must not silently accept a changed module map.
  removed=policy.modules.pop("viajes_luna")
  try:
   try:mp.VerifiedFinder(policy)
   except mp.PolicyHeld:pass
   else:raise AssertionError("altered role membership accepted")
  finally:policy.modules["viajes_luna"]=removed
  # Validate actual curated verifier mechanism, not the full earlier suite.
  def verify(work_dir,want_tests):
   global work,approved
   work=work_dir;assert want_tests and set(os.listdir(work))==set(m)
   assert not (work/extra).exists() and str(root) not in sys.path
   program="""import sys,unittest,os,pathlib
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
p=pathlib.Path.cwd().resolve();assert p.name.startswith('luna-managed-qa-')
def deny(e,a):
 if e.startswith(('socket.','subprocess.','os.exec','os.spawn','os.system')):raise AssertionError(e)
sys.addaudithook(deny);sys.path.insert(0,str(p))
import test_viajes_luna as t
assert pathlib.Path(t.__file__).parent==p
suite=unittest.TestSuite([t.CalendarioContinuidadTests('test_zona_sistema_ausente_usa_tzif_verificado')])
r=unittest.TextTestRunner().run(suite)
assert r.testsRun==1 and r.wasSuccessful() and not r.skipped
"""
   approved=[sys.executable,'-I','-S','-B','-c',program]
   r=subprocess.run(approved,cwd=str(work),env={'HOME':str(work),'TMPDIR':str(work),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},capture_output=True,text=True,timeout=20)
   approved=None;assert r.returncode==0,r.stderr[-600:]
   print('REAL_CURATED_VERIFIER_SINGLE_TEST_PASS',flush=True)
   return True,'verified role separation'
  assert policy.verify(verify,con_pruebas=True)[0]
 assert policy.ready() and (root/extra).read_bytes()==eb
 print('EXACT_POLICY_SEAL_AND_ALL_206_UNCHANGED',flush=True)
