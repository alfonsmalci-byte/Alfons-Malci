"""Host QA, actual original launcher and real child, directed no-network control."""
import hashlib,importlib,importlib.util,json,os,pathlib,shutil,subprocess,sys,tempfile,time,fcntl
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==4
stage,comp,roles=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(stage.parent/'source-map.json').read_bytes()
assert sha(raw)=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==m
helper=Path(__file__).parent/'managed_audit_launch_qa.py'
pin='3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'
assert sha(helper.read_bytes())==pin
spec=importlib.util.spec_from_file_location('launch',helper);launch=importlib.util.module_from_spec(spec);spec.loader.exec_module(launch)
with tempfile.TemporaryDirectory(prefix='luna-audit-launch-fixture-') as name:
 base=Path(name);root=base/'synthetic-root';root.mkdir(mode=0o700);helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root);os.environ['TMPDIR']=str(base);tempfile.tempdir=str(base)
 for src in [comp/'adaptive_lifecycle_seal_qa.py',roles/'adaptive_managed_maintenance_qa.py',helper]:
  shutil.copyfile(src,helpers/src.name);(helpers/src.name).chmod(0o600)
 g,mp=launch.load_helpers(helpers)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(stage/n).read_bytes();assert sha(b)==h
  for d in (root,active):
   (d/n).write_bytes(b);(d/n).chmod(0o600)
 (active/'manifest.json').write_bytes(g.json_bytes({'version':'8.0.44','creado':'QA_AUDIT_FIXTURE','files':m}));(active/'manifest.json').chmod(0o600)
 extra='test_preserved_probe.py';eb=b'raise AssertionError("preserved probe executed")\n'
 (root/extra).write_bytes(eb);(root/extra).chmod(0o600)
 policydata=mp.make_policy(m,{extra:sha(eb)},launch.PACKAGE,None,{n:0o600 for n in [*m,extra]})
 policyfile=base/'policy.json';polpin=mp.save_policy(policyfile,policydata)
 policy=mp.ManagedPolicy.load(root,policyfile,polpin,launch.PACKAGE);assert policy.ready()
 L=launch.Launcher(policy,policyfile,base,helpers/helper.name,pin)
 def gate(event,args):
  if event=='subprocess.Popen':
   exe,argv,cwd,env=args
   assert exe==sys.executable and list(argv[:6])==[sys.executable,'-I','-S','-B','-c',launch.BOOTSTRAP]
   assert Path(cwd)==root and env=={'HOME':str(root),'TMPDIR':str(base),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
  elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation '+event)
 sys.addaudithook(gate)
 try:
  with mp.verified_imports(policy) as finder:
   import luna_auditoria_capacidades as a
   rawcalls=[];real=subprocess.Popen
   def intercept(argv,**kw):
    rawcalls.append((argv,kw))
   # Observe exact old launch boundary without executing raw root script.
   a.subprocess.Popen=intercept
   try:assert 'iniciada en segundo plano' in a.lanzar(root)
   finally:a.subprocess.Popen=real
   assert len(rawcalls)==1 and rawcalls[0][0][:3]==[sys.executable,str(root/'luna_auditoria_capacidades.py'),'--lock-fd']
   assert '-I' not in rawcalls[0][0] and '-S' not in rawcalls[0][0]
   print('UNADAPTED_LAUNCH_EXACT_RAW_ROOT_ARGV_OBSERVED_WITHOUT_CHILD',flush=True)
   a=L.install()
   import luna_mejora_continua as mc
   assert mc.lanzar is a.lanzar
   report={'version_luna':'8.0.44','ok':False,'verificacion_codigo_ok':True,'pendientes':[{'codigo':'synthetic_operational_pending'}]}
   outcome=mc.ciclo(root,report)
   assert 'iniciada en segundo plano' in outcome['estado'] and len(L.children)==1
   child=L.children[0];end=time.monotonic()+12
   while not (base/'child-entered').is_file():
    assert child.poll() is None,child.communicate();assert time.monotonic()<end;time.sleep(.02)
   assert 'en curso' in a.lanzar(root,forzar=True) and len(L.children)==1
   (base/'child-release').write_text('RELEASE')
   out,err=child.communicate(timeout=18)
   assert child.returncode==0,(out,err)
   assert 'ACTUAL_INHERITED_AUDIT_REAL_CLOCK_PASS_CONTROL_ONLY' in out
   print(out.strip(),flush=True)
   # Independent open after reaping must be free. This confirms same lock retained until exit.
   with a._bloqueo_auditoria(root) as free:
    assert free is not None
   print('ACTUAL_COORDINATOR_LAUNCH_RIVAL_REFUSED_CHILD_REAP_LOCK_RELEASED',flush=True)
   # Wrong inherited FD, pending journal, altered helper all held before launch.
   from contextlib import contextmanager
   def invoke(fd):
    return L.spawn([sys.executable,str(root/'luna_auditoria_capacidades.py'),'--lock-fd',str(fd)],cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,pass_fds=(fd,))
   wrong=os.open(base/'wrong',os.O_CREAT|os.O_RDWR,0o600)
   try:
    fcntl.flock(wrong,fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:invoke(wrong)
    except launch.Held:pass
    else:raise AssertionError('wrong lock accepted')
   finally:os.close(wrong)
   with a._bloqueo_auditoria(root) as fd:
    journal=root/g.JOURNAL;journal.write_text('{}')
    try:
     try:invoke(fd)
     except mp.PolicyHeld:pass
     else:raise AssertionError('pending accepted')
    finally:journal.unlink()
    copied=helpers/helper.name;original=copied.read_bytes();copied.write_bytes(original+b'\n')
    try:
     try:invoke(fd)
     except launch.Held:pass
     else:raise AssertionError('altered launcher accepted')
    finally:copied.write_bytes(original)
   # Bootstrap must reject tampered snapshot before even executing its sentinel.
   with tempfile.TemporaryFile(dir=base) as snap:
    snap.write(b'print("UNTRUSTED_SENTINEL_EXECUTED",flush=True)\n');snap.flush();snap.seek(0)
    cmd=[sys.executable,'-I','-S','-B','-c',launch.BOOTSTRAP,str(snap.fileno()),pin,str(helpers/helper.name),'0','0']
    z=subprocess.run(cmd,cwd=root,env={'HOME':str(root),'TMPDIR':str(base),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},pass_fds=(snap.fileno(),),capture_output=True,timeout=10)
    assert z.returncode==72 and b'UNTRUSTED_SENTINEL' not in z.stdout+z.stderr
   print('CHANGED_SNAPSHOT_REJECTED_BEFORE_COMPILE',flush=True)
   assert len(L.children)==1 and policy.ready() and (root/extra).read_bytes()==eb
   print('WRONG_LOCK_PENDING_JOURNAL_CHANGED_HELPER_HELD_3_3_EXACT_MAP',flush=True)
 finally:
  for c in L.children:
   if c.poll() is None:c.kill();c.communicate(timeout=5)
