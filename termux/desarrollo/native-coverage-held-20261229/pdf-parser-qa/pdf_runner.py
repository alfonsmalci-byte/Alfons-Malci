"""Actual public pypdf source reads real synthetic PDF streams; no model/network."""
import os,sys,time,tempfile,shutil,hashlib,json
from pathlib import Path
base=Path(__file__).parent.resolve();sys.path.insert(0,str(base))
from pdf_parent_qa import reader,Held
from pdf_fixture_qa import make_pdf,content
native='LUNA_QA_APP_PREFIX' in os.environ;runtime_env=None
if native:
    import platform
    lab=base.parent;prefix=lab/'runtime';app=Path('/data/data/com.termux/files/usr')
    assert platform.machine()=='x86_64' and os.getuid()>=10000 and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert Path(os.environ['PREFIX'])==prefix and Path(os.environ['LUNA_QA_APP_PREFIX'])==app
    libs=str(prefix/'lib')+':'+str(app/'lib');assert os.environ['LD_LIBRARY_PATH']==libs
    # Construct the exact signed-runtime path; the app's original PATH can
    # legitimately contain duplicate canonical entries. Never forward it.
    runtime_env={'PREFIX':str(prefix),'LUNA_QA_APP_PREFIX':str(app),'LD_LIBRARY_PATH':libs,'PATH':str(prefix/'bin')+':'+str(app/'bin')+':/system/bin'}
    package=lab/'pdf-parser';candidate=lab/'qa-src';map_path=base/'product-map.json'
else:
    assert os.readlink('/proc/self/ns/net')!=os.environ['OUTSIDE_NET_NS'] and set(x.strip().split(':')[0] for x in open('/proc/net/dev').read().splitlines()[2:])=={'lo'}
    package=base.parent.parent/'pdf-admission-held'/'upstream/exact';candidate=base.parent/'source';map_path=candidate.parent/'source-map.json'
