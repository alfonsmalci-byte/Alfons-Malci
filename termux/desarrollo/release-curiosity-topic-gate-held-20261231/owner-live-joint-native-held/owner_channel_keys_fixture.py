"""Actual owner-layout channel/key daemons; synthetic catalog, no keys or network."""
import os,sys,time,json,hashlib
from pathlib import Path
import adaptive_managed_maintenance_qa as mp

def run(policy,check,release,role):
 root=policy.root;home=Path.home();assert root==home/'luna' and home.parent.name.startswith('luna-runsv-bank-native-held.') and role in ('channel','keys')
 assert (root/'.env').read_bytes()==(b'SYNTHETIC_OWNER_ONLY=not-a-secret\nTELEGRAM_TOKEN=71:'+b's'*35+b'\n')
 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden '+event)
 sys.addaudithook(deny)
 real_sleep=time.sleep
 def wait():
  assert check();print('OWNER_ACTUAL_'+role.upper()+'_PRODUCT_LEASE',flush=True)
  until=time.monotonic()+120;marker=release/('qa-'+role+'-release')
  while not marker.exists():
   assert time.monotonic()<until;real_sleep(.025)
  assert marker.read_bytes()==b'RELEASE\n' and check()
 class EndCycle(BaseException):pass
 with mp.verified_imports(policy) as finder:
  if role=='channel':
   import luna_canal_observador as c
   assert Path(c.__file__).parent==root and hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()==policy.managed['luna_canal_observador.py'] and c.version_local(root)=='8.0.44'
   calls=[];returns=[];actual=c.revisar
   def read(url,limit):
    assert url==c.CATALOGO and limit==131072;calls.append(1);wait()
    return json.dumps({'canal':'luna-termux-1','schema':1,'versiones':[{'desde':'8.0.44','version':'8.0.45','commit':'a'*40,'sha256':'b'*64}]}).encode()
   def forbidden(*a,**kw):raise AssertionError('no download/install/notice')
   def review(r):
    assert Path(r)==root
    result=actual(r,leer=read,instalar=forbidden,avisar=forbidden,recursos=lambda:(True,{}));returns.append(result);return result
   def pause(seconds):
    assert seconds==900 and calls==[1] and returns==['disponible_sin_verificar'];raise EndCycle
   c.revisar=review;c.time.sleep=pause;sys.argv=[str(c.__file__),'--daemon']
   try:c.main()
   except EndCycle:pass
   else:raise AssertionError('observer daemon not reached interval')
   state=c.estado(root);assert state['version']=='8.0.44' and state['estado']=='disponible_sin_verificar' and state['aviso_pendiente']==''
   print('OWNER_ACTUAL_CHANNEL_UNVERIFIED_UPDATE_NOT_DOWNLOADED_OR_INSTALLED_PASS',flush=True)
  else:
   import gestor_keys_luna as k
   assert Path(k.__file__).parent==root and k.STATE_FILE==home/'.config/luna/estado_keys.json' and k.ENV_FILE==root/'.env'
   assert hashlib.sha256(Path(k.__file__).read_bytes()).hexdigest()==policy.managed['gestor_keys_luna.py']
   assert not k.STATE_FILE.exists();observed=[];actual=k.vigilar
   request_log=[];real_validate=k.validar_todas;synthetic_token='71:'+'s'*35
   class Reply:
    status=200
    def getcode(self):return 200
    def __enter__(self):return self
    def __exit__(self,*_):return False
    def read(self,n):assert n==8192;return b'{"ok":true,"result":{"id":71,"is_bot":true}}'
   def read_only_getme(req,*,timeout):
    assert req.get_method()=='GET' and req.full_url=='https://api.telegram.org/bot'+synthetic_token+'/getMe'
    request_log.append(1);return Reply()
   def validate(entorno):
    assert entorno.get('TELEGRAM_TOKEN')==synthetic_token
    return real_validate(entorno,abridor=read_only_getme)
   k.validar_todas=validate
   def no_notice(*a,**kw):raise AssertionError('no external key notice')
   k.enviar_telegram=no_notice
   def watch(*a,**kw):
    assert kw=={'notificar':True};result=actual(*a,**kw)
    assert set(result)==set(k.ORDEN) and result['telegram'].estado=='activa' and result['telegram'].configurada and all(v.estado=='no_configurada' and not v.configurada for n,v in result.items() if n!='telegram') and request_log==[1];observed.append(1);return result
   def pause(seconds):
    assert seconds==21600 and observed==[1];wait();raise EndCycle
   k.vigilar=watch;k.time.sleep=pause
   try:k.main(['servicio'])
   except EndCycle:pass
   else:raise AssertionError('key daemon not reached interval')
   rows=json.loads(k.STATE_FILE.read_bytes());assert rows['telegram']['estado']=='activa' and all(v['estado']=='no_configurada' for n,v in rows.items() if n!='telegram') and request_log==[1]
   assert (root/'.env').read_bytes()==(b'SYNTHETIC_OWNER_ONLY=not-a-secret\nTELEGRAM_TOKEN=71:'+b's'*35+b'\n')
   print('OWNER_ACTUAL_KEYS_SYNTHETIC_TELEGRAM_ONLY_NO_NETWORK_PASS',flush=True)
  assert not set(finder.loaded)&set(policy.preserved)
 assert check()
