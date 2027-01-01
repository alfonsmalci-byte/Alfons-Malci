"""Directed host-only composition: one parent helper registry, real bounded children."""
import hashlib,importlib.util,json,os,pathlib,shutil,subprocess,sys,tempfile,time,fcntl,types
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==3
stage,comp=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
here=Path(__file__).parent.resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(stage.parent/'source-map.json').read_bytes()
assert sha(raw)=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==m
def load(name,path,pin):
 assert sha(path.read_bytes())==pin
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
wp='f940e3f6cce04b0e0f3106a758c5759241de851e276acdf1a7c1e0cd7d2cb551'
ap='3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'
wk=load('workers',here/'adaptive_managed_workers_qa.py',wp)
au=load('auditlaunch',here/'managed_audit_launch_qa.py',ap)
old=load('oldworker',here/'worker-v3-baseline.py','c4907d9117e0f4864ffa31d816adbbcbde8415964c38a4473fec817dc41fe3cc')
with tempfile.TemporaryDirectory(prefix='luna-audit-launch-fixture-') as name:
 base=Path(name);root=base/'synthetic-root';root.mkdir(mode=0o700);helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root);os.environ['TMPDIR']=str(base);tempfile.tempdir=str(base)
 for src in [comp/'adaptive_lifecycle_seal_qa.py',comp/'adaptive_managed_maintenance_qa.py',here/'adaptive_managed_workers_qa.py',here/'managed_audit_launch_qa.py']:
  shutil.copyfile(src,helpers/src.name);(helpers/src.name).chmod(0o600)
 assert wk.PINS==au.HELPERS
 # Independently reproduce old V3 bug on one harmless helper. No original old
 # helper executed. Candidate uses exact new helper pins and rejects same path.
 n=next(iter(wk.PINS));fake=types.ModuleType(n);fake.__file__=str(helpers/(n+'.py'))
 old.PINS={n:wk.PINS[n]};sys.modules[n]=fake
 try:
  assert old.load_helpers(helpers)[0] is fake
  try:wk.load_helpers(helpers)
  except wk.Held:pass
  else:raise AssertionError('same-path preload accepted in V3')
 finally:del sys.modules[n]
 g,mp=wk.load_helpers(helpers)
 assert wk.load_helpers(helpers)==(g,mp)
 # Two standalone loaders must not silently trust each other's cache.
 try:au.load_helpers(helpers)
 except au.Held:pass
 else:raise AssertionError('unowned module accepted by second authority')
 # This explicit handoff is in authenticated parent code only, never cfg/IPC.
 # The child launchers still load their own identical-pinned closure afresh.
 au.load_helpers=wk.load_helpers
 assert au.load_helpers(helpers)==(g,mp)
 print('V3_SAME_FILE_PRELOAD_REJECTED_ONE_EXPLICIT_PARENT_REGISTRY',flush=True)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(stage/n).read_bytes();assert sha(b)==h
  for d in (root,active):
   (d/n).write_bytes(b);(d/n).chmod(0o600)
 for n in g.LOCKS:(root/n).touch(mode=0o600)
 (active/'manifest.json').write_bytes(g.json_bytes({'version':'8.0.44','creado':'QA_COMBINED_FIXTURE','files':m}));(active/'manifest.json').chmod(0o600)
 extra='test_preserved_probe.py';eb=b'raise AssertionError("preserved probe executed")\n'
 (root/extra).write_bytes(eb);(root/extra).chmod(0o600)
 pd=mp.make_policy(m,{extra:sha(eb)},au.PACKAGE,None,{n:0o600 for n in [*m,extra]})
 policyfile=base/'policy.json';pin=mp.save_policy(policyfile,pd)
 cfg={'root':str(root),'policy':str(policyfile),'pin':pin,'package':au.PACKAGE,'base':str(helpers),'helper':wp,'python':str(Path(sys.executable).resolve()),'parent':os.getpid(),'uid':os.getuid()}
 worker=wk.Worker(cfg);policy=worker.policy;assert policy.ready()
 L=au.Launcher(policy,policyfile,base,helpers/'managed_audit_launch_qa.py',ap)
 assert L.g is worker.g and L.mp is worker.p
 executed=[]
 def gate(event,args):
  if event=='subprocess.Popen':
   exe,argv,cwd,env=args
   assert list(argv[1:5])==['-I','-S','-B','-c']
   assert argv[5] in (wk.BOOTSTRAP,au.BOOTSTRAP) and Path(cwd)==root
   assert Path(exe).resolve()==Path(sys.executable).resolve()
   assert not any('SECRET' in k or 'TOKEN' in k or 'API_KEY' in k for k in env)
   executed.append('worker' if argv[5]==wk.BOOTSTRAP else 'auditor')
  elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation '+event)
 sys.addaudithook(gate)
 try:
  with mp.verified_imports(policy) as finder:
   worker.install();a=L.install()
   import luna_web_real as web,luna_web_avanzada as research,luna_curiosidad as cur,luna_mejora_continua as mc
   # Two real workers, no network: invalid scheme and invalid argument are
   # rejected by their exact product entry; no claim of external web retrieval.
   ans=web.lectura_acotada(['file:///synthetic-forbidden'],'prueba')
   assert set(ans)=={'file:///synthetic-forbidden'} and 'error' in ans['file:///synthetic-forbidden'],ans
   assert executed==['worker'],executed
   ans=research.InvestigacionWeb(root).ejecutar('navegar','sin separador')
   assert 'Usa /navegar' in ans,ans
   assert executed==['worker','worker'],executed
   C=cur.Curiosidad(root);assert 'pausadas' in C.agregar('pausa')
   # Direct actual child under inherited maintenance OFD and real channel lock.
   with policy.open_maintenance() as stream:
    fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    with worker.maintenance_handoff(stream):
     r=worker.run('curiosity','','')
     assert r.returncode==0 and ('pausa' in r.stdout.lower() or 'local' in r.stdout.lower()),(r.returncode,r.stdout)
    probe=os.open(root/g.LOCKS[1],os.O_RDONLY)
    try:
     try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
     except BlockingIOError:pass
     else:raise AssertionError('maintenance lock prematurely unlocked')
    finally:os.close(probe)
   assert executed==['worker','worker','worker']
   print('V3_THREE_REAL_ENTRY_CHILDREN_NO_NETWORK_AND_INHERITED_FLOCK_PASS',flush=True)
   report={'version_luna':'8.0.44','ok':False,'verificacion_codigo_ok':True,'pendientes':[{'codigo':'synthetic_operational_pending'}]}
   outcome=mc.ciclo(root,report)
   assert 'iniciada en segundo plano' in outcome['estado'] and len(L.children)==1, outcome
   child=L.children[0];end=time.monotonic()+12
   while not (base/'child-entered').is_file():
    assert child.poll() is None,child.communicate();assert time.monotonic()<end;time.sleep(.02)
   assert 'en curso' in a.lanzar(root,forzar=True)
   (base/'child-release').write_text('RELEASE')
   out,err=child.communicate(timeout=18)
   assert child.returncode==0 and 'ACTUAL_INHERITED_AUDIT_REAL_CLOCK_PASS_CONTROL_ONLY' in out,(out,err)
   assert executed==['worker','worker','worker','auditor']
   assert policy.ready() and (root/extra).read_bytes()==eb and not any(n.startswith('test_') for n in finder.loaded)
   with a._bloqueo_auditoria(root) as free:assert free is not None
   print('COMBINED_ACTUAL_ROUTES_AND_AUDIT_REAP_EXACT_SEAL_MAP_PASS',flush=True)
 finally:
  for child in L.children:
   if child.poll() is None:child.kill();child.communicate(timeout=5)
