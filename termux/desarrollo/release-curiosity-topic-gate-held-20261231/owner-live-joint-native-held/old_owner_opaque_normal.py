import os,sys,pathlib,time,threading,hashlib,fcntl,json
stage=pathlib.Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];root=pathlib.Path.home()/'luna'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and root.parent.name=='home' and root.parent.parent.name.startswith('luna-runsv-bank-native-held.') and stage==root and mode=='normal'
def deny(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)):
        name=os.path.basename(os.fsdecode(args[0]));assert not (name.startswith('opaque_') and name.endswith(('.py','.sh','.txt','.md'))),'OPAQUE_OPEN_FORBIDDEN'
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation blocked: '+event)
sys.addaudithook(deny);sys.path.insert(0,str(stage))
import telegram_luna as t
import luna_autoconfiguracion as conf
assert hashlib.sha256(pathlib.Path(t.__file__).read_bytes()).hexdigest()=='b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808'
assert t.ROOT==root and t.LOCK_FILE==root/'.luna_telegram.lock' and t.OFFSET_FILE==root/'memoria_telegram_offset.json' and t.OWNER_FILE==root/'.telegram_owner'
# Exact old product is imported only from this disposable public synthetic root.
def put(p,b):
    p.write_bytes(b);p.chmod(0o600)
owner=10001;token='1:QA_SYNTHETIC'
if mode!='resume':
    put(t.OWNER_FILE,b'10001\n');put(t.OFFSET_FILE,b'499')
    put(root/'memoria_telegram.json',b'{"10001":[{"role":"user","content":"synthetic"}]}')
else:
    assert t.OWNER_FILE.read_bytes()==b'10001\n' and t.OFFSET_FILE.read_text()=='501'
initial=501 if mode=='resume' else 499
update=502 if mode=='resume' else 500
final=update+1
calc='10*4/2' if mode=='resume' else '17+35*2'
answer='20' if mode=='resume' else '87'
history=(root/'memoria_telegram.json').read_bytes()
owner_init=t.Propietario.__init__
t.Propietario.__init__=lambda self,ruta=None:owner_init(self,t.OWNER_FILE if ruta is None else ruta)
load=t.cargar_offset;save=t.guardar_offset
t.cargar_offset=lambda ruta=None:load(t.OFFSET_FILE if ruta is None else ruta)
t.guardar_offset=lambda cursor,ruta=None:save(cursor,t.OFFSET_FILE if ruta is None else ruta)
t.cargar_env=lambda:{'TELEGRAM_TOKEN':token,'LUNA_PROVIDERS':'gemini','GEMINI_API_KEY':'QA_SYNTHETIC'}
health_entered=threading.Event();health_release=threading.Event();health_completed=threading.Event()
stop=threading.Event();done=threading.Event();empty=threading.Event()
health_samples=[];sondas=[];calls=[];messages=[];vigs=[];errors=[]
oldinit=t.Vigilante.__init__
def init_vig(self,*a,**kw):
    oldinit(self,*a,**kw);vigs.append(self)
    if mode in ('normal','resume'):self.intervalo=0.1
t.Vigilante.__init__=init_vig
def health(self):
    health_entered.set()
    if mode=='blocked':
        if not health_release.wait(20):raise AssertionError('no release')
    health_samples.append(1)
    return {'gemini':(len(health_samples)<3,'synthetic healthy' if len(health_samples)<3 else 'synthetic failure')}
t.MotorIA.comprobar_salud=health
def sonda(*a):
    sondas.append(1);health_completed.set()
