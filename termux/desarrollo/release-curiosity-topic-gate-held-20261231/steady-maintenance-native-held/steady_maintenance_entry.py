"""Actual adapted maintenance cycle, synthetic source/data, zero external work."""
import ast,os,sys,stat,hashlib,time,json,subprocess,tempfile,shutil
from pathlib import Path
root=Path.home();base=Path(sys.argv[2]);here=Path(__file__).parent.resolve()
assert root.name.startswith('luna-old-normal-home.') and base.name.startswith('luna-admission-qa.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.argv[1] and root.resolve()==root and base.resolve()==base and 'QA_PAUSE' in globals()
sys.path.insert(0,str(here))
import adaptive_managed_maintenance_qa as mp,adaptive_code_transaction_qa as code,adaptive_identity_profile_qa as ap
assert 'QA_POLICY' in globals()
policy=QA_POLICY
assert type(policy) is mp.ManagedPolicy and policy.root==root and policy.pin==sys.argv[1]
assert ap.verify_managed_policy(policy) and policy.ready()
# Only an authenticated root and known managed code are used; independent
# temp stage, explicit interpreter and exact original offline verifier program.
tmp=base/'maintenance-tmp';tmp.mkdir(mode=0o700);tempfile.tempdir=str(tmp)
assert 'LUNA_QA_APP_PREFIX' in os.environ and Path(os.environ['PREFIX'])==here.parent/'runtime'
libs=os.environ['LD_LIBRARY_PATH'];assert libs==str(here.parent/'runtime/lib')+':/data/data/com.termux/files/usr/lib'
labpath=os.environ['PATH'];assert labpath==str(here.parent/'runtime/bin')+':/data/data/com.termux/files/usr/bin:/system/bin'
os.environ['TMPDIR']=str(tmp);os.environ['PATH']='/system/bin' # no sv, no service status claim
sha=lambda x:hashlib.sha256(x).hexdigest()
raw,_=policy.read_managed(root,'automejora_luna.py')
prog=next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='programa' for x in n.targets) and isinstance(n.value,ast.Constant));assert 'socket.getaddrinfo=sin_red' in prog and 'unittest.defaultTestLoader.discover' in prog
# Reader binding is admitted from the same workflow-pinned launcher closure.
# It must never use live sys.path or ambient parser / provider credentials.
from pdf_binding_qa import bind,known,CHILD_PIN
from ocr_binding_qa import bind_ocr,CHILD_PIN as OCR_CHILD_PIN,BINARY_PIN,MODELS_PIN
authority=here.parent/'pdf-qa';package=here.parent/'pdf-parser'
reader_work=base/'pdf-child-work';reader_work.mkdir(mode=0o700)
runtime_env={'PREFIX':str(here.parent/'runtime'),'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX'],'LD_LIBRARY_PATH':libs,'PATH':labpath}
entry=known(authority/'pdf_child_qa.py',CHILD_PIN,16384).decode('utf-8')
ocr_authority=here.parent/'ocr-qa';ocr_work=base/'ocr-child-work';ocr_models=base/'ocr-models'
for p in (ocr_work,ocr_models):p.mkdir(mode=0o700)
ocr_pins=json.loads(known(ocr_authority/'model-pins.json',MODELS_PIN,8192))
for n in ocr_pins:shutil.copyfile(here.parent/'ocr-models'/n,ocr_models/n)
ocr_entry=known(ocr_authority/'ocr_exec_qa.py',OCR_CHILD_PIN,16384).decode('utf-8');ocr_binary=here.parent/'runtime/bin/tesseract'
ocr=bind_ocr(policy,root/code.TXN/code.POLICY,sys.argv[1],ocr_authority,ocr_models,ocr_work,here.parent/'runtime/lib')
pdf_calls=[];ocr_calls=[];calls=[];audit_launches=[];approved=None
reader=bind(policy,root/code.TXN/code.POLICY,sys.argv[1],authority,package,reader_work,runtime_env=runtime_env)
print('NORMAL_MAINTENANCE_PDF_BINDING_READY',flush=True)
def audit(event,args):
 if event=='subprocess.Popen':
  exe,argv,cwd,env=args
  if len(argv)==10 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',ocr_entry]:
   q=Path(cwd)
   assert q.parent==ocr_work and argv[6:9]==[str(ocr_binary),BINARY_PIN,str(ocr_models)]
   assert env=={'HOME':str(q),'TMPDIR':str(q),'LANG':'C.UTF-8','PATH':str(here.parent/'runtime/bin')+':/system/bin','OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1','TESSDATA_PREFIX':str(ocr_models),'LD_LIBRARY_PATH':str(here.parent/'runtime/lib'),'PREFIX':str(here.parent/'runtime')}
   assert argv[9] in ('list','eng:3','eng:11','spa+sqi+ita+eng:3','spa+sqi+ita+eng:11');ocr_calls.append(argv[9])
  elif len(argv)==7 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',entry]:
   q=Path(cwd)
   assert q.parent==reader_work and Path(argv[6])==q/'parser'
   assert env==dict({'HOME':str(q),'TMPDIR':str(q),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},**runtime_env)
   pdf_calls.append(1)
  elif len(argv)==13 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',au.BOOTSTRAP]:
   assert str(cwd)==str(root) and argv[7]==NORMAL_LAUNCHER_PIN and argv[8]==str(here/'steady_audit_launcher.py')
   assert env=={'HOME':str(root),'TMPDIR':str(base),'LANG':'C.UTF-8','PREFIX':str(here.parent/'runtime'),'PATH':str(here.parent/'runtime/bin')+':/system/bin','LD_LIBRARY_PATH':str(here.parent/'runtime/lib')}
   audit_launches.append(1)
  else:assert approved is not None and list(argv)==approved[0] and str(cwd)==approved[1],event
 elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation '+event)