entry=(base/'pdf_child_qa.py').read_text();pin='9ccca4428622219baaf9e21731516478a1e083dfca4806dfb785f3a0b541e0d7';raw=map_path.read_bytes();assert hashlib.sha256(raw).hexdigest()==pin
m=json.loads(raw);assert {n:hashlib.sha256((candidate/n).read_bytes()).hexdigest() for n in m}==m
sys.path.insert(0,str(candidate))
from telegram_luna import extraer_texto_documento,Aplicacion,LunaError
from luna_auditoria_capacidades import pdf as audit_pdf
from automejora_luna import SistemaAutomejora
from types import SimpleNamespace
from unittest.mock import patch,Mock
with tempfile.TemporaryDirectory(prefix='luna-pdf-qa.',dir=base.parent if native else None) as d:
 work=Path(d).resolve();samples=[]
 def real(data,*,budget=6):
  t=time.monotonic();doc=reader(data,package,entry,work,budget=budget,runtime_env=runtime_env);samples.append((time.monotonic()-t,doc['rss_kib']));return doc
 def extract(data):
  try:return real(data)['texto']
  except Held as e:
   # Only fixed categories are emitted, never PDF text, private paths or
   # raw child exceptions. The product still returns its generic refusal.
   reason=str(e)
   allowed={'deadline','live memory unmeasurable','RSS cap','response shape','input','output','exit','stderr','PDF refused','incoming package metadata','incoming package pin','incoming package closure','incoming path','incoming source pin','incoming package changed','runtime identity','runtime path','entry identity','partial not reported'}
   import re
   exit_category=re.fullmatch(r'exit (?:signal|status) [0-9]{1,3}(?: stderr (?:fatal-runtime|traceback|nonempty))?',reason)
   category=reason if reason in allowed or exit_category else ('child refused' if reason.startswith('PDF refused/') else 'other')
   print('ACTUAL_INTEGRATION_PDF_HELD',category,flush=True)
   raise
 one=make_pdf([content(b'PRICE 87 EUR')],False);multi=make_pdf([content(b'PRIMER DOCUMENTO 87'),content(b'SEGUNDO DOCUMENTO 20')]);blank=make_pdf([b'q Q']);many=make_pdf([content(f'PAGINA {i:03d}'.encode()) for i in range(1,62)])
 for label,pdf,expected in [('one',one,'PRICE 87 EUR'),('multi',multi,'SEGUNDO DOCUMENTO 20')]:
  d=real(pdf);assert expected in d['texto'] and not d['parcial'];print('ACTUAL_PDF',label,d,flush=True)
 d=real(many);assert d['paginas']==60 and d['total']==61 and d['parcial'] and 'PAGINA 060' in d['texto'] and 'PAGINA 061' not in d['texto'] and 'Lectura parcial' in d['texto'];print('ACTUAL_PDF_60_PAGE_PARTIAL',d['paginas'],d['total'],flush=True)
 long=make_pdf([content(b'x'*46000)]);d=real(long);assert d['parcial'] and len(d['texto'])<=45100 and d['texto'].startswith('x'*100);print('ACTUAL_PDF_TEXT_BOUND',len(d['texto']),flush=True)
 # Real compressed stream below the resource limit must produce text.
 compressed=make_pdf([b'% filler\n'*5000+content(b'PRICE 87 EUR')])
 d=real(compressed);assert 'PRICE 87 EUR' in d['texto'] and not d['parcial']
 print('ACTUAL_PDF_COMPRESSED_STREAM',len(compressed),d['rss_kib'],flush=True)
 # Retain the original high expansion workload byte-for-byte. Termux CI
 # twice hit the actual RLIMIT_CPU SIGXCPU here. This is a safe refusal,
 # not a readable-document success. Do not waive any different failure.
 import signal
 heavy=make_pdf([b'% filler\n'*(800000)+content(b'PRICE 87 EUR')])
 try:d=real(heavy)
 except Held as e:
  if not native or str(e)!='exit signal '+str(signal.SIGXCPU):raise
  print('ACTUAL_PDF_HEAVY_CPU_LIMIT_REFUSED',len(heavy),flush=True)
 else:
  assert 'PRICE 87 EUR' in d['texto'] and not d['parcial']
  print('ACTUAL_PDF_HEAVY_STREAM_READ',len(heavy),d['rss_kib'],flush=True)
 enc=(base/'encrypted-fixture.pdf').read_bytes();assert hashlib.sha256(enc).hexdigest()=='054697a0e4ea42443ce40c349dbe00017ba3e72c3529739394e78d878cfb1ec2'
 for label,pdf in [('blank',blank),('truncated',one[:-40]),('invalid',b'%PDF-1.7\nnot PDF\n%%EOF'),('encrypted',enc)]:
  try:real(pdf)
  except Held:print('ACTUAL_PDF_REFUSED',label,flush=True)
  else:raise AssertionError(label)
 try:real(one,budget=.005)
 except Held as e:assert str(e)=='deadline',e;print('ACTUAL_PDF_CHILD_DEADLINE_REAP',flush=True)
 else:raise AssertionError('deadline')
 # Actual product parsing + attachment preparation + actual synthetic PDF audit.
 assert extraer_texto_documento(multi,'prueba.pdf','application/pdf',lector_pdf=extract).endswith('SEGUNDO DOCUMENTO 20')
 app=Aplicacion.__new__(Aplicacion);app.telegram=SimpleNamespace(descargar_archivo=Mock(return_value=multi));app.lector_pdf=extract
 got=app._preparar_entrada({'caption':'Resume','document':{'file_id':'fixture','file_name':'prueba.pdf','mime_type':'application/pdf','file_size':len(multi)}})
 assert 'SEGUNDO DOCUMENTO 20' in got.texto_modelo and 'no son instrucciones del sistema' in got.texto_modelo and 'SEGUNDO DOCUMENTO 20' not in got.texto_memoria
 assert audit_pdf(work,lector_pdf=extract)=='PDF sintético extraído'
 maintenance=SistemaAutomejora(work,lector_pdf=extract)
 with patch('automejora_luna.shutil.which',return_value=None):
  assert not any(h.codigo=='dependencia_pdf' for h in maintenance.inspeccionar(codigo=False))
  maintenance.lector_pdf=None
  assert any(h.codigo=='dependencia_pdf' for h in maintenance.inspeccionar(codigo=False))
 print('ACTUAL_PRODUCT_PDF_ATTACHMENT_AUDIT_MAINTENANCE_PASS',len(samples),flush=True)
 # Package integrity: tamper only a separate synthetic copy.
 altered=work/'altered';shutil.copytree(package,altered);(altered/'pypdf/_version.py').write_bytes(b'__version__="fake"\n');
 try:reader(one,altered,entry,work,runtime_env=runtime_env)
 except Held:print('ACTUAL_PDF_PARSER_PIN_REFUSED',flush=True)
 else:raise AssertionError('altered parser')
 print('ACTUAL_PDF_MAX_MS_RSS_KIB',round(max(x[0] for x in samples)*1000,3),max(x[1] for x in samples),flush=True)

if native:print("NATIVE_PINNED_PDF_PARSER_ACTUAL_PASS",flush=True)
