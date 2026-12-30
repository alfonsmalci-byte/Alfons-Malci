"""Synthetic Telegram transport; real OCR and language assets. No provider."""
import os,sys,pathlib,tempfile,hashlib,json,time,shutil,subprocess
root=pathlib.Path(sys.argv[1]).resolve(); source=pathlib.Path(sys.argv[2]).resolve(); fixtures=root/'ocr-fixtures'; models=root/'tessdata-fast-pinned';
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
manifest=source.parent/'source-map.json'; assert sha(manifest)=='9ccca4428622219baaf9e21731516478a1e083dfca4806dfb785f3a0b541e0d7'; expected=json.loads(manifest.read_text());assert len(expected)==206 and {p.name:sha(p) for p in source.glob('*.py')}==expected
pins=json.loads((models/'model-pins.json').read_text()); assert sha(models/'model-pins.json')=='a9eab791c90f9305739ebda20985e995305c4869616dc9c2621d2768d2fa8380'; assert all(sha(models/n)==v['sha256'] and (models/n).stat().st_size==v['bytes'] for n,v in pins.items());
rows=json.loads((fixtures/'manifest.json').read_text()); assert all(sha(fixtures/(n+'.pgm'))==v['sha256'] for n,v in rows.items()); assert set(rows)=={'eng','spa','ita','sqi','ron'}
native=os.environ.get('LUNA_QA_APP_PREFIX')=='/data/data/com.termux/files/usr'
assert native and os.getuid()>=10000
runtime=root/'runtime'; assert os.environ['PREFIX']==str(runtime)
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
runtime_env={'PREFIX':str(runtime),'LD_LIBRARY_PATH':str(runtime/'lib'),'PATH':str(runtime/'bin')+':/system/bin','TESSDATA_PREFIX':str(models)}
assert os.environ['LD_LIBRARY_PATH']==runtime_env['LD_LIBRARY_PATH']
with tempfile.TemporaryDirectory(prefix='luna-ocr-product-qa-') as d:
 d=pathlib.Path(d); h=d/'home';h.mkdir();s=d/'source';s.mkdir();
 for n in expected: shutil.copyfile(source/n,s/n);assert sha(s/n)==expected[n]
 os.environ.clear();os.environ.update(HOME=str(h),TMPDIR=str(d),LANG='C.UTF-8',OMP_THREAD_LIMIT='1',OMP_NUM_THREADS='1',**runtime_env)
 sys.path.insert(0,str(s));os.chdir(s)
 import telegram_luna as tl,luna_ocr
 from test_luna_fotos_naturales_qa import FotosNaturales
 lang={'eng':'inglés','spa':'español','ita':'italiano','sqi':'albanés','ron':'rumano'}
 binary=pathlib.Path(shutil.which('tesseract')); assert binary==runtime/'bin/tesseract' and binary.resolve()==binary; v=subprocess.check_output([str(binary),'--version'],text=True).splitlines()[0]; assert v=='tesseract 5.5.6',v; print('ACTUAL_OCR_ENGINE',v,flush=True)
 for n,r in sorted(rows.items()):
  raw=(fixtures/(n+'.pgm')).read_bytes(); a=FotosNaturales('test_menu_default_changed_once_and_compatible_polling');a.setUp()
  try:
   a.app.telegram.descargar_archivo.return_value=raw; msg=a.photo(file_id='synthetic-'+n,caption='Lee el texto de la foto en '+lang[n]);msg['from']['is_bot']=False;msg['photo'][0]['file_size']=len(raw)
   start=time.monotonic();text=a.send(msg);assert text=='[Texto OCR; puede contener errores de reconocimiento]\n'+r['text'], (n,repr(text)); dt=round((time.monotonic()-start)*1000,3)
   follow=a.message(text='Lee el texto de la foto en '+lang[n]);follow['from']['is_bot']=False;assert a.send(follow)==text
   a.motor.responder.assert_not_called(); a.motor.responder_imagen.assert_not_called(); assert a.app.memoria_chat.guardado is None
   print('REAL_OCR_HANDLER_AND_REFERENCE_PASS',n,dt,'MS',flush=True)
  finally:a.doCleanups()
 # Missing Romanian: new language inventory reads an English-only directory;
 # don't delete or change any provisioned artifact.
 limited=d/'english-only';limited.mkdir();shutil.copyfile(models/'eng.traineddata',limited/'eng.traineddata');os.environ['TESSDATA_PREFIX']=str(limited);luna_ocr._CACHE_IDIOMAS.clear()
 a=FotosNaturales('test_menu_default_changed_once_and_compatible_polling');a.setUp()
 try:
  raw=(fixtures/'ron.pgm').read_bytes();a.app.telegram.descargar_archivo.return_value=raw; msg=a.photo(caption='Lee el texto de la foto en rumano');msg['from']['is_bot']=False
  assert 'Idioma OCR no instalado: ron' in a.send(msg);a.motor.responder.assert_not_called();a.motor.responder_imagen.assert_not_called()
  print('REAL_MISSING_ROMANIAN_REFUSAL_NO_MODEL_PASS',flush=True)
 finally:a.doCleanups()
 assert {p.name:sha(p) for p in s.glob('*.py')}==expected
print('EXACT_206_OCR_LANGUAGES_REAL_NATIVE_10_TURNS_NO_MODEL_PASS',flush=True)
