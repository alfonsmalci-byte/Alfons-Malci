"""Actual Termux UID Android 15 emulated: static asset staging and Bionic atomic publish.
Public files already downloaded and pinned on host. No native HTTPS, no ARM worker execution,
no actual service/code installation, and no user data. Existing UI confirmation fixture only.
"""
import hashlib,io,os,pathlib,subprocess,sys,tempfile,time
from unittest.mock import patch
import provision_parent_guard_qa as prov
from manual_installer_ui_861_qa import run
ASSETS=pathlib.Path(sys.argv[1]).resolve(strict=True);WORKSPACE=pathlib.Path(sys.argv[2]).resolve(strict=True)
assert os.getuid()>=10000 and sys.version_info[:3]==(3,14,11) and os.uname().machine=='x86_64'
worker=(ASSETS/'objeto_worker').read_bytes();assert len(worker)==prov.WORKER.size and hashlib.sha256(worker).hexdigest()==prov.WORKER.sha
for name,pin in prov.DOWNLOAD_PINS.items():assert prov.verified(ASSETS/name,pin,0o600),name
print('NATIVE_VISION_PUBLIC_STATIC_INPUTS_PINNED',flush=True)
# Actual Bionic prctl parent binding with no network or asset action.
source=pathlib.Path(prov.__file__).resolve().read_bytes();assert hashlib.sha256(source).hexdigest()=='826cce64d25cd2db5bf2d25c9ea6d89d7674d95ea46743090cc5877648bc7ed8'
code="import runpy,sys; m=runpy.run_path(sys.argv[1]); m['bind_parent'](int(sys.argv[2])); print('BOUND')"
args=[sys.executable,'-I','-c',code,str(pathlib.Path(prov.__file__).resolve())]
p=subprocess.run([*args,str(os.getpid())],capture_output=True,text=True,timeout=10);assert p.returncode==0 and p.stdout.strip()=='BOUND',(p.returncode,p.stderr[-300:])
p=subprocess.run([*args,'1'],capture_output=True,text=True,timeout=10);assert p.returncode!=0 and 'BOUND' not in p.stdout
print('NATIVE_VISION_BIONIC_PARENT_GUARD_PASS',flush=True)
with tempfile.TemporaryDirectory(prefix='luna-vision-uid-qa-',dir=WORKSPACE) as temp:
 home=pathlib.Path(temp);root=home/'luna';root.mkdir(mode=0o700);sentinel=root/'memoria.json';sentinel.write_text('{"synthetic":"intact"}');sentinel.chmod(0o600)
 consent=[];copies=[]
 def fetch(pin,dest):
  assert consent==['INSTALAR'] and prov.DOWNLOAD_PINS[dest.name]==pin
  with (ASSETS/dest.name).open('rb') as src:prov.transfer(src,dest,pin)
  copies.append(dest.name)
 def cancel(_):return 'CANCELAR'
 def install():raise AssertionError('no provision before consent')
 screen=io.StringIO();assert run(home,lambda:'old',lambda:True,install,lambda:None,ask=cancel,screen=screen,confirmation_note='Activos públicos opcionales 69,3 MB')=='cancelled'
 assert not (root/prov.TARGET).exists() and not copies
 print('NATIVE_VISION_CONFIRM_CANCEL_NO_PROVISION_PASS',flush=True)
 def ask(_):consent.append('INSTALAR');return 'INSTALAR'
 result=[];start=time.monotonic()
 def install_fixture():
  result.append(prov.provision(root,worker,fetch=fetch))
  return 'old' # fixture intentionally does not mutate code or services
 assert run(home,lambda:'old',lambda:True,install_fixture,lambda:None,ask=ask,screen=io.StringIO())=='restored'
 dest=root/prov.TARGET
 assert result==['prepared_verified'] and prov.verify_directory(dest) and set(os.listdir(dest))==set(prov.PINNED) and len(copies)==5
 assert sentinel.read_text()=='{"synthetic":"intact"}' and not list(root.glob('.luna-vision-stage-*'))
 hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir()}
 print('NATIVE_VISION_ACTUAL_UID_ATOMIC_PUBLISH_PASS',round(time.monotonic()-start,3),flush=True)
 with patch.object(prov,'download',side_effect=AssertionError('unexpected network')):
  assert prov.provision(root,worker,fetch=lambda *_:(_ for _ in ()).throw(AssertionError('unexpected copy')))=='already_verified'
  assert hashes=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir()}
  foreign=home/'another-luna';foreign.mkdir(mode=0o700);(foreign/prov.TARGET).mkdir(mode=0o700);f=foreign/prov.TARGET/'existing';f.write_text('synthetic foreign')
  assert prov.provision(foreign,worker,fetch=lambda *_:(_ for _ in ()).throw(AssertionError('unexpected copy')))=='existing_assets_preserved'
  assert f.read_text()=='synthetic foreign'
 print('NATIVE_VISION_UID_REUSE_UNKNOWN_PRESERVED_PASS',flush=True)
 # Actual no-replace kernel primitive must refuse a racing existing directory.
 src=home/'race-src';dst=home/'race-dst';src.mkdir(mode=0o700);dst.mkdir(mode=0o700);(dst/'foreign').write_text('keep')
 try:prov.publish_no_replace(src,dst)
 except FileExistsError:pass
 else:raise AssertionError('no replace was not enforced')
 assert src.is_dir() and (dst/'foreign').read_text()=='keep'
 print('NATIVE_VISION_BIONIC_NO_REPLACE_PASS',flush=True)
print('NATIVE_VISION_UID_ALL_PASS',flush=True)
