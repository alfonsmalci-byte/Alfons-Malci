"""Actual adapted maintenance cycle, synthetic source/data, zero external work."""
import ast,os,sys,stat,hashlib,time,json,subprocess,tempfile
from pathlib import Path
root=Path.home();base=Path(sys.argv[2]);here=Path(__file__).parent.resolve()
assert root.name.startswith('luna-old-normal-home.') and base.name.startswith('luna-maintenance-normal-qa.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.argv[1] and root.resolve()==root and base.resolve()==base and 'QA_PAUSE' in globals()
sys.path.insert(0,str(here))
import adaptive_managed_maintenance_qa as mp,adaptive_code_transaction_qa as code,adaptive_identity_profile_qa as ap
policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,sys.argv[1],code.PACKAGE_PIN);assert ap.verify_managed_policy(policy)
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
calls=[];approved=None
def audit(event,args):
 if event=='subprocess.Popen':
  assert approved is not None and list(args[1])==approved[0] and str(args[2])==approved[1],event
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
with mp.verified_imports(policy) as finder:
 import automejora_luna as a,luna_objetivos as obj,luna_ciclos as cyc,luna_curiosidad as cur,luna_cerebro_local as brain
 assert a.version_directorio(root)=='8.0.44' and a.shutil.which('sv') is None and a.importlib.util.find_spec('pypdf') is None
 before={n:(root/n).read_bytes() for n in ('.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json')};old=json.loads((root/'recuerdos_luna.json').read_text());assert old['extra']=='conservar'
 brain.fijar_modo('local');assert brain.modo()=='local';assert 'pausadas' in cur.Curiosidad(root).agregar('pausa')
 o=obj.Objetivos(root);s=o.crear('calcular 17+35*2');import re;ident=re.search(r'Objetivo #([0-9]+)',s).group(1);o.control('autorizar',ident)
 c=cyc.Ciclos(root);c.proponer('13*17','Resultado local: 221')
 system=mp.adapted_system(a,policy)(root,prefix=base/'absent-service-prefix',python=sys.executable,ejecutor=run)
 r=system.ciclo(avisar=False,forzar_verificacion=True);assert calls==[0] and r['modo_verificacion']=='completas' and r['version_luna']=='8.0.44',r
 assert c.recuperar('13*17')=='Resultado local: 221' and '87' in o.estado(ident)
 r2=system.ciclo(avisar=False);assert calls==[0] and r2['modo_verificacion']=='reutilizadas' and 'completado; 2/2' in o.estado(ident),r2
 for report in (r,r2):
  assert report['ok'] is False and 'dependencia_pdf' in [x['codigo'] for x in report['pendientes']] and not any(x['codigo']=='dependencia_pdf' for x in report['reparaciones']) and 'pausada' in report['curiosidad'],report
 assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'
 assert {n:(root/n).read_bytes() for n in before}==before and json.loads((root/'recuerdos_luna.json').read_text())['extra']=='conservar'
 assert not set(finder.loaded)&set(policy.preserved) and ap.verify_managed_policy(policy)
 print('NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_HELD',len(finder.loaded),flush=True)
