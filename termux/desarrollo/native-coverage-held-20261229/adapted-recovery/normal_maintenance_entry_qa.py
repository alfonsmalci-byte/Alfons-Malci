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
# Reader binding is admitted from the same workflow-pinned launcher closure.
# It must never use live sys.path or ambient parser / provider credentials.
from pdf_binding_qa import bind,known,CHILD_PIN
authority=here.parent/'pdf-qa';package=here.parent/'pdf-parser'
reader_work=base/'pdf-child-work';reader_work.mkdir(mode=0o700)
runtime_env={'PREFIX':str(here.parent/'runtime'),'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX'],'LD_LIBRARY_PATH':libs,'PATH':labpath}
entry=known(authority/'pdf_child_qa.py',CHILD_PIN,16384).decode('utf-8')
pdf_calls=[];calls=[];approved=None
reader=bind(policy,root/code.TXN/code.POLICY,sys.argv[1],authority,package,reader_work,runtime_env=runtime_env)
print('NORMAL_MAINTENANCE_PDF_BINDING_READY',flush=True)
def audit(event,args):
 if event=='subprocess.Popen':
  exe,argv,cwd,env=args
  if len(argv)==7 and list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',entry]:
   q=Path(cwd)
   assert q.parent==reader_work and Path(argv[6])==q/'parser'
   assert env==dict({'HOME':str(q),'TMPDIR':str(q),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},**runtime_env)
   pdf_calls.append(1)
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
with mp.verified_imports(policy) as finder:
 import automejora_luna as a,luna_objetivos as obj,luna_ciclos as cyc,luna_curiosidad as cur,luna_cerebro_local as brain
 assert a.version_directorio(root)=='8.0.44' and a.shutil.which('sv') is None and a.importlib.util.find_spec('pypdf') is None
 before={n:(root/n).read_bytes() for n in ('.telegram_owner','memoria_telegram_offset.json','memoria_telegram.json')};old=json.loads((root/'recuerdos_luna.json').read_text());assert old['extra']=='conservar'
 brain.fijar_modo('local');assert brain.modo()=='local';assert 'pausadas' in cur.Curiosidad(root).agregar('pausa')
 o=obj.Objetivos(root);s=o.crear('calcular 17+35*2');import re;ident=re.search(r'Objetivo #([0-9]+)',s).group(1);o.control('autorizar',ident)
 c=cyc.Ciclos(root);c.proponer('13*17','Resultado local: 221')
 system=mp.adapted_system(a,policy)(root,prefix=base/'absent-service-prefix',python=sys.executable,ejecutor=run,lector_pdf=reader)
 r=system.ciclo(avisar=False,forzar_verificacion=True);assert calls==[0] and r['modo_verificacion']=='completas' and r['version_luna']=='8.0.44',r
 assert c.recuperar('13*17')=='Resultado local: 221' and '87' in o.estado(ident)
 r2=system.ciclo(avisar=False);assert calls==[0] and r2['modo_verificacion']=='reutilizadas' and 'completado; 2/2' in o.estado(ident),r2
 for report in (r,r2):
  assert 'dependencia_pdf' not in [x['codigo'] for x in report['pendientes']] and not any(x['codigo']=='dependencia_pdf' for x in report['reparaciones']) and 'pausada' in report['curiosidad'],report
 assert json.loads((root/'estado_automejora.json').read_text())['modo_verificacion']=='reutilizadas'
 assert {n:(root/n).read_bytes() for n in before}==before and json.loads((root/'recuerdos_luna.json').read_text())['extra']=='conservar'
 assert not set(finder.loaded)&set(policy.preserved) and ap.verify_managed_policy(policy)
 assert len(pdf_calls)>=2
 print('NORMAL_MAINTENANCE_REAL_TWO_CYCLES_OBJECTIVE_CACHE_PDF_BOUND',len(finder.loaded),len(pdf_calls),flush=True)
# Additional independent native fixture: an untrusted local seal manifest must
# not be authority to open unknown content. The actual live staged root is not
# changed; the fixture contains only exact approved public bytes.
import adaptive_lifecycle_seal_qa as g
from unittest.mock import patch
with tempfile.TemporaryDirectory(prefix='luna-seal-map-native-qa.',dir=tmp) as d:
 from pathlib import Path
 fixture=Path(d).resolve();active=fixture/g.SEALS[0];active.mkdir(mode=0o700)
 members={n:policy.read_managed(root,n)[0] for n in ('luna_web_real.py','luna_navegacion.py')}
 pins={n:sha(b) for n,b in members.items()}
 for where in (fixture,active):
  with g.directory(where) as fd:
   for n,b in members.items():g.write_private_new(fd,n,b,0o600)
 manifest={'version':'8.0.44','creado':'QA_NATIVE_PINNED_MAP','files':pins}
 target=active/'manifest.json'
 with g.directory(active) as fd:g.write_private_new(fd,target.name,g.json_bytes(manifest))
 p=mp.make_policy(pins,{},code.PACKAGE_PIN,None,{n:0o600 for n in pins})
 guard=mp.ManagedPolicy(fixture,p,mp.policy_pin(p),code.PACKAGE_PIN);assert guard.ready()
 original=g.read_at;seen=[]
 def track(fd,n,lim):
  seen.append((os.fstat(fd).st_ino,n));return original(fd,n,lim)
 for kind in ('foreign','nested','wrong_digest','unlisted','exact'):
  candidate=json.loads(g.json_bytes(manifest));unknown=None
  if kind in ('foreign','nested','unlisted'):
   rel='qa_nested/qa_foreign.py' if kind=='nested' else 'qa_foreign.py';unknown=active/rel
   if kind=='nested':unknown.parent.mkdir(mode=0o700)
   opaque=b'# synthetic unknown, never execute\n'
   with g.directory(unknown.parent) as fd:g.write_private_new(fd,unknown.name,opaque,0o600)
   if kind!='unlisted':candidate['files'][rel]=sha(opaque)
  if kind=='wrong_digest':candidate['files']['luna_web_real.py']='0'*64
  target.write_bytes(g.json_bytes(candidate));seen.clear();refused=False
  with patch.object(g,'read_at',side_effect=track):
   try:guard.ready()
   except g.Held:refused=True
  assert refused==(kind!='exact') and not any(n=='qa_foreign.py' for _,n in seen),kind
  if kind in ('foreign','nested','wrong_digest'):
   assert [n for ino,n in seen if ino==active.stat().st_ino]==['manifest.json'],kind
  if unknown:
   unknown.unlink()
   if kind=='nested':unknown.parent.rmdir()
  target.write_bytes(g.json_bytes(manifest))
 assert guard.ready() and ap.verify_managed_policy(policy)
 print('NATIVE_MANAGED_SEAL_PRE_READ_PIN_5_PASS',flush=True)
