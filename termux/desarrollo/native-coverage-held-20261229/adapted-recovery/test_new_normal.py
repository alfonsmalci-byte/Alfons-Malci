import os,sys,pathlib,time,hashlib,json
root=pathlib.Path.home()
assert root.name.startswith('luna-old-normal-home.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation blocked: '+event)
sys.addaudithook(deny);sys.path.insert(0,str(pathlib.Path(__file__).parent))
import adaptive_managed_maintenance_qa as mp
import adaptive_code_transaction_qa as code
import adaptive_identity_profile_qa as ap
assert len(sys.argv)==2
policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,sys.argv[1],code.PACKAGE_PIN)
assert ap.verify_managed_policy(policy)
with mp.verified_imports(policy) as finder:
    import telegram_luna as t
    assert pathlib.Path(t.__file__).parent==root
    assert hashlib.sha256(pathlib.Path(t.__file__).read_bytes()).hexdigest()=='1a6c138bae69371cb35859ee44323f43f2194dd3bbead76e2e3944a767fca684'
    assert t.OFFSET_FILE.read_text()=='501'
    token='1:QA_SYNTHETIC';owner=10001
    t.cargar_env=lambda:{'TELEGRAM_TOKEN':token}
    ops=[];sent=[];poll=0
    def sink(url,*,metodo,cuerpo,timeout):
        global poll
        op=url.rsplit('/',1)[1];ops.append(op)
        assert url.startswith('https://api.telegram.org/bot'+token+'/')
        if op=='getMe':return {'ok':True,'result':{'id':42,'username':'synthetic_qa','is_bot':True}}
        if op=='getWebhookInfo':return {'ok':True,'result':{'url':'','pending_update_count':0}}
        if op=='getMyCommands':return {'ok':True,'result':[{'command':'estado','description':'Estado de Luna'},{'command':'ayuda','description':'Ayuda breve'}]}
        if op=='sendMessage':
            assert cuerpo['chat_id']==owner;sent.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}
        if op=='getUpdates':
            poll+=1
            if poll<=4:
                if poll==1:assert 'offset' not in cuerpo and not sent
                else:assert cuerpo['offset']==501+poll
                if poll==2:assert len(sent)==1 and '20' in sent[0]
                return {'ok':True,'result':[{'update_id':502+i,'message':{'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':76+i,'date':int(time.time()),'text':text}} for i,text in enumerate(['/calcular 10*4/2','/aprender ano del proyecto => Anatomía','/consultar_recuerdo año del proyecto','/consultar_recuerdo ano del proyecto']) if i==poll-1]}
            assert cuerpo['offset']==506
            if 'QA_PAUSE' in globals():QA_PAUSE()
            raise KeyboardInterrupt
        if op=='sendChatAction':return {'ok':True,'result':True}
        raise AssertionError(op)
    oldbot=t.TelegramBot.__init__;t.TelegramBot.__init__=lambda self,token:oldbot(self,token,solicitante=sink)
    oldworker=t.ingresos.IncomeWorker.__init__
    t.ingresos.IncomeWorker.__init__=lambda self,*a,**kw:oldworker(self,*a,path=root/'income.sqlite3',loader=lambda:[],**kw)
    # Bounded synthetic diagnostic: only typed exceptions from verification
    # helpers, never chat payload, token, or provider data.
    def trace(frame,event,arg):
        if event=='exception' and getattr(arg[0], '__module__','').startswith(('adaptive_','luna_')) and getattr(arg[0], '__name__','') in ('Held','PolicyHeld'):
            print('QA_HELD_TRACE',frame.f_code.co_name,str(arg[1])[:100],file=sys.stderr,flush=True)
        return trace
    sys.settrace(trace)
    try:t.ejecutar()
    except KeyboardInterrupt:pass
    finally:sys.settrace(None)
    assert len(sent)==4 and '20' in sent[0] and t.OFFSET_FILE.read_text()=='506', (sent,ops,t.OFFSET_FILE.read_text())
    assert 'guardado' in sent[1] and 'Fecha 2025' in sent[2] and 'Anatomía' in sent[3],sent
    assert 'Anatomía' not in sent[2] and 'Fecha 2025' not in sent[3]
    data=json.loads((root/'recuerdos_luna.json').read_text())
    assert data['recuerdos']==['Conservar nota de prueba'] and data['extra']=='conservar' and len(data['aprendizajes'])==2
    assert data['aprendizajes'][0]['historial']==[] and data['aprendizajes'][0]['respuesta']=='Fecha 2025' 
    assert t.OWNER_FILE.read_bytes()==b'10001\n' and 'deleteWebhook' not in ops
    # Exercise actual daily backup entry after normal Telegram shutdown.
    import luna_recuperacion_datos as b
    from automejora_luna import SistemaAutomejora
    a=SistemaAutomejora(root)
    before={n:(root/n).read_bytes() for n in b.DELIVERY}
    state=a.snapshot_memoria()
    slot=next(a.backups.glob('memoria-*'))
    assert state["pendientes"]==0 and state["confirmadas"]>=5,state
    assert {n:(slot/n).read_bytes() for n in b.DELIVERY}==before
    assert {n:(root/n).read_bytes() for n in b.DELIVERY}==before
    assert b.comprobar_diario(root,slot)==state
    good,errors,missing=b.ensayar(root)
    assert good==state["confirmadas"] and errors==missing==0,(good,errors,missing,state)
    print('ACTUAL_DAILY_BACKUP_AFTER_NORMAL_ENTRY',state,flush=True)
    assert 'telegram_luna.py' in finder.loaded and not set(finder.loaded)&set(policy.preserved)
    assert ap.verify_managed_policy(policy)
    print('NEW206_ACTUAL_PROCESS_ENTRY_FROM_SWITCHED_ROOT_CALC20_MEMORY_DISTINCT_CURSOR506_PASS')
