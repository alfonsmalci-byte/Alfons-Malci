"""Actual adapted maintenance cycles under owner-layout runsv role, HELD QA.
Uses exact isolated verifier/PDF/OCR and local objective/cache. No provider,
external notification, old direct updater, or automatic installation."""
import ast,os,sys,stat,hashlib,time,json,subprocess,tempfile,shutil,re
from pathlib import Path
from contextlib import ExitStack
import adaptive_managed_maintenance_qa as mp
import adaptive_code_transaction_qa as code
import adaptive_identity_profile_qa as ap

def run(policy,check,release,scope):
 root=policy.root;home=Path.home();here=Path(__file__).parent.resolve();lab=here.parent
 assert root==home/'luna' and home.parent.name.startswith('luna-runsv-bank-native-held.') and sys.platform=='android' and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
 assert (root/'.env').read_bytes()==(b'SYNTHETIC_OWNER_ONLY=not-a-secret\nTELEGRAM_TOKEN=71:'+b's'*35+b'\n') and ap.verify_managed_policy(policy)
 base=release/'maintenance-work';base.mkdir(mode=0o700);tmp=base/'maintenance-tmp';tmp.mkdir(mode=0o700);tempfile.tempdir=str(tmp)
 runtime=lab/'runtime';libs=os.environ['LD_LIBRARY_PATH'];labpath=os.environ['PATH'];assert libs==str(runtime/'lib')+':/data/data/com.termux/files/usr/lib' and labpath==str(runtime/'bin')+':/data/data/com.termux/files/usr/bin:/system/bin' and Path(os.environ['PREFIX'])==home.parent/'usr'
 os.environ['TMPDIR']=str(tmp);os.environ['PATH']='/system/bin' # no real service interventions
 sha=lambda x:hashlib.sha256(x).hexdigest()
 raw,_=policy.read_managed(root,'automejora_luna.py')
 prog=next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='programa' for x in n.targets) and isinstance(n.value,ast.Constant));assert 'socket.getaddrinfo=sin_red' in prog and 'unittest.defaultTestLoader.discover' in prog
 from pdf_binding_qa import known,CHILD_PIN
 from ocr_binding_qa import CHILD_PIN as OCR_CHILD_PIN,BINARY_PIN,MODELS_PIN
 from owner_opaque_readers_held import bind_pdf,bind_ocr
 authority=lab/'pdf-qa';package=lab/'pdf-parser';reader_work=base/'pdf-child-work';reader_work.mkdir(mode=0o700)
 runtime_env={'PREFIX':str(runtime),'LUNA_QA_APP_PREFIX':'/data/data/com.termux/files/usr','LD_LIBRARY_PATH':libs,'PATH':labpath}
 entry=known(authority/'pdf_child_qa.py',CHILD_PIN,16384).decode('utf-8')
 ocr_authority=lab/'ocr-qa';ocr_work=base/'ocr-child-work';ocr_models=base/'ocr-models'
 for p in (ocr_work,ocr_models):p.mkdir(mode=0o700)
 ocr_pins=json.loads(known(ocr_authority/'model-pins.json',MODELS_PIN,8192))
 for n in ocr_pins:shutil.copyfile(lab/'ocr-models'/n,ocr_models/n)
 ocr_entry=known(ocr_authority/'ocr_exec_qa.py',OCR_CHILD_PIN,16384).decode('utf-8');ocr_binary=runtime/'bin/tesseract'
 def reader_diag(name,exc):
  # All data in this fixture synthetic. Preserve exception and safe cause
  # category before product's general pending-dependency reporting.
  seen=set();rows=[]
  while exc is not None and id(exc) not in seen and len(rows)<5:
   seen.add(id(exc));rows.append(type(exc).__name__+':'+str(exc)[:120].replace('\n',' '));exc=exc.__cause__
  print('OWNER_QA_READER_HELD',name,' / '.join(rows),flush=True)
 real_ocr=bind_ocr(policy,ocr_authority,ocr_models,ocr_work,runtime/'lib')
 class ObservedOCR:
  @property
  def calls(self):return real_ocr.calls
  def idiomas(self):
   try:return real_ocr.idiomas()
   except Exception as exc:reader_diag('OCR_LIST',exc);raise
  def reconocer(self,*a,**kw):
   try:return real_ocr.reconocer(*a,**kw)
   except Exception as exc:reader_diag('OCR_IMAGE',exc);raise
 ocr=ObservedOCR()
 reader=bind_pdf(policy,authority,package,reader_work,runtime_env=runtime_env,qa_diagnostic=reader_diag)
 from owner_opaque_audit_launcher_held import Launcher as AuditLauncher,au as audit_helper
 import owner_opaque_worker_held as opaque_worker
 from owner_opaque_steady_held import inherited_lock as verify_lock
 AUDIT_LAUNCHER_PIN='7db7c679f8e7d5c7bee98b3dcf544fa21b4f5347dfed7b675aa83b7356ea5622'
 WORKER_PIN='4216e7affb319db1cc0cf101ee35cad91c81492b40b99c950a28a5a4648eb300'
 pdf_calls=[];ocr_calls=[];calls=[];audit_launches=[];worker_launches=[];approved=None
 def audit(event,args):
  if event=='subprocess.Popen':
   exe,argv,cwd,env=args
   if len(argv)==10 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',ocr_entry]:
    q=Path(cwd);assert q.parent==ocr_work and argv[6:9]==[str(ocr_binary),BINARY_PIN,str(ocr_models)]
    assert env=={'HOME':str(q),'TMPDIR':str(q),'LANG':'C.UTF-8','PATH':str(runtime/'bin')+':/system/bin','OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1','TESSDATA_PREFIX':str(ocr_models),'LD_LIBRARY_PATH':str(runtime/'lib'),'PREFIX':str(runtime)}
    assert argv[9] in ('list','eng:3','eng:11','spa+sqi+ita+eng:3','spa+sqi+ita+eng:11');ocr_calls.append(argv[9])
   elif len(argv)==7 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',entry]:
    q=Path(cwd);assert q.parent==reader_work and Path(argv[6])==q/'parser' and env==dict({'HOME':str(q),'TMPDIR':str(q),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},**runtime_env);pdf_calls.append(1)
   elif len(argv)==13 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',audit_helper.BOOTSTRAP]:
    assert Path(cwd)==base and argv[7:9]==[AUDIT_LAUNCHER_PIN,str(here/'owner_opaque_audit_launcher_held.py')]
    assert env=={'HOME':str(home),'PREFIX':str(home.parent/'usr'),'TMPDIR':str(base),'LANG':'C.UTF-8','PATH':str(runtime/'bin')+':/system/bin','LD_LIBRARY_PATH':libs};audit_launches.append(1)
   elif len(argv)==13 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',opaque_worker.BOOTSTRAP]:
    assert Path(cwd).parent==release and Path(cwd).name.startswith('opaque-worker-') and argv[7:10]==[WORKER_PIN,str(here/'owner_opaque_worker_held.py'),'--child']
    assert env['HOME']==str(home) and env['PREFIX']==str(home.parent/'usr') and env['LD_LIBRARY_PATH']==str(runtime/'lib') and not set(env)-{'PATH','PREFIX','TMPDIR','LANG','LC_ALL','HOME','LD_LIBRARY_PATH'}
    worker_launches.append(argv[-2])
   else:assert approved is not None and list(argv)==approved[0] and str(cwd)==approved[1],event
  elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation '+event)
 sys.addaudithook(audit)
 def wait():
  assert check();print('OWNER_ACTUAL_MAINTENANCE_VERIFIER_LEASE',flush=True)
  deadline=time.monotonic()+120;marker=release/'qa-maintenance-release'
  while not marker.exists():assert time.monotonic()<deadline;time.sleep(.025)
  assert marker.read_bytes()==b'RELEASE\n' and check()
 def run_verifier(args,**kw):
  nonlocal approved
  assert args==[sys.executable,'-c',prog]
  stage=Path(kw['cwd']).resolve();assert stage.parent==tmp and stage.name.startswith('luna-pruebas-')
  assert {f.name:sha(f.read_bytes()) for f in stage.glob('*.py')}==policy.managed and len(list(stage.iterdir()))==206
  argv=[sys.executable,'-I','-S','-B','-c','import sys;sys.path.insert(0,'+repr(str(stage))+');'+prog]
  assert kw['env']['HOME']==str(stage) and kw['env']['TMPDIR']==str(stage) and not set(kw['env'])-{'HOME','TMPDIR','PYTHONDONTWRITEBYTECODE','LANG','LC_ALL','PATH','PREFIX'}
  kw['env'].update(LD_LIBRARY_PATH=libs,PATH=labpath,PREFIX=str(runtime));wait();approved=(argv,str(stage));t=time.monotonic()
  try:
   r=subprocess.run(argv,**kw);calls.append(r.returncode)
   if r.returncode:
    for line in r.stderr.splitlines():
     if line.startswith(('FAIL: ','ERROR: ','AssertionError:','FileNotFoundError:','luna_ingreso_age.AgeError:','luna_ingreso_privado.ReceiptError:')):print('OWNER_MAINTENANCE_VERIFIER_DIAG',line[:200],flush=True)
   print('OWNER_ACTUAL_MAINTENANCE_VERIFIER_RESULT',r.returncode,round(time.monotonic()-t,3),r.stderr[-180:].replace('\n',' '),flush=True);return r
  finally:approved=None
 def bind_normal_cycle(base_class,worker,policy):
  class ScopedNormalSystem(base_class):
   def ciclo(self,*args,**kwargs):
    if getattr(self,'_normal_scope',None) is not None:raise RuntimeError('nested maintenance cycle')
    with ExitStack() as stack:
     self._normal_scope=stack
     try:return super().ciclo(*args,**kwargs)
     finally:self._normal_scope=None
   def _managed_cycle_entry(self,bloqueo):
    if not super()._managed_cycle_entry(bloqueo):return False
    if self._normal_scope is None:raise RuntimeError('missing normal scope')
    self._normal_scope.enter_context(worker.maintenance_handoff(bloqueo))
    if not getattr(self,'_opaque_curiosity_checked',False):
     result=worker.run('curiosity','','');assert result.returncode==0 and 'pausad' in result.stdout,result
     self._opaque_curiosity_checked=True
    return True
  return ScopedNormalSystem
 with mp.verified_imports(policy) as finder:
  layout,runsv,python,gate,gatefd,rolefd,original,key,kp,rp=scope
  worker=opaque_worker.make(policy,here,WORKER_PIN,kp,rp,'maintenance',(gatefd,rolefd));assert worker.policy is policy;worker.install()
  batch=worker.run('batch','',json.dumps({'urls':[],'tema':'public QA'}));assert batch.returncode==0 and json.loads(batch.stdout)=={},batch
  research=worker.run('research','navegar','invalid');assert research.returncode==0 and 'error' in json.loads(research.stdout),research
  normal=AuditLauncher(policy,base,*scope,AUDIT_LAUNCHER_PIN);audit_module=normal.install()
  def instrument(name,fn):
   def wrapped(*args,**kw):
    try:return fn(*args,**kw)
    except Exception as exc:reader_diag(name,exc);raise
   return wrapped
  audit_module.pdf=instrument('PDF_PRODUCT',audit_module.pdf);audit_module.ocr=instrument('OCR_PRODUCT',audit_module.ocr)
  try:verify_lock(gatefd,release/'roles'/'maintenance',__import__('owner_opaque_steady_held').prior.lock_id(release/'roles'/'maintenance'),os.getpid(),'WRITE')
  except (ValueError,OSError,mp.PolicyHeld):pass
  else:raise AssertionError('same gate/role FD admitted')
  import automejora_luna as a,luna_objetivos as obj,luna_ciclos as cyc,luna_curiosidad as cur,luna_cerebro_local as brain
  assert a.version_directorio(root)=='8.0.44' and a.shutil.which('sv') is None and a.importlib.util.find_spec('pypdf') is None
  old=json.loads((root/'recuerdos_luna.json').read_text());assert old['extra']=='conservar'
  brain.fijar_modo('local');assert brain.modo()=='local';assert 'pausadas' in cur.Curiosidad(root).agregar('pausa')
  o=obj.Objetivos(root);ident=re.search(r'Objetivo #([0-9]+)',o.crear('calcular 17+35*2')).group(1);o.control('autorizar',ident)
  c=cyc.Ciclos(root);c.proponer('13*17','Resultado local: 221')
  class NoNotice:
   def enviar(self,text):raise AssertionError('external notification forbidden')
  system=bind_normal_cycle(mp.adapted_system(a,policy),worker,policy)(root,prefix=base/'absent-service-prefix',python=sys.executable,ejecutor=run_verifier,lector_pdf=reader,runtime_ocr=ocr,notificador=NoNotice())
  r=system.ciclo(avisar=False,forzar_verificacion=True);assert calls==[0] and r['modo_verificacion']=='completas' and r['version_luna']=='8.0.44' and r.get('verificacion_codigo_ok') is True,r
  assert c.recuperar('13*17')=='Resultado local: 221' and '87' in o.estado(ident)
  r2=system.ciclo(avisar=False);assert calls==[0] and r2['modo_verificacion']=='reutilizadas' and 'completado; 2/2' in o.estado(ident) and r2.get('verificacion_codigo_ok') is True,r2
  for report in (r,r2):
   reader_pending=sorted({'dependencia_pdf','dependencia_ocr'}&{x['codigo'] for x in report['pendientes']})
   print('OWNER_QA_MAINTENANCE_READER_STATUS',report['modo_verificacion'],reader_pending,'pdf_calls',len(pdf_calls),'ocr_calls',len(ocr_calls),'ocr_success',len(ocr.calls),flush=True)
   assert not reader_pending and 'pausada' in report['curiosidad'],reader_pending
  assert json.loads((root/'recuerdos_luna.json').read_text())['extra']=='conservar' and not set(finder.loaded)&(set(policy.preserved)|set(policy.opaque)) and ap.verify_managed_policy(policy)
  assert len(pdf_calls)>=2 and len(ocr.calls)==len(ocr_calls)>=4 and worker_launches==['batch','research','curiosity'],worker_launches
  print('OPAQUE_NATIVE_THREE_ACTUAL_MANAGED_WORKERS_INHERITED_PARENT_ROLE_AND_LOCKS_PASS',flush=True)
  import luna_mejora_continua as mc
  assert mc.lanzar is audit_module.lanzar and r['verificacion_codigo_ok'] is True
  try:
   result=mc.ciclo(root,r);assert 'iniciada en segundo plano' in result['estado'] and len(normal.children)==1,result
   assert normal.finish()==0 and len(audit_launches)==1
   ar=audit_module.estado(root);assert ar['fuente']=='control aislado' and ar['casos'][0]['estado']=='ok',ar
   with audit_module._bloqueo_auditoria(root) as free:assert free is not None
   print('OWNER_ACTUAL_AUDIT_COORDINATOR_CHILD_WITH_INHERITED_GATES_REAP_PASS',flush=True)
  finally:normal.close()
  print('OWNER_ACTUAL_MAINTENANCE_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_PASS',len(finder.loaded),len(pdf_calls),len(ocr_calls),flush=True)
 assert check()
