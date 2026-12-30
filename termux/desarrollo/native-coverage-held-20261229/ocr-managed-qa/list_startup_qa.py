"""Disposable signed engine language-list startup only; no image, Telegram, or owner data."""
import os,sys,pathlib,tempfile,hashlib,shutil,json,time
assert os.getuid()>=10000 and os.environ.get('LUNA_QA_APP_PREFIX')=='/data/data/com.termux/files/usr'
import subprocess
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
c=pathlib.Path(sys.argv[1]).resolve();d=c;source=c/'qa-src';sys.path.insert(0,str(source));sys.path.insert(0,str(c/'managed-ocr'))
import ocr_runtime_qa as q
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(c/'source-map.json')=='85a10511768fbabe3511806c668463a962622ca935150e0057a3f2f46646883c';manifest=json.loads((c/'source-map.json').read_text());assert len(manifest)==206 and {p.name:sha(p) for p in source.glob('*.py')}==manifest
with tempfile.TemporaryDirectory(prefix='actual-ocr-qa.',dir=c) as t:
 t=pathlib.Path(t);models=t/'models';models.mkdir();work=t/'work';work.mkdir();src=d/'tessdata-fast-pinned';pins=c/'model-pins.json';m=json.loads(pins.read_text());[shutil.copyfile(src/n,models/n) for n in m];binary=c/'runtime/bin/tesseract';binary_pin=json.loads((c/'runtime-info.json').read_text())['tesseract_sha256'];assert sha(binary)==binary_pin;admit=[True]
 def check():
  if not admit[0]:raise q.Held('Autoridad gestionada no comprobable.')
  assert all(sha(source/n)==manifest[n] for n in ('telegram_luna.py','luna_ocr.py','automejora_luna.py','luna_auditoria_capacidades.py'))
 # Real process check operates on a copy of the exact official packs. Parent
 # environment is deliberately untrusted; child receives only pinned directory.
 os.environ['TESSDATA_PREFIX']=str(t/'not-the-model-dir');os.environ['LUNA_FIXTURE_SECRET']='do-not-forward'
 r=q.Runtime(binary,binary_pin,models,pins,c/'managed-ocr/ocr_exec_qa.py',work,native_lib=c/'runtime/lib',admission=check,diag_list=True)
 for trial in range(6):
  if trial==2:
   # Match the product process imports without sending an image or executing any user operation.
   import luna_ocr,telegram_luna,luna_auditoria_capacidades,automejora_luna
  print('NATIVE_MANAGED_LIST_TRIAL',trial+1,flush=True)
  names=r.idiomas();assert set(names)=={'eng','ita','osd','ron','spa','sqi'}
  print('NATIVE_MANAGED_LIST_TRIAL_PASS',trial+1,flush=True)
 print('NATIVE_MANAGED_LIST_ONLY_PASS',flush=True)
