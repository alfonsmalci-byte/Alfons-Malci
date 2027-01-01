"""Actual new Telegram product via admitted owner-shaped role; synthetic transport only."""
import os,sys,time,hashlib,importlib
from pathlib import Path
import adaptive_managed_maintenance_qa as mp

def run(policy,check,release):
 root=policy.root;assert root==Path.home()/'luna' and root.parent.parent.name.startswith('luna-runsv-bank-native-held.')
 # The old source has exited; no external socket, credentials, or child.
 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation forbidden '+event)
 sys.addaudithook(deny)
 with mp.verified_imports(policy):
  assert policy.extra_modules=={'cerebro_local_luna'}|{f'opaque_extra_{i}' for i in range(7)}
  for name in sorted(policy.extra_modules):
   try:importlib.import_module(name)
   except ImportError as e:assert str(e)=='preserved module is inert'
   else:raise AssertionError('unmanaged module executed')
  print('OPAQUE_ACTUAL_TELEGRAM_EIGHT_PRESERVED_PYTHON_IMPORTS_REFUSED',flush=True)
  import telegram_luna as t
  assert Path(t.__file__).parent==root and t.ROOT==root and t.OFFSET_FILE==root/'memoria_telegram_offset.json'
  assert hashlib.sha256(Path(t.__file__).read_bytes()).hexdigest()=='3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d'
  start=int(t.OFFSET_FILE.read_text());assert start in (123,126)
  token='71:'+'s'*35;owner=86420;date=int((release/'qa-message-date').read_text());assert 0<=int(time.time())-date<300
  assert t.cargar_env().get('TELEGRAM_TOKEN')==token
  sent=[];ops=[];poll=[0]
  def sink(url,*,metodo,cuerpo,timeout):
   assert url.startswith('https://api.telegram.org/bot'+token+'/');op=url.rsplit('/',1)[1];ops.append(op)
   if op=='getMe':return {'ok':True,'result':{'id':71,'username':'synthetic_qa','is_bot':True}}
   if op=='getWebhookInfo':return {'ok':True,'result':{'url':'','pending_update_count':0}}
   if op=='getMyCommands':return {'ok':True,'result':[{'command':'estado','description':'Estado de Luna'},{'command':'ayuda','description':'Ayuda breve'}]}
   if op=='sendMessage':
    assert cuerpo['chat_id']==owner;sent.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}
   if op=='sendChatAction':return {'ok':True,'result':True}
   if op=='getUpdates':
    poll[0]+=1;n=poll[0]
    def update(uid,text):return {'ok':True,'result':[{'update_id':uid,'message':{'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':uid,'date':date,'text':text}}]}
    if n==1:
     assert 'offset' not in cuerpo and not sent
     if start==126:return update(125,'/calcular 10*4/2')
    if start==126 and n==2:
     assert cuerpo['offset']==126 and not sent and int(t.OFFSET_FILE.read_text())==126
     print('OWNER_IDENTITY_NEW_TELEGRAM_REPLAY_NOT_REPEATED',flush=True)
    turn=n-(1 if start==126 else 0)
    if turn>1:assert cuerpo['offset']==start+turn
    if turn<=2:return update(start+turn,['/version','/calcular 10*4/2'][turn-1])
    assert len(sent)==2 and '8.0.44' in sent[0] and '20' in sent[1] and int(t.OFFSET_FILE.read_text())==start+3
    assert check();print('OWNER_IDENTITY_NEW_TELEGRAM_ACTUAL_POLL',start,start+3,flush=True)
    stop=time.monotonic()+180;mark=release/'qa-telegram-release'
    while not mark.exists():
     assert time.monotonic()<stop;time.sleep(.025)
    assert mark.read_bytes()==b'RELEASE\n' and check();raise KeyboardInterrupt
   raise AssertionError(op)
  bot=t.TelegramBot.__init__;t.TelegramBot.__init__=lambda self,token:bot(self,token,solicitante=sink)
  worker=t.ingresos.IncomeWorker.__init__;t.ingresos.IncomeWorker.__init__=lambda self,*a,**kw:worker(self,*a,path=root/'income.sqlite3',loader=lambda:[],**kw)
  try:t.ejecutar()
  except KeyboardInterrupt:pass
  assert len(sent)==2 and int(t.OFFSET_FILE.read_text())==start+3 and ops.count('getMe')==1
 assert check();print('OWNER_IDENTITY_NEW_TELEGRAM_PRODUCT_FINISHED',start,start+3,flush=True)
