"""One-file packaging and real static public download from verified in-memory child.
All installer lifecycle state in this host fixture is synthetic. No phone or service mutation.
"""
import hashlib,io,os,runpy,subprocess,sys,tempfile,time,contextlib,types
from pathlib import Path
from unittest.mock import patch
assert sys.flags.isolated and len(sys.argv)==7
builder=runpy.run_path(sys.argv[1]);bundle=Path(sys.argv[2]).resolve(strict=True);base_sha=hashlib.sha256(bundle.read_bytes()).hexdigest()
old,runner,phase,worker=map(Path,sys.argv[3:7])
with tempfile.TemporaryDirectory(prefix='luna-embedded-vision-qa-') as tmp:
 root=Path(tmp);a=root/'one.py';b=root/'two.py';home=root/'home';home.mkdir(mode=0o700);luna=home/'luna';luna.mkdir(mode=0o700)
 assert builder['build'](bundle,base_sha,old,runner,phase,worker,a)==builder['build'](bundle,base_sha,old,runner,phase,worker,b)
 assert a.read_bytes()==b.read_bytes() and a.stat().st_mode&0o777==0o600
 print('EMBEDDED_VISION_SINGLE_REPRODUCIBLE',a.stat().st_size,hashlib.sha256(a.read_bytes()).hexdigest(),flush=True)
 def launch(mode):return subprocess.run([sys.executable,'-I',str(a),mode],capture_output=True,text=True,timeout=20,input='INSTALAR\n')
 q=launch('--verificar-paquete');assert q.returncode==0 and q.stdout.strip()=='LUNA_QA_PAQUETE_INTEGRO_SIN_INSTALAR'
 for mode in ('--check','--abrir','--abrir-vision'):
  q=launch(mode);assert q.returncode==1 and 'comprobación no superada' in q.stdout,(mode,q.returncode,q.stdout,q.stderr)
 print('EMBEDDED_VISION_HOST_MUTATION_REFUSED',flush=True)
 scope=runpy.run_path(str(a));payload=scope['verified_payload']();finder=scope['VerifiedModules'](payload);sys.meta_path.insert(0,finder)
 try:
  import provision_parent_guard_qa as prov
  import embedded_vision_phase_qa as phase_mod
  from manual_installer_ui_861_qa import run
  import manual_entry_runner_qa as runner_mod
  assert prov.__file__.startswith('<luna-verificado>/') and not Path(prov.__file__).exists()
  with patch.object(prov,'guarded_process',side_effect=AssertionError('network before confirmation')) as calls:
   assert phase_mod.options('--abrir',{})=={'vision_selected':False}
   opt=phase_mod.options('--abrir-vision',payload);assert opt['vision_selected'] and len(opt['worker'])==13280
   for bad in (dict(payload,**{phase_mod.SCRIPT_NAME:payload[phase_mod.SCRIPT_NAME]+b'\n'}),dict(payload,**{phase_mod.WORKER_NAME:b'bad'})):
    try:phase_mod.options('--abrir-vision',bad)
    except ValueError:pass
    else:raise AssertionError('tamper accepted')
   calls.assert_not_called()
  print('EMBEDDED_VISION_SELECTION_NO_NETWORK_AND_TAMPER_REFUSED',flush=True)
  # Verify selection is wired to the existing guarded lifecycle without invoking
  # service or installation operations in this host fixture.
  prefix=home/'usr';prefix.mkdir();layout=types.SimpleNamespace(home=home,prefix=prefix,root=luna)
  with patch.dict(os.environ,{'PREFIX':str(prefix)}),patch.object(Path,'home',return_value=home), \
       patch.object(runner_mod,'maps_from_bytes',return_value={'old':{},'new':{}}), \
       patch.object(runner_mod,'existing_lock',return_value=contextlib.nullcontext()), \
       patch.object(runner_mod,'inspect_locked',return_value='BASE_43_COMPROBADA'), \
       patch.object(runner_mod,'verified_module',return_value=object()), \
       patch.object(runner_mod,'integrated',return_value='cancelled') as integrated:
   assert runner_mod.run_checked(layout,'fixture',b'fixture',b'fixture',adapter_factory=lambda _:object(),**opt)=='cancelled'
   assert integrated.call_args.kwargs['vision_selected'] is True and integrated.call_args.kwargs['worker']==opt['worker'] and integrated.call_args.kwargs['fetch'] is opt['fetch']
   integrated.reset_mock()
   assert runner_mod.run_checked(layout,'fixture',b'fixture',b'fixture',adapter_factory=lambda _:object(),**phase_mod.options('--abrir',{}))=='cancelled'
   assert integrated.call_args.kwargs['vision_selected'] is False and integrated.call_args.kwargs['fetch'] is None
  print('EMBEDDED_VISION_GUARDED_RUNNER_WIRING_PASS',flush=True)
  def install():raise AssertionError('must not provision before confirmation')
  screen=io.StringIO();ret=run(home,lambda:'old',lambda:True,install,lambda:None,ask=lambda _:'CANCELAR',screen=screen,confirmation_note='Selección local, descarga pública 69,3 MB')
  assert ret=='cancelled' and '69,3 MB' in screen.getvalue() and not (luna/prov.TARGET).exists()
  print('EMBEDDED_VISION_CONFIRM_CANCEL_NO_PROVISION_PASS',flush=True)
  # The guard is used through the real in-memory module; child source passed
  # as immutable verified bytes, not a fictional __file__. Public downloads only.
  start=time.monotonic();consent=[];results=[];sentinel=luna/'unchanged-code-qa.txt';sentinel.write_text('synthetic original')
  def ask(_):consent.append('INSTALAR');return 'INSTALAR'
  def install_fixture():
   assert consent==['INSTALAR'];results.append(prov.provision(luna,opt['worker'],fetch=opt['fetch']))
   return 'old' # fixture intentionally does not mutate code or services
  screen=io.StringIO();ret=run(home,lambda:'old',lambda:True,install_fixture,lambda:None,ask=ask,screen=screen,confirmation_note='Selección local, descarga pública 69,3 MB')
  assert ret=='restored' and results==['prepared_verified'] and prov.verify_directory(luna/prov.TARGET) and sentinel.read_text()=='synthetic original'
  print('EMBEDDED_VISION_ACTUAL_PUBLIC_PROVISION_AFTER_CONFIRM_PASS',round(time.monotonic()-start,3),flush=True)
  def filehashes(path):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in path.iterdir()}
  prior=filehashes(luna/prov.TARGET)
  with patch.object(prov,'guarded_process',side_effect=AssertionError('unexpected network')):
   assert prov.provision(luna,opt['worker'],fetch=opt['fetch'])=='already_verified';assert filehashes(luna/prov.TARGET)==prior
   another=home/'another-luna';another.mkdir(mode=0o700);(another/prov.TARGET).mkdir(mode=0o700);foreign=another/prov.TARGET/'foreign';foreign.write_text('synthetic existing bytes')
   assert prov.provision(another,opt['worker'],fetch=opt['fetch'])=='existing_assets_preserved';assert foreign.read_text()=='synthetic existing bytes'
  assert set(prior)==set(prov.PINNED)
  print('EMBEDDED_VISION_REUSE_UNKNOWN_PRESERVED_PASS',flush=True)
 finally:
  sys.meta_path.remove(finder)
  for n in finder.sources:sys.modules.pop(n,None)
print('EMBEDDED_VISION_QA_ALL_PASS',flush=True)
