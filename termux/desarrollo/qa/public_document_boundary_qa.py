"""Fixed real public bytes, actual Telegram handler, synthetic transport; no generation."""
import hashlib
from unittest.mock import Mock,patch
from luna_navegacion import descargar_publico
from luna_web_real import leer_pagina,presentar_pagina
from test_telegram_luna import _aplicacion_falsa
BASE='https://docs.python.org/es/3.14/library/'
PINS={'zipfile':'67b4036b7ce148224789b12fc6904a6a69beed0b925f749e3137f9540d0c341e','pathlib':'c7212935136d16c008b76e7faa63a9d1126608f931358b381139ce15f37029d1'}
LIMIT='no una solución comprobada a tu pregunta'
ABSTAIN='No tengo una respuesta verificada a tu pregunta'
PAGES={}
for mod,sha in PINS.items():
 url=BASE+mod+'.html';final,raw=descargar_publico(url)
 assert final==url and hashlib.sha256(raw.encode()).hexdigest()==sha
 PAGES[mod]=raw;print('DOCUMENT_BOUNDARY_NATIVE_HTTPS',mod,sha,flush=True)
CASES=[('pathlib','pathlib.Path.mkdir','¿Cómo creo una carpeta con padres ausentes sin fallar si ya existe?','mkdir'),('zipfile','zipfile.ZipFile.namelist','¿Esta referencia documenta cómo subir archivos a Google Drive?','irrelevante'),('zipfile','zipfile.ausente.qa','¿Cómo verifico un ZIP sin extraer?','ausente')]
for mod,anchor,question,kind in CASES:
 url=BASE+mod+'.html#'+anchor;motor=Mock();app=_aplicacion_falsa(motor)
 with patch('luna_navegacion.descargar_publico',return_value=(url,PAGES[mod])) as transport:
  app.manejar({'chat':{'id':1,'type':'private'},'text':'abre '+url+' | '+question})
 transport.assert_called_once_with(url);motor.responder.assert_not_called();out=app.telegram.enviados[-1][1]
 assert url in out and 'No ejecuté ninguna acción sugerida' in out
 if kind=='mkdir':
  assert LIMIT in out and 'Definición documental localizada: '+anchor in out and 'exist_ok es verdadero' in out and 'exist_ok=False' not in out
 elif kind=='irrelevante':
  assert LIMIT in out and 'Definición documental localizada: '+anchor in out and 'Google Drive' not in out
 else:
  assert ABSTAIN in out and 'Definición documental localizada' not in out and 'Retorna una lista de miembros' not in out
 print('DOCUMENT_BOUNDARY_ACTUAL_HANDLER_PASS',kind,flush=True)
# The exact HTTPS path itself once, separate from the synthetic transport.
url=BASE+'pathlib.html#pathlib.Path.mkdir'
p=leer_pagina(url,CASES[0][2]);out=presentar_pagina(p)
assert p['url']==url and LIMIT in out and 'exist_ok es verdadero' in out
print('DOCUMENT_BOUNDARY_NATIVE_DIRECT_PASS',flush=True)