sys.addaudithook(audit)
def run(args,**kw):
 global approved
 assert args==[sys.executable,'-c',prog],args
 stage=Path(kw['cwd']).resolve();assert stage.parent==tmp and stage.name.startswith('luna-pruebas-')
 assert {f.name:sha(f.read_bytes()) for f in stage.glob('*.py')}==policy.managed and len(list(stage.iterdir()))==206
 argv=[sys.executable,'-I','-S','-B','-c','import sys;sys.path.insert(0,'+repr(str(stage))+');'+prog]
 assert kw['env']['HOME']==str(stage) and kw['env']['TMPDIR']==str(stage) and not set(kw['env'])-{'HOME','TMPDIR','PYTHONDONTWRITEBYTECODE','LANG','LC_ALL','PATH','PREFIX'}
 kw['env']['LD_LIBRARY_PATH']=libs;kw['env']['PATH']=labpath # original verified runtime available only to disposable QA child
 QA_PAUSE();approved=(argv,str(stage));t=time.monotonic()
 try:
  r=subprocess.run(argv,**kw);calls.append(r.returncode)
  if r.returncode:
   for line in r.stderr.splitlines():
    if line.startswith(('FAIL: ','ERROR: ','AssertionError:','FileNotFoundError:','luna_ingreso_age.AgeError:','luna_ingreso_privado.ReceiptError:')):print('NORMAL_MAINTENANCE_VERIFIER_DIAG',line[:200],flush=True)
  print('NORMAL_MAINTENANCE_ACTUAL_VERIFIER',r.returncode,round(time.monotonic()-t,3),r.stderr[-180:].replace('\n',' '),flush=True);return r
 finally:approved=None
def bind_normal_cycle(base_class,worker,policy):
 from contextlib import ExitStack
 assert worker.policy is policy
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
   return True
 return ScopedNormalSystem

