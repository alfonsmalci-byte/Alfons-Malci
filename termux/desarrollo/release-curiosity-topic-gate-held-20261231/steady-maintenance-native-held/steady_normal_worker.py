"""Held QA only: actual existing product entry, synthetic local transport."""
import sys,os,stat,hashlib,types,json,time,subprocess
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
root,base,bundle,here,service=map(Path,sys.argv[1:6])
keypin,receiptpin,helperpin=sys.argv[6:9]
assert len(sys.argv)==9 and Path.home()==root and not (root/'.env').exists()
assert service.parent==base and service.name in ('steady-telegram','steady-telegram-rival')
def sha(b):return hashlib.sha256(b).hexdigest()
# Same immutable QA helper read via verified bootstrap; no ambient product imports.
p=here/'transition_steady_held.py'
fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
try:
 st=os.fstat(fd);assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1 and st.st_size<=65536
 with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
 end=os.fstat(fd);assert len(raw)==st.st_size and sha(raw)==helperpin and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns)
finally:os.close(fd)
sm=types.ModuleType('steady_normal_helper');sm.__file__=str(p);exec(compile(raw,str(p),'exec',dont_inherit=True),sm.__dict__)
try:
 sm.scopes(root,base,bundle,here)
 # Recover only the existing synthetic encrypted fixture key, not from home.
 ident=Path(sm.snapshot(bundle/'synthetic-identity-ref',4096).decode())
 sm.require(ident.name=='identity.txt' and ident.parent.name.startswith('luna-recovery-identity-qa.') and ident.parent.parent==bundle.parent,'identity scope')
 sm.directory_id(ident.parent);sm.require(0<len(sm.snapshot(ident,4096))<=4096,'identity fixture')
 prefix=here.parent/'runtime';age=prefix/'bin/age'
 sm.require(Path(os.environ['PREFIX'])==prefix and Path(sys.executable).resolve().parent==prefix/'bin','runtime')
 enc=sm.snapshot(bundle/'synthetic-recovery.age',8192)
 child=subprocess.run([str(age),'-d','-i',str(ident)],input=enc,capture_output=True,timeout=20,env=dict(os.environ))
 sm.require(child.returncode==0 and len(child.stdout)==32 and sha(child.stdout)==keypin,'synthetic key custody')
 key=child.stdout;del child
 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise sm.Held('network or child forbidden')
 sys.addaudithook(deny)
 with sm.lease(root,base,bundle,here,key,keypin,receiptpin,telegram=True) as (doc,mp,code,ap,check):
  policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,doc['policy'],code.PACKAGE_PIN)
  assert ap.verify_managed_policy(policy)
  print('STEADY_NORMAL_ADMITTED_BEFORE_PRODUCT',flush=True)
  with mp.verified_imports(policy) as finder:
   import telegram_luna as t
   assert Path(t.__file__).parent==root
   assert sha(Path(t.__file__).read_bytes())=='3ac6195cc8a6056a8288770b62b3a8fb5a858c32b57f2c2b658e8c8db584287d'
   # Mutable cursor is read only AFTER admission as product state, never a receipt pin.
   start=int(t.OFFSET_FILE.read_text());assert start in (501,504)
   token='1:QA_SYNTHETIC';owner=10001
   fixture_date=int(sm.snapshot(base/'steady-synthetic-date',20).decode());assert 0<=int(time.time())-fixture_date<300
   t.cargar_env=lambda:{'TELEGRAM_TOKEN':token}
   sent=[];poll=[0];ops=[]
   def sink(url,*,metodo,cuerpo,timeout):
    op=url.rsplit('/',1)[1];ops.append(op)
    assert url.startswith('https://api.telegram.org/bot'+token+'/')
    if op=='getMe':return {'ok':True,'result':{'id':42,'username':'synthetic_qa','is_bot':True}}
    if op=='getWebhookInfo':return {'ok':True,'result':{'url':'','pending_update_count':0}}
    if op=='getMyCommands':return {'ok':True,'result':[{'command':'estado','description':'Estado de Luna'},{'command':'ayuda','description':'Ayuda breve'}]}
    if op=='sendMessage':
     assert cuerpo['chat_id']==owner;sent.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}
    if op=='sendChatAction':return {'ok':True,'result':True}
    if op=='getUpdates':
     poll[0]+=1;n=poll[0]
     def update(uid,text):
      msg={'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':uid,'date':fixture_date,'text':text}
      return {'ok':True,'result':[{'update_id':uid,'message':msg}]}
     if n==1:
      assert 'offset' not in cuerpo and not sent
      if start==504:return update(503,'/calcular 10*4/2')
     if start==504 and n==2:
      assert cuerpo['offset']==504 and not sent and int(t.OFFSET_FILE.read_text())==504
      print('STEADY_NORMAL_DUPLICATE_PREVIOUS_TURN_NOT_REPEATED',flush=True)
     turn=n-(1 if start==504 else 0)
     if turn>1:assert cuerpo['offset']==start+turn
     if turn<=2:return update(start+turn,['/version','/calcular 10*4/2'][turn-1])
     assert len(sent)==2 and '8.0.44' in sent[0] and '20' in sent[1] and int(t.OFFSET_FILE.read_text())==start+3
     check()
     print('STEADY_NORMAL_ACTUAL_POLL',start,start+3,flush=True)
     stop=time.monotonic()+150;release=service/'release'
     while not release.exists():
      assert time.monotonic()<stop;time.sleep(.025)
     assert sm.snapshot(release,8)==b'RELEASE\n';check()
     raise KeyboardInterrupt
    raise AssertionError(op)
   bot=t.TelegramBot.__init__;t.TelegramBot.__init__=lambda self,token:bot(self,token,solicitante=sink)
   worker=t.ingresos.IncomeWorker.__init__;t.ingresos.IncomeWorker.__init__=lambda self,*a,**kw:worker(self,*a,path=root/'income.sqlite3',loader=lambda:[],**kw)
   try:t.ejecutar()
   except KeyboardInterrupt:pass
   assert len(sent)==2 and int(t.OFFSET_FILE.read_text())==start+3 and ops.count('getMe')==1
  check()
  print('STEADY_NORMAL_PRODUCT_FINISHED',start,start+3,flush=True)
except (sm.Held,PermissionError,FileNotFoundError) as err:
 print('STEADY_NORMAL_HELD',str(err),flush=True);sys.exit(2)
