"""Read three fixed official docs, then exercise the actual local Telegram handler on their bytes.
No Telegram credentials, real user text, model, provider, or follow-on actions.
"""
import hashlib,json,sys,time
from pathlib import Path
from unittest.mock import Mock,patch
from luna_navegacion import descargar_publico
from luna_web_real import leer_pagina
from test_telegram_luna import _aplicacion_falsa
CASES=[('zipfile','zipfile.ZipFile.testzip','CRC','cómo compruebo la integridad sin extraer'),('zipfile','zipfile.ZipFile.namelist','nombre','qué método lista nombres'),('sqlite3','sqlite3.Connection.backup','clientes','cómo hago copia mientras otros acceden'),('pathlib','pathlib.Path.mkdir','exist_ok','crear carpeta y padres sin fallar'),('zipfile','zipfile.ZipFile.getinfo','nombre','metadatos de un miembro'),('sqlite3','sqlite3.Cursor.executescript','sentencias','ejecutar varias sentencias'),('pathlib','pathlib.Path.resolve','simbólicos','ruta absoluta y enlaces simbólicos'),('pathlib','pathlib.Path.read_text','cadena','leer contenido de archivo como texto'),('sqlite3','sqlite3.Connection.rollback','transacción','deshacer una transacción'),('pathlib','pathlib.Path.readlink','simbólico','destino enlace simbólico')]
BASE='https://docs.python.org/es/3.14/library/'
def main():
 pages={}; fixture_dir=Path(sys.argv[1]) if len(sys.argv)==2 else None
 for module in sorted({c[0] for c in CASES}):
  url=BASE+module+'.html';start=time.monotonic()
  if fixture_dir is None:
   final,raw=descargar_publico(url)
   assert final==url,(final,url)
   mode='NATIVE_HTTPS'
  else:
   raw=(fixture_dir/(module+'.html')).read_text();mode='RETRIEVED_HTML_FIXTURE'
  assert 1000<len(raw.encode())<=2*1024*1024
  pages[module]=raw
  print(mode,module,'sha256',hashlib.sha256(raw.encode()).hexdigest(),'bytes',len(raw.encode()),'seconds',round(time.monotonic()-start,3),flush=True)
 for module,anchor,marker,query in CASES:
  url=BASE+module+'.html#'+anchor;motor=Mock();app=_aplicacion_falsa(motor)
  with patch('luna_navegacion.descargar_publico',return_value=(url,pages[module])) as transport:
   app.manejar({'chat':{'id':1,'type':'private'},'text':'abre '+url+' | '+query})
  transport.assert_called_once_with(url);motor.responder.assert_not_called()
  out=app.telegram.enviados[-1][1]
  assert 'Definición documental localizada: '+anchor in out,(anchor,out[:200])
  assert marker.casefold() in out.casefold(),anchor
  assert 'No ejecutada.' in out and url in out,anchor
  print('DOCUMENT_ANCHOR_ACTUAL_HANDLER_PASS',anchor,flush=True)
 print('DOCUMENT_ANCHOR_10_ACTUAL_HANDLER_PASS',mode,flush=True)
 if fixture_dir is None:
  url=BASE+'zipfile.html#zipfile.ZipFile.testzip'
  p=leer_pagina(url,'integridad del ZIP')
  assert p['url']==url and p.get('ancla_estado')=='definicion_verificada' and 'CRC' in p['texto']
  print('DOCUMENT_ANCHOR_DIRECT_NATIVE_HTTPS_PASS',flush=True)
if __name__=='__main__':main()
