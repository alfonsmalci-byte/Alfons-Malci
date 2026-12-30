import os,sys,pathlib,time,hashlib,json,tempfile,types,shutil
root=pathlib.Path.home();here=pathlib.Path(__file__).parent.resolve()
assert root.name.startswith('luna-old-normal-home.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(here))
import adaptive_managed_maintenance_qa as mp
import adaptive_code_transaction_qa as code
import adaptive_identity_profile_qa as ap
from pdf_binding_qa import bind as bind_pdf,known,CHILD_PIN,ReaderHeld
from ocr_binding_qa import bind_ocr,CHILD_PIN as OCR_CHILD_PIN,BINARY_PIN,MODELS_PIN
assert len(sys.argv)==2
policy_path=root/code.TXN/code.POLICY
policy=mp.ManagedPolicy.load(root,policy_path,sys.argv[1],code.PACKAGE_PIN)
assert ap.verify_managed_policy(policy)
lab=here.parent;authority=lab/'pdf-qa';package=lab/'pdf-parser';web_authority=lab/'web-qa'
runtime_env={'PREFIX':str(lab/'runtime'),'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX'],'LD_LIBRARY_PATH':os.environ['LD_LIBRARY_PATH'],'PATH':os.environ['PATH']}
assert runtime_env['LUNA_QA_APP_PREFIX']=='/data/data/com.termux/files/usr' and os.environ['PREFIX']==str(lab/'runtime') and os.getuid()>=10000
# No ambient loader or fixture from product root. Workflow pins each byte and
# independently bound stage authority is checked again by the launcher.
web_pin='2f43593758a2516efffd0ecf3cfe7e3dea97343da7e20ce2f3ec29f5fc532264'
web_mod=types.ModuleType('_pinned_web_binding');exec(compile(known(web_authority/'web_direct_binding_qa.py',web_pin,16384),'<web binding>','exec'),web_mod.__dict__)
pdf_entry=known(authority/'pdf_child_qa.py',CHILD_PIN,16384).decode('utf-8')
web_entry=known(web_authority/'web_direct_child_qa.py',web_mod.CHILD_PIN,16384).decode('utf-8')
fixture_mod=types.ModuleType('_pinned_pdf_fixture');exec(compile(known(authority/'pdf_fixture_qa.py','88e656345ec5723550604fe1ac3a0f0946022ff937ca04eca0f1c2dc0a37d669',16384),'<pdf fixture>','exec'),fixture_mod.__dict__)
pdf=fixture_mod.make_pdf([fixture_mod.content(b'PRICE 87 EUR')]);invalid=b'%PDF-1.7\ninvalid\n%%EOF'
work_obj=tempfile.TemporaryDirectory(prefix='luna-joint-reader-work-qa.',dir=lab)
work=pathlib.Path(work_obj.name);pdf_work=work/'pdf';web_work=work/'web';ocr_work=work/'ocr';ocr_models=work/'ocr-models';ocr_authority=lab/'ocr-qa'
for p in (pdf_work,web_work,ocr_work,ocr_models):p.mkdir(mode=0o700)
ocr_pins=json.loads(known(ocr_authority/'model-pins.json',MODELS_PIN,8192))
for n in ocr_pins:shutil.copyfile(lab/'ocr-models'/n,ocr_models/n)
ocr_entry=known(ocr_authority/'ocr_exec_qa.py',OCR_CHILD_PIN,16384).decode('utf-8');ocr_binary=lab/'runtime/bin/tesseract'
fixtures=json.loads((lab/'ocr-fixtures/manifest.json').read_text());photo=(lab/'ocr-fixtures/sqi.pgm').read_bytes();assert hashlib.sha256(photo).hexdigest()==fixtures['sqi']['sha256']
expected_ocr='[Texto OCR; puede contener errores de reconocimiento]\n'+fixtures['sqi']['text']
pdf_calls=[];web_calls=[];ocr_calls=[]
def deny(event,args):
    if event=='subprocess.Popen':
        exe,argv,cwd,env=args;q=pathlib.Path(cwd)
        assert list(argv[:5])==[str(pathlib.Path(sys.executable).resolve()),'-I','-S','-B','-c']
        if argv[5]==ocr_entry and len(argv)==10:
            assert q.parent==ocr_work and argv[6:9]==[str(ocr_binary),BINARY_PIN,str(ocr_models)]
            assert env=={'HOME':str(q),'TMPDIR':str(q),'LANG':'C.UTF-8','PATH':str(lab/'runtime/bin')+':/system/bin','OMP_THREAD_LIMIT':'1','OMP_NUM_THREADS':'1','TESSDATA_PREFIX':str(ocr_models),'LD_LIBRARY_PATH':str(lab/'runtime/lib'),'PREFIX':str(lab/'runtime')}
            assert argv[9] in ('list','sqi:3','sqi:11','sqi:7','ron:3','ron:11');ocr_calls.append(argv[9]);return
        assert env==dict({'HOME':str(q),'TMPDIR':str(q),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},**runtime_env)
        if argv[5]==pdf_entry and len(argv)==7:
            assert q.parent==pdf_work and pathlib.Path(argv[6])==q/'parser'
            pdf_calls.append(1)
        elif argv[5]==web_entry and len(argv)==8:
            assert q.parent==web_work and pathlib.Path(argv[6])==q
            web_calls.append(1)
        else:raise AssertionError('unapproved child')
    elif event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation blocked: '+event)
