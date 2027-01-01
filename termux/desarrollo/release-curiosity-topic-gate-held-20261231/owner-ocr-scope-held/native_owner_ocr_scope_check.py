"""Actual signed SDK35 Termux owner HOME and isolated OCR child; held x86 lab."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.platform=='android' and os.getuid()>=10000
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here.parent));sys.path.insert(0,str(here))
from owner_runtime_layout import _inspect,inspect_production,Held
import adaptive_actual_descriptor_qa as d
assert Path(d.__file__).parent==here
lab=here.parent.parent;runtime=lab/'runtime';app=Path('/data/data/com.termux/files/usr');home=app.parent/'home'
assert Path.home()==home and Path(sys.executable).resolve().parent==runtime/'bin'
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
source,authority=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:3])
raw=authority.read_bytes();assert hashlib.sha256(raw).hexdigest()=='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
mp=json.loads(raw);assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in source.glob('*.py')}==mp
root=home/'luna';release=home/'.luna-release';stage=release/'stage'
assert not os.path.lexists(root) and not os.path.lexists(release)
for p in (root,release,stage):p.mkdir(mode=0o700)
for n in mp:shutil.copyfile(source/n,stage/n);(stage/n).chmod(0o600)
marker=root/'.env';marker.write_bytes(b'SYNTHETIC_OWNER_ONLY=not-a-secret\n');marker.chmod(0o600)
before=marker.lstat();original=marker.read_bytes()
old_prefix=os.environ['PREFIX'];os.environ['PREFIX']=str(app)
try:
 layout=_inspect(home,app);env=dict(os.environ);cwd=Path.cwd()
 try:inspect_production()
 except Held:print('OWNER_OCR_NATIVE_X86_PRODUCTION_GATE_REFUSED',flush=True)
 else:raise AssertionError('x86 promoted')
 result=d.owner_isolated_ocr(layout,stage,lab/'ocr-models/eng.traineddata',runtime/'bin/tesseract',mp,{'PATH':str(runtime/'bin')+':'+str(app/'bin')+':/system/bin','PREFIX':str(runtime),'LANG':'C.UTF-8','LD_LIBRARY_PATH':str(runtime/'lib')+':'+str(app/'lib'),'TESSDATA_PREFIX':str(lab/'ocr-models')})
 assert all(result[k]=='PASS' for k in ('AUTO3','LINE7','FALLBACK11','ENG_PIN','UNIFORM_NO_OCR'))
 assert all(n in result['LANGS'] for n in ('eng','spa','sqi','ita'))
 assert dict(os.environ)==env and Path.cwd()==cwd and layout.check()
 assert marker.read_bytes()==original and marker.lstat().st_mtime_ns==before.st_mtime_ns and set(p.name for p in root.iterdir())=={'.env'}
 assert set(p.name for p in release.iterdir())=={'stage'}
 assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in stage.glob('*.py')}==mp
 print('OWNER_OCR_NATIVE_OWNER_HOME_UNCHANGED_ACTUAL_FRESH_CHILD_FIVE_CONTROLS_PASS',json.dumps(result,sort_keys=True),flush=True)
finally:os.environ['PREFIX']=old_prefix