with mp.verified_imports(policy) as finder:
 import adaptive_managed_workers_qa as wk,managed_audit_launch_qa as au
 assert 'QA_NORMAL_RELEASE' in globals()
 releasepin,gatefd,rolefd,bundle,sm,key,keypin=QA_NORMAL_RELEASE
 NORMAL_LAUNCHER_PIN='e885e5696753afeeeaaa44ce9b6b87a604c289fff6fd977366bc2be0e40ff6a8'
 normal_helper=here/'steady_audit_launcher.py'
 normal_raw=au.pinned(normal_helper,NORMAL_LAUNCHER_PIN)
 import types
 normal_launcher=types.ModuleType('steady_audit_launcher')
 normal_launcher.__file__=str(normal_helper)
 exec(compile(normal_raw,str(normal_helper),'exec',dont_inherit=True),normal_launcher.__dict__)
 runtime_python=Path(sys.executable).resolve()
 runtime_lib=runtime_python.parent.parent/'lib'
 assert runtime_lib==here.parent/'runtime/lib'
 st=runtime_lib.stat()
 cfg={'root':str(root),'policy':str(root/code.TXN/code.POLICY),'pin':policy.pin,'package':code.PACKAGE_PIN,'base':str(here),'helper':'572928b9e51cd6d1c464991919310f9ca39a63dc25dcf3667d597776d30cf4f5','python':str(runtime_python),'parent':os.getpid(),'uid':os.getuid(),'runtime_lib':{'path':str(runtime_lib),'dev':st.st_dev,'ino':st.st_ino,'uid':st.st_uid,'mode':stat.S_IMODE(st.st_mode)}}
 worker=wk.Worker(cfg,parent_policy=policy)
 assert worker.policy is policy
 worker.install()
 normal=normal_launcher.NormalLauncher(policy,root/code.TXN/code.POLICY,base,bundle,gatefd,releasepin,normal_helper,NORMAL_LAUNCHER_PIN,au,worker.g,mp,sm=sm,key=key,keypin=keypin,rolefd=rolefd,native_lib=cfg['runtime_lib'])
 audit=normal.install()
 import automejora_luna as a,luna_objetivos as obj,luna_ciclos as cyc,luna_curiosidad as cur,luna_cerebro_local as brain
 assert a.version_directorio(root)=='8.0.44' and a.shutil.which('sv') is None and a.importlib.util.find_spec('pypdf') is None
 before={n:(root/n).read_bytes() for n in ('.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json')};old=json.loads((root/'recuerdos_luna.json').read_text());assert old['extra']=='conservar'
 brain.fijar_modo('local');assert brain.modo()=='local';assert 'pausadas' in cur.Curiosidad(root).agregar('pausa')
 o=obj.Objetivos(root);s=o.crear('calcular 17+35*2');import re;ident=re.search(r'Objetivo #([0-9]+)',s).group(1);o.control('autorizar',ident)
 c=cyc.Ciclos(root);c.proponer('13*17','Resultado local: 221')
 class RecordingTransport:
  def __init__(self):self.messages=[]
  def enviar(self,text):self.messages.append(text);return True
 sender=RecordingTransport()
 system=bind_normal_cycle(mp.adapted_system(a,policy),worker,policy)(root,prefix=base/'absent-service-prefix',python=sys.executable,ejecutor=run,lector_pdf=reader,runtime_ocr=ocr,notificador=sender)
 def pending_codes(report):
  return {(x['codigo'],x['nivel']) for x in report.get('pendientes',[]) if x['codigo'] not in ('error_en_registro','dependencia_ocr') and x['nivel'] in ('bajo','medio','alto','critico')}
 previous=pending_codes(json.loads(system.state_file.read_text()) if system.state_file.exists() else {})
 r=system.ciclo(avisar=True,forzar_verificacion=True);assert calls==[0] and r['modo_verificacion']=='completas' and r['version_luna']=='8.0.44',r
 assert r.get('verificacion_codigo_ok') is True,r
 assert len(sender.messages)==int(bool(pending_codes(r)-previous)),sender.messages
 first_count=len(sender.messages)
 assert c.recuperar('13*17')=='Resultado local: 221' and '87' in o.estado(ident)
 r2=system.ciclo(avisar=True);assert calls==[0] and r2['modo_verificacion']=='reutilizadas' and 'completado; 2/2' in o.estado(ident),r2
 assert r2.get('verificacion_codigo_ok') is True,r2
 assert len(sender.messages)==first_count+int(bool(pending_codes(r2)-pending_codes(r))),sender.messages
 assert all("/automejora" in v for v in sender.messages)
 print('NORMAL_MAINTENANCE_QUIET_ACTUAL_SENDER',first_count,len(sender.messages),flush=True)
 for report in (r,r2):
  assert not {'dependencia_pdf','dependencia_ocr'}&{x['codigo'] for x in report['pendientes']} and not any(x['codigo'] in ('dependencia_pdf','dependencia_ocr') for x in report['reparaciones']) and 'pausada' in report['curiosidad'],report
 assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'
 assert json.loads((root/'estado_automejora.json').read_text())['verificacion_codigo_ok'] is True
 # The actual verified maintenance result reaches the genuine coordinator
 # in the same committed normal root and launches an authenticated child.
 import luna_mejora_continua as mc
 from datetime import datetime,timezone
 import viajes_luna as travel
 assert mc.lanzar is audit.lanzar and r['verificacion_codigo_ok'] is True
 try:
  result=mc.ciclo(root,r)
  assert 'iniciada en segundo plano' in result['estado'] and len(normal.children)==1,result
  assert normal.finish()==0 and len(audit_launches)==1
  ar=audit.estado(root);assert ar['fuente']=='control aislado' and ar['casos'][0]['estado']=='ok',ar
  with audit._bloqueo_auditoria(root) as free:assert free is not None
  print('NORMAL_MAINTENANCE_ACTUAL_COORDINATOR_SNAPSHOT_AUDIT_REAP_PASS',flush=True)
 finally:normal.close()
 # Direct check without any ambient zoneinfo data or provider. The library
 # must load the pinned IANA fallback and label the calendar on date output.
 import zoneinfo
 from unittest.mock import patch
 instant=datetime(2026,12,31,23,30,tzinfo=timezone.utc)
 class Frozen(datetime):
  @classmethod
  def now(cls,tz=None):return instant.astimezone(tz)
 original_zone=zoneinfo.ZoneInfo
 with patch.object(travel,'ZoneInfo',side_effect=zoneinfo.ZoneInfoNotFoundError('synthetic missing')) as tz:
  tz.from_file.side_effect=original_zone.from_file
  with patch.object(travel,'datetime',Frozen):
   assert travel.analizar_consulta_vuelo('vuelo TIA a MXP mañana')['fecha']=='2027-01-02'
 print('NORMAL_MAINTENANCE_ACTUAL_VERIFIED_REPORT_CLOCK_AUDIT_AND_TZIF_PASS',flush=True)
 assert {n:(root/n).read_bytes() for n in before}==before and json.loads((root/'recuerdos_luna.json').read_text())['extra']=='conservar'
 assert not set(finder.loaded)&set(policy.preserved) and ap.verify_managed_policy(policy)
 assert len(pdf_calls)>=2 and len(ocr.calls)==len(ocr_calls)>=4
 print('NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_OCR_BOUND',len(finder.loaded),len(pdf_calls),len(ocr_calls),max(v for _,v in ocr.calls),flush=True)
