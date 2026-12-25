"""Actual public worker and SQLite; fresh offline process recalls exact definitions.
No Telegram credentials, provider, real user text or user data.
"""
import hashlib,json,pathlib,sqlite3,sys
from contextlib import closing
from unittest.mock import Mock,patch
from test_telegram_luna import _aplicacion_falsa
from luna_web_avanzada import InvestigacionWeb
from luna_conocimiento import referencia_definicion
ROOT=pathlib.Path(sys.argv[2]).resolve()
CASES=[('https://docs.python.org/es/3.14/library/zipfile.html#zipfile.ZipFile.testzip','zipfile.ZipFile.testzip','CRC'),('https://docs.python.org/es/3.14/library/pathlib.html#pathlib.Path.mkdir','pathlib.Path.mkdir','exist_ok')]
def rows():
 with closing(sqlite3.connect(InvestigacionWeb(ROOT).ruta)) as db:return db.execute('SELECT id,informe FROM informes_web ORDER BY id').fetchall()
def save():
 w=InvestigacionWeb(ROOT);assert not w.ruta.exists();app=_aplicacion_falsa(Mock())
 with patch('telegram_luna.ROOT',ROOT):
  for i,(url,ident,marker) in enumerate(CASES+[CASES[0]],1):
   prefix='/navegar ' if i==2 else 'Guarda esta definición '
   text=prefix+url;entities=[{'type':'url','offset':len(prefix.encode('utf-16-le'))//2,'length':len(url)}]
   if i==2:entities.insert(0,{'type':'bot_command','offset':0,'length':8})
   app.manejar({'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'text':text,'entities':entities})
   out=app.telegram.enviados[-1][1]
   assert 'Definición documental leída de la fuente pública' in out and url in out and marker in out and 'Informe #'+str(1 if i==3 else i) in out,(ident,out[:180])
   print('DIRECT_REFERENCE_ACTUAL_WORKER_HANDLER_PASS',ident,flush=True)
 app.motor.responder.assert_not_called();r=rows();assert len(r)==2 and w.ruta.stat().st_mode&0o777==0o600
 with patch('telegram_luna.ROOT',ROOT),patch('luna_web_avanzada.InvestigacionWeb.ejecutar',side_effect=AssertionError('unexpected worker')) as work:
  app.manejar({'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'text':'Guarda la referencia '+CASES[0][0],'forward_origin':{'type':'user'}})
  assert 'No guardé ni abrí' in app.telegram.enviados[-1][1]
  app.manejar({'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'text':'/navegar '+CASES[0][0],'entities':[{'type':'text_link','offset':0,'length':8,'url':CASES[1][0]}]})
  assert 'No guardé ni abrí' in app.telegram.enviados[-1][1]
  work.assert_not_called()
 assert rows()==r;print('DIRECT_REFERENCE_UNTRUSTED_NO_WORKER_OR_MUTATION_PASS',flush=True)
 for (i,d),(url,ident,marker) in zip(r,CASES):
  v=referencia_definicion(json.loads(d));assert v and v[0]==url and v[1]==ident and marker in v[2]
  print('DIRECT_REFERENCE_ARCHIVE',i,ident,hashlib.sha256(d.encode()).hexdigest(),flush=True)
 (ROOT/'saved-reference-rows.json').write_text(json.dumps(r,ensure_ascii=False),encoding='utf-8')
 print('DIRECT_REFERENCE_TWO_REAL_PUBLIC_REPORTS_PASS',flush=True)
def recall():
 prior=[tuple(r) for r in json.loads((ROOT/'saved-reference-rows.json').read_text())];assert rows()==prior
 app=_aplicacion_falsa(Mock())
 with patch('telegram_luna.ROOT',ROOT),patch('luna_web_avanzada.subprocess.run',side_effect=AssertionError('unexpected worker')) as proc,patch('luna_navegacion.descargar_publico',side_effect=AssertionError('unexpected network')) as red:
  for url,ident,marker in CASES:
   app.manejar({'chat':{'id':1,'type':'private'},'text':'¿Qué es '+ident+'?'})
   out=app.telegram.enviados[-1][1];assert 'sin nueva consulta' in out and ident in out and url in out and marker in out,(ident,out[:180])
   print('DIRECT_REFERENCE_FRESH_OFFLINE_HANDLER_PASS',ident,flush=True)
  proc.assert_not_called();red.assert_not_called()
 app.motor.responder.assert_not_called();assert rows()==prior
 print('DIRECT_REFERENCE_FRESH_OFFLINE_TWO_PASS',flush=True)
if sys.argv[1]=='save':save()
elif sys.argv[1]=='recall':recall()
else:raise SystemExit('unknown mode')