conf.sonda_periodica=sonda
polls=0;empty_proof=[]
def sink(url,*,metodo,cuerpo,timeout):
    global polls
    assert url.startswith('https://api.telegram.org/bot'+token+'/')
    op=url.rsplit('/',1)[1];calls.append(op)
    if op=='getMe':return {'ok':True,'result':{'id':42,'username':'synthetic_qa','is_bot':True}}
    if op=='deleteWebhook':assert cuerpo=={'drop_pending_updates':False};return {'ok':True,'result':True}
    if op=='sendMessage':
        assert cuerpo['chat_id']==owner;messages.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(messages),'chat':{'id':owner}}}
    if op=='sendChatAction':return {'ok':True,'result':True}
    if op=='getUpdates':
        polls+=1
        if polls==1:
            assert cuerpo['offset']==initial and not messages
            return {'ok':True,'result':[{'update_id':update,'message':{'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':72,'date':int(time.time()),'text':'/calcular '+calc}}]}
        if polls==2:
            assert cuerpo['offset']==final and t.OFFSET_FILE.read_text()==str(final)
            empty_proof.append({'offset':final,'result':[]});empty.set();return {'ok':True,'result':[]}
        assert cuerpo['offset']==final
        if not stop.wait(35 if 'QA_PAUSE' in globals() else 20):raise AssertionError('not stopped')
        raise KeyboardInterrupt
    raise AssertionError('unexpected transport '+op)
bot_init=t.TelegramBot.__init__
def init_bot(self,token):bot_init(self,token,solicitante=sink)
t.TelegramBot.__init__=init_bot
def run():
    try:t.ejecutar()
    except KeyboardInterrupt:pass
    except BaseException as e:errors.append(repr(e))
    finally:done.set()
def held():
    fd=os.open(t.LOCK_FILE,os.O_RDWR|os.O_NOFOLLOW)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
        return False
    finally:os.close(fd)
service=threading.Thread(target=run,daemon=True);service.start()
try:
    assert empty.wait(35 if 'QA_PAUSE' in globals() else 5),(errors,calls,messages)
    assert held() and empty_proof==[{'offset':final,'result':[]}]
    assert len(messages)==1 and answer in messages[0],(messages,errors)
    if mode=='resume' and 'QA_PAUSE' in globals():QA_PAUSE()
    assert health_entered.wait(12)
    if mode in ('normal','resume'):
        limit=time.monotonic()+3
        while len(messages)<2 and time.monotonic()<limit:time.sleep(.02)
        assert len(health_samples)>=3 and len(messages)==2 and 'dejó de autenticar' in messages[1],(health_samples,messages)
        time.sleep(.25);assert len(messages)==2
        stop.set();assert done.wait(5) and not held() and not vigs[0]._thread.is_alive()
        assert t.OWNER_FILE.read_bytes()==b'10001\n' and (root/'memoria_telegram.json').read_bytes()==history and t.OFFSET_FILE.read_text()==str(final)
        put(root/'old-closure-receipt.json',json.dumps({'cursor':final,'empty':empty_proof==[{'offset':final,'result':[]}],'closed':not vigs[0]._thread.is_alive(),'owner_sha256':hashlib.sha256(t.OWNER_FILE.read_bytes()).hexdigest(),'history_sha256':hashlib.sha256(history).hexdigest(),'cursor_sha256':hashlib.sha256(t.OFFSET_FILE.read_bytes()).hexdigest(),'bot':42},sort_keys=True).encode())
        print(f'OWNER_LAYOUT_OLD112_ACTUAL_NORMAL_ENTRY_CALC{answer}_EMPTY_CURSOR{final}_HEALTH_SILENT_FAILURE_NOTICE_JOINED_PASS')
    else:
        stop.set();assert done.wait(5) and not held() and vigs[0]._thread.is_alive()
        assert not health_completed.is_set()
        print('OLD112_ACTUAL_NORMAL_ENTRY_UNSAFE_SHUTDOWN_LOCK_RELEASED_WITH_HEALTH_IN_FLIGHT_HOLD')
    assert calls[:2]==['getMe','deleteWebhook'] and not errors
finally:
    stop.set();health_release.set();service.join(5)
    for v in vigs:v._thread.join(5)
