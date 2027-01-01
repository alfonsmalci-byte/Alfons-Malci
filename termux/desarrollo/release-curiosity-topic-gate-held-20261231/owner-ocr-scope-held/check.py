"""Actual Tesseract host contrast, synthetic owner data only, no phone."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile
from types import SimpleNamespace
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
source,authority,registry,old_dir=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:5])
raw=authority.read_bytes();assert hashlib.sha256(raw).hexdigest()=='eea5f7b5e3a65dcfee90f115e7877d3d8974399c0451d4cad97c8bf6440b8ae2'
mp=json.loads(raw);assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in source.glob('*.py')}==mp
sys.path.insert(0,str(registry));sys.path.insert(0,str(old_dir));import adaptive_actual_descriptor_qa as old
assert Path(old.__file__).parent==old_dir
sys.modules.pop('adaptive_actual_descriptor_qa')
sys.path.insert(0,str(here));import adaptive_actual_descriptor_qa as d
from owner_runtime_layout import _inspect
binary=Path('/usr/bin/tesseract');model=Path('/usr/share/tesseract-ocr/5/tessdata/eng.traineddata');env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
initial=dict(os.environ)
with tempfile.TemporaryDirectory(prefix='luna-ocr-owner-scope.') as folder:
 base=Path(folder);h=base/'home';prefix=base/'usr';root=h/'luna';release=h/'.luna-release';stage=release/'stage';tmp=base/'tmp'
 for p in (h,prefix,root,release,stage,tmp):p.mkdir(mode=0o700)
 for n,x in mp.items():shutil.copyfile(source/n,stage/n);(stage/n).chmod(0o600)
 marker=(root/'.env');marker.write_bytes(b'SYNTHETIC_OWNER_ONLY=not-a-secret\n');marker.chmod(0o600)
 original=marker.read_bytes();before=marker.lstat()
 os.environ.update(HOME=str(h),PREFIX=str(prefix),TMPDIR=str(tmp));layout=_inspect(h,prefix)
 # Previous actual parent is structurally incompatible with normal owner HOME.
 try:old.map_runtime(root,stage,binary,model,'HOST_QA',SimpleNamespace(managed_new=mp))
 except old.Hold as e:assert str(e)=='HELD_RUNTIME_ISOLATION';print('ACTUAL_BASELINE_NORMAL_OWNER_HOME_REFUSED',flush=True)
 else:raise AssertionError('old parent admitted owner HOME')
 parent_env=dict(os.environ);parent_cwd=Path.cwd()
 facts=d.owner_isolated_ocr(layout,stage,model,binary,mp,env)
 assert all(facts[k]=='PASS' for k in ('AUTO3','LINE7','FALLBACK11','ENG_PIN','UNIFORM_NO_OCR'))
 assert dict(os.environ)==parent_env and Path.cwd()==parent_cwd
 assert marker.read_bytes()==original and marker.lstat().st_mtime_ns==before.st_mtime_ns and set(p.name for p in root.iterdir())=={'.env'}
 assert set(p.name for p in release.iterdir())=={'stage'}
 assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in stage.glob('*.py')}==mp
 print('ACTUAL_OWNER_HOME_UNCHANGED_FRESH_OCR_CHILD_PASS',json.dumps(facts,sort_keys=True),flush=True)
 def held(fn,label):
  try:fn()
  except (d.Hold,OSError,ValueError,RuntimeError):print(label,flush=True)
  else:raise AssertionError(label+' accepted')
 held(lambda:d.owner_isolated_ocr(layout,source,model,binary,mp,env),'OWNER_OCR_STAGE_OUTSIDE_RELEASE_REFUSED')
 held(lambda:d.owner_isolated_ocr(layout,stage,model,binary,mp,{**env,'HOME':str(h)}),'OWNER_OCR_INHERITED_PARENT_HOME_REFUSED')
 release.chmod(0o755)
 held(lambda:d.owner_isolated_ocr(layout,stage,model,binary,mp,env),'OWNER_OCR_NONPRIVATE_RELEASE_REFUSED')
 release.chmod(0o700)
 alias=release/'alias';alias.symlink_to(stage);held(lambda:d.owner_isolated_ocr(layout,alias,model,binary,mp,env),'OWNER_OCR_STAGE_SYMLINK_REFUSED');alias.unlink()
 # Actual bootstrap receives a changed/symlinked entry: no script execution.
 script=release/'altered.py';script.write_text('from pathlib import Path\nPath("must-not-exist").touch()\n');script.chmod(0o600)
 args=[sys.executable,'-I','-S','-B','-c',d.OCR_ENTRY_BOOTSTRAP,str(script),d.OCR_ENTRY_SHA,str(stage),str(model),str(binary)]
 p=subprocess.run(args,env={**env,'HOME':str(h),'TMPDIR':str(tmp)},cwd=release,capture_output=True,timeout=10)
 assert p.returncode==72 and not (release/'must-not-exist').exists()
 print('OWNER_OCR_ACTUAL_ALTERED_ENTRY_BOOTSTRAP_REFUSED',flush=True)
 script.unlink();script.symlink_to(here/'ocr_preflight_entry_qa.py')
 p=subprocess.run(args,env={**env,'HOME':str(h),'TMPDIR':str(tmp)},cwd=release,capture_output=True,timeout=10)
 assert p.returncode!=0 and not (release/'must-not-exist').exists()
 print('OWNER_OCR_ACTUAL_ENTRY_SYMLINK_REFUSED',flush=True)
 os.environ.clear();os.environ.update(initial)
