"""Actual Termux app UID, x86_64 QA worker, pinned public model/fixtures only.
The production ARM64 selector is deliberately NOT changed or emulated by a fake ABI.
For the Telegram route test only the architecture selection is replaced by a call
through the real detector/resource guard using this exact x86_64 QA build.
"""
import hashlib,os,pathlib,sys,tempfile,time,resource
from unittest.mock import Mock,patch
import luna_objetos_local as obj
import telegram_luna as tl
from test_telegram_luna import _aplicacion_falsa
ROOT=pathlib.Path(sys.argv[1]).resolve(strict=True)
WORKER='93fe55af06ff845086f4af2a0a5045538731d6f9fdcfcc5a74c82c6ca441dbf0'
RUNTIME='d2f52d67e8c27c999d13ada4f2edd9b7d8aab5e8cf0afe59c825f01b990ea767'
assert os.getuid()>=10000 and sys.version_info[:3]==(3,14,11) and os.uname().machine=='x86_64'
assert hashlib.sha256((ROOT/'objeto_worker').read_bytes()).hexdigest()==WORKER
assert hashlib.sha256((ROOT/'libonnxruntime.so').read_bytes()).hexdigest()==RUNTIME
assets=obj.Assets(ROOT,WORKER,RUNTIME,encoded=True)
assert obj._validated(assets),'actual app UID asset guard rejected pinned assets'
print('TERMUX_OBJECT_UID_ASSET_GUARD_PASS','available_kib',obj._available(),flush=True)
def detect(data):
 start=time.monotonic();result=obj.detectar(data,assets);return result,round(time.monotonic()-start,3)
for name,expected in [('coffee.png',('taza',)),('chelsea.png',('gato',)),('clock_motion.png',()),('brick.png',())]:
 data=(ROOT/'images'/name).read_bytes();r,sec=detect(data)
 print('TERMUX_OBJECT_UID_ACTUAL',name,r.state,r.labels,'seconds',sec,flush=True)
 assert r.labels==expected and r.state==('detected' if expected else 'none'),name
bad=(ROOT/'images'/'coffee.png').read_bytes()[:24];r,sec=detect(bad)
assert r.state in ('invalid','unavailable') and not r.labels
print('TERMUX_OBJECT_UID_INVALID_NO_LABEL_PASS',flush=True)
# The production selector does not claim x86_64 support; do not mock uname/PREFIX.
assert obj.detectar_instalado((ROOT/'images'/'coffee.png').read_bytes(),ROOT) is None
print('TERMUX_OBJECT_PRODUCTION_ARM_SELECTOR_UNCHANGED',flush=True)
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d);motor=Mock(modo_motor='nube');motor.responder.side_effect=AssertionError('unexpected model');motor.responder_imagen.side_effect=AssertionError('unexpected model')
 app=_aplicacion_falsa(motor);image=(ROOT/'images'/'coffee.png').read_bytes();app.telegram.descargar_archivo=Mock(return_value=image)
 app.memoria_chat.obtener=Mock(return_value=[{'role':'user','content':'synthetic private data'}]);calls=[]
 def real_seam(data,chat_root):
  assert data==image and chat_root==root
  r,sec=detect(data);calls.append((r.state,r.labels,sec));return r
 photo={'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'message_id':100,'photo':[{'file_id':'SYNTH-public-coffee','file_size':len(image),'width':600,'height':400}],'caption':'Que ves en la foto'}
 follow={'chat':{'id':1,'type':'private'},'from':{'id':1,'is_bot':False},'message_id':101,'text':'Lo puedes ver la foto que te mande'}
 with patch.object(tl,'ROOT',root),patch.object(tl,'detectar_instalado',side_effect=real_seam) as seam,patch.object(tl,'buscar_contexto',side_effect=AssertionError('unexpected web')):
  for msg in (photo,follow):
   app.manejar(msg);out=app.telegram.enviados[-1][1]
   assert 'Posibles objetos detectados localmente: taza' in out and 'no una descripción completa' in out,out[:250]
  assert seam.call_count==2
 motor.responder.assert_not_called();motor.responder_imagen.assert_not_called();app.memoria_chat.obtener.assert_not_called();assert app.memoria_chat.guardado is None
 assert all(state=='detected' and labels==('taza',) for state,labels,_ in calls)
 print('TERMUX_OBJECT_UID_REAL_HANDLER_TWO_PASS',calls,'parent_rss_kib',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
print('TERMUX_OBJECT_UID_FOUR_IMAGES_AND_HANDLER_PASS',flush=True)
