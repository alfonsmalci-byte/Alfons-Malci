"""Synthetic Telegram transport, actual product OCR + native binary under child limits."""
import os,sys,pathlib,tempfile,hashlib,shutil,json,time
from unittest.mock import patch
from types import SimpleNamespace
assert os.getuid()>=10000 and os.environ.get('LUNA_QA_APP_PREFIX')=='/data/data/com.termux/files/usr'
import subprocess
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
c=pathlib.Path(sys.argv[1]).resolve();d=c;source=c/'qa-src';sys.path.insert(0,str(source));sys.path.insert(0,str(c/'managed-ocr'))
import luna_ocr as o,ocr_runtime_qa as q,telegram_luna as tl,luna_auditoria_capacidades as a,automejora_luna as am
from test_luna_fotos_naturales_qa import FotosNaturales
from test_automejora_luna import _crear_raiz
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
 r=q.Runtime(binary,binary_pin,models,pins,c/'managed-ocr/ocr_exec_qa.py',work,native_lib=c/'runtime/lib',admission=check)
 rows=json.loads((d/'ocr-fixtures/manifest.json').read_text());lang={'eng':'inglés','spa':'español','ita':'italiano','sqi':'albanés','ron':'rumano'}
 for n,expected in sorted(rows.items()):
  raw=(d/'ocr-fixtures'/(n+'.pgm')).read_bytes();assert hashlib.sha256(raw).hexdigest()==expected['sha256'];x=FotosNaturales('test_menu_default_changed_once_and_compatible_polling');x.setUp();x.app.runtime_ocr=r
  try:
   x.app.telegram.descargar_archivo.return_value=raw;msg=x.photo(file_id='actual-'+n,caption='Lee el texto de la foto en '+lang[n]);msg['from']['is_bot']=False;msg['photo'][0]['file_size']=len(raw)
   start=time.monotonic();text=x.send(msg);assert text=='[Texto OCR; puede contener errores de reconocimiento]\n'+expected['text'],(n,repr(text));dt=round((time.monotonic()-start)*1000,3)
   follow=x.message(text='Lee el texto de la foto en '+lang[n]);follow['from']['is_bot']=False;assert x.send(follow)==text;x.motor.responder.assert_not_called();x.motor.responder_imagen.assert_not_called();assert x.app.memoria_chat.guardado is None
   print('MANAGED_REAL_HANDLER_AND_REFERENCE_PASS',n,dt,'MS',flush=True)
  finally:x.doCleanups()
 print('OCR_REAL_AUDIT',a.ocr(t,runtime_ocr=r),a.ocr_linea(t,runtime_ocr=r),flush=True)
 root=t/'system';root.mkdir();_crear_raiz(root)
 system=am.SistemaAutomejora(root,prefix=t/'not-a-prefix',runtime_ocr=r)
 with patch.object(system,'_servicio_estado',return_value=(None,'fixture')):
  assert all(x.codigo!='dependencia_ocr' for x in system.inspeccionar(codigo=False))
  admit[0]=False;assert any(x.codigo=='dependencia_ocr' for x in system.inspeccionar(codigo=False));admit[0]=True
 print('OCR_REAL_MAINTENANCE_ADMISSION_PASS',flush=True)
 raw=(d/'ocr-fixtures/ron.pgm').read_bytes();before=len(r.calls);hold=t/'ron.traineddata';(models/'ron.traineddata').rename(hold)
 try:
  try:o.ocr_imagen(raw,modo='linea',idioma='ron',runtime=r)
  except q.Held as e:assert 'no instalado: ron' in str(e),str(e)
  else:raise AssertionError('missing pack accepted')
 finally:hold.rename(models/'ron.traineddata')
 assert len(r.calls)==before; print('MANAGED_MISSING_LANGUAGE_REFUSED_BEFORE_CHILD',flush=True)
 p=models/'ron.traineddata';original=p.read_bytes();p.write_bytes(bytes([original[0]^1])+original[1:]);
 try:
  try:o.ocr_imagen(raw,modo='linea',idioma='ron',runtime=r)
  except q.Held as e:assert 'Autoridad OCR' in str(e)
  else:raise AssertionError('tamper accepted')
 finally:p.write_bytes(original)
 assert len(r.calls)==before;print('MANAGED_MODEL_TAMPER_REFUSED_BEFORE_CHILD',flush=True)
 pic=b'P5\n600 300\n255\n'+bytes(255 if i!=600*150+300 else 0 for i in range(600*300))
 try:o.ocr_imagen(pic,modo='auto',idioma='ron',runtime=r)
 except ValueError as e:assert 'no encontró texto legible' in str(e),str(e)
 else:raise AssertionError('nonuniform unreadable falsely read')
 assert len(r.calls)==before+3;print('MANAGED_REAL_UNREADABLE_DISTINCT_FROM_MISSING',flush=True)
 assert {p.name:sha(p) for p in source.glob('*.py')}==manifest
 print('MANAGED_ACTUAL_OCR_CHILDREN',len(r.calls),'MAX_RSS_KIB',max(x[1] for x in r.calls),flush=True);assert len(r.calls)==29;print('MANAGED_OCR_NATIVE_ACTUAL_10_TURNS_AUDIT_MAINTENANCE_PASS',flush=True)