sys.addaudithook(deny)
pdf_reader=bind_pdf(policy,policy_path,sys.argv[1],authority,package,pdf_work,runtime_env=runtime_env)
reads=[]
def read_pdf(data):
    try:text=pdf_reader(data);reads.append(('ok',text));return text
    except ReaderHeld:reads.append(('held',None));raise
with mp.verified_imports(policy) as finder:
    import telegram_luna as t,luna_web_real as w,luna_ocr as o
    ocr=bind_ocr(policy,policy_path,sys.argv[1],ocr_authority,ocr_models,ocr_work,lab/'runtime/lib')
    web_reader=web_mod.bind_web(policy,policy_path,sys.argv[1],web_authority,web_work,w.WebError,runtime_env=runtime_env)
    assert pathlib.Path(t.__file__).parent==root
    assert hashlib.sha256(pathlib.Path(t.__file__).read_bytes()).hexdigest()=='e62d297aaf394fc36540cc465b9fabb2ce1e347af6622a8e68d8f60f457b62ed'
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
            if poll<=9:
                if poll==1:assert 'offset' not in cuerpo and not sent
                else:assert cuerpo['offset']==501+poll
                if poll==2:assert len(sent)==1 and '20' in sent[0]
                msg={'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':75+poll,'date':int(time.time())}
                if poll<=5:
                    msg['text']=['/calcular 10*4/2','/aprender ano del proyecto => Anatomía','/consultar_recuerdo año del proyecto','/consultar_recuerdo ano del proyecto','/leer_web https://example.com/'][poll-1]
                elif poll<=7:
                    name,b=('positive',pdf) if poll==6 else ('negative',invalid)
                    msg.update(caption='Resume este documento',document={'file_id':name,'file_name':'prueba.pdf','mime_type':'application/pdf','file_size':len(b)})
                elif poll==8:msg.update(caption='Lee el texto de la foto en albanés',photo=[{'file_id':'photo','file_size':len(photo),'width':600,'height':320}])
                else:msg['text']='Lee el texto de la foto en albanés'
                return {'ok':True,'result':[{'update_id':501+poll,'message':msg}]}
            assert cuerpo['offset']==511
            if 'QA_PAUSE' in globals():QA_PAUSE()
            raise KeyboardInterrupt
        if op=='sendChatAction':return {'ok':True,'result':True}
        raise AssertionError(op)
    def file_download(self,file_id,*,expected_size=None,**kw):
        b={'positive':pdf,'negative':invalid,'photo':photo}[file_id];assert len(b)==expected_size or (file_id=='photo' and expected_size is None)
        return b
    t.TelegramBot.descargar_archivo=file_download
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
    try:t.ejecutar(lector_pdf=read_pdf,lector_directo=web_reader,runtime_ocr=ocr)
    except KeyboardInterrupt:pass
    finally:sys.settrace(None)
    assert len(sent)==9 and '20' in sent[0] and t.OFFSET_FILE.read_text()=='511'
    assert sent[7]==expected_ocr and sent[8]==expected_ocr and len(ocr_calls)==4,ocr_calls
    before_ocr=len(ocr.calls);hold=work/'ron.traineddata';(ocr_models/'ron.traineddata').rename(hold)
    try:
        try:o.ocr_imagen(photo,modo='linea',idioma='ron',runtime=ocr)
        except ValueError as e:assert 'no instalado: ron' in str(e),str(e)
        else:raise AssertionError('missing pack accepted')
    finally:hold.rename(ocr_models/'ron.traineddata')
    assert len(ocr.calls)==before_ocr
    pic=b'P5\n600 300\n255\n'+bytes(255 if i!=600*150+300 else 0 for i in range(600*300))
    try:o.ocr_imagen(pic,modo='auto',idioma='ron',runtime=ocr)
    except ValueError as e:assert 'no encontró texto legible' in str(e),str(e)
    else:raise AssertionError('unreadable accepted')
    assert len(ocr.calls)==len(ocr_calls)==7
    print('NORMAL_TELEGRAM_ACTUAL_OCR_REFERENCE_7_CHILDREN',max(v for _,v in ocr.calls),flush=True)
    assert len(web_calls)==1 and 'Página descargada' in sent[4] and 'Example Domain' in sent[4], 'real direct HTTPS not verified'
    assert len(pdf_calls)==2 and reads==[('ok','PRICE 87 EUR'),('held',None)], 'real PDF child not verified'
    assert 'No pude completar la respuesta' in sent[5] and 'No pude extraer texto' in sent[6]
    assert 'PRICE 87 EUR' not in (root/'memoria_telegram.json').read_text()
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
    print('NEW206_ACTUAL_SUPERVISED_WEB_PDF_OCR_MEMORY_CALC20_CURSOR511_PASS',flush=True)
    work_obj.cleanup()
