"""Real direct-output rejection in isolated host. No fixture transport, no live public success claim."""
import os,sys,stat,hashlib,json,tempfile,tarfile,shutil,types,subprocess
from pathlib import Path
base=Path(__file__).parent.resolve();lab=base.parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert os.getuid()>=10000 and lab==Path('/data/data/com.termux/files/home/luna-qa')
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
assert Path(os.environ['PREFIX'])==lab/'runtime'
app=Path('/data/data/com.termux/files/usr');assert Path(os.environ['LUNA_QA_APP_PREFIX'])==app
runtime_env={'PREFIX':str(lab/'runtime'),'LUNA_QA_APP_PREFIX':str(app),'LD_LIBRARY_PATH':str(lab/'runtime/lib')+':'+str(app/'lib'),'PATH':str(lab/'runtime/bin')+':'+str(app/'bin')+':/system/bin'}
prior=lab/'old42.tgz';sys.path[:0]=[str(lab/'composed'),str(base)]
import adaptive_lifecycle_seal_qa as g,adaptive_managed_maintenance_qa as mp
from pdf_binding_qa import bind,ReaderHeld,MAP_PIN,PACKAGE_PIN
from web_direct_binding_qa import bind_web
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(base/'product-map.json').read_bytes();assert sha(raw)==MAP_PIN
m=json.loads(raw);assert len(m)==206
assert sha((lab/'composed/delta.literal').read_bytes())==PACKAGE_PIN
assert sha(prior.read_bytes())=='b62da4952801c0d47422ecef8ad194cbd394a9415c966b022fcb53d5acf0a124'
def put(p,b):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b)
def make_seal(p,v,items):
    for n,b in items.items():put(p/n,b)
    put(p/'manifest.json',g.json_bytes({'version':v,'creado':'QA_SYNTHETIC_PROVENANCE','files':{n:sha(b) for n,b in items.items()}}))
with tempfile.TemporaryDirectory(prefix='luna-native-web-binding-qa.',dir=lab) as d:
    tmp=Path(d);root=tmp/'root';auth=tmp/'authority';work=tmp/'work'
    for p in (root,auth,work):p.mkdir(mode=0o700)
    items={n:(lab/'qa-src'/n).read_bytes() for n in m};assert {n:sha(b) for n,b in items.items()}==m
    for n,b in items.items():put(root/n,b)
    make_seal(root/g.SEALS[0],'8.0.44',items)
    with tarfile.open(prior) as z:old={x.name:z.extractfile(x).read() for x in z.getmembers() if x.isfile() and '/' not in x.name}
    assert len(old)==109;make_seal(root/g.SEALS[1],'8.0.42',old)
    previous=g.tree_snapshot(root/g.SEALS[1],want_version='8.0.42')
    ppath=root/'policy.json';pin=mp.save_policy(ppath,mp.make_policy(m,{},PACKAGE_PIN,previous,{n:0o600 for n in m}))
    policy=mp.ManagedPolicy.load(root,ppath,pin,PACKAGE_PIN);assert policy.ready()
    put(auth/'product-map.json',raw)
    for name in ('web_direct_parent_qa.py','web_direct_child_qa.py','trusted-ca.pem'):put(auth/name,(base/name).read_bytes())
    calls=[];entry=(auth/'web_direct_child_qa.py').read_text()
    def fence(event,args):
        if event=='subprocess.Popen':
            exe,argv,cwd,env=args
            assert list(argv[:6])==[str(Path(sys.executable).resolve()),'-I','-S','-B','-c',entry] and len(argv)==8
            assert Path(cwd).parent==work and Path(argv[6])==Path(cwd)
            assert env==dict({'HOME':str(cwd),'TMPDIR':str(cwd),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},**runtime_env)
            calls.append(1)
        elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external operation')
    os.environ['HOME']=str(root)
    put(root/'.telegram_owner',b'10001\n');put(root/'memoria_telegram_offset.json',b'501');put(root/'memoria_telegram.json',b'{"10001":[{"role":"user","content":"synthetic"}]}')
    put(root/'estado_entrega_telegram.json',g.json_bytes({'schema':2,'cursor':501,'active':None,'incidencias':0,'ultima':None,'epoca':0,'bot':42,'cola_vacia':True,'fecha':None,'pendientes':[],'reiniciando':None}))
    with mp.verified_imports(policy):
        import luna_web_real as w,telegram_luna as t
        sys.addaudithook(fence)
        callback=bind_web(policy,ppath,pin,auth,work,w.WebError,runtime_env=runtime_env)
        app=t.Aplicacion.__new__(t.Aplicacion);app.lector_directo=callback
        for label,url in [('loopback','http://127.0.0.1/'),('reserved','http://192.0.2.1/'),('port','http://example.com:8080/'),('access','https://example.com/?token=synthetic'),('offline','https://example.com/')]:
            before=len(calls)
            try:app._presentar_lectura_directa(url,'')
            except w.WebError:pass
            else:raise AssertionError(label)
            assert len(calls)==before+1
            print('DIRECT_WEB_ACTUAL_CHILD_REFUSED',label,flush=True)
        for label,p in [('parent',auth/'web_direct_parent_qa.py'),('child',auth/'web_direct_child_qa.py'),('policy',ppath),('seal',root/g.SEALS[0]/'luna_web_real.py'),('ca',auth/'trusted-ca.pem')]:
            before=len(calls);original=p.read_bytes();p.write_bytes(original+b'\n# QA altered')
            try:
                try:app._presentar_lectura_directa('https://example.com/','')
                except w.WebError:pass
                else:raise AssertionError(label)
                assert len(calls)==before
                print('DIRECT_WEB_AUTHORITY_REFUSED_BEFORE_CHILD',label,flush=True)
            finally:p.write_bytes(original)
        # Negative child must reach the real reader and return its checked
        # refusal, not merely die during import/resource initialization.
        import types
        from web_direct_binding_qa import PARENT_PIN
        from pdf_binding_qa import known
        mod=types.ModuleType('_test_direct_parent')
        exec(compile(known(auth/'web_direct_parent_qa.py',PARENT_PIN,16384),'<test pinned parent>','exec'),mod.__dict__)
        for url in ('http://127.0.0.1/','http://192.0.2.1/','http://example.com:8080/','https://example.com/?token=synthetic','https://example.com/'):
            with mod.stage_sources(lambda n:policy.read_managed(root,n)[0],work,(auth/'trusted-ca.pem').read_bytes()) as (stage,stagepin):
                result=mod.bounded(stage,stagepin,entry,{'url':url,'tema':''},8,runtime_env=runtime_env)
            assert result=={'error':'Lectura pública no completada o no admitida.'},result
        assert policy.ready() and len(calls)==10
        print('DIRECT_WEB_ACTUAL_CHILD_STRUCTURED_REFUSAL_5_PASS',flush=True)
        print('DIRECT_WEB_SIGNED_NATIVE_CA_NO_FIXTURE_NO_FALLBACK_HELD_PASS',flush=True)

        # Actual Telegram normal entry with only synthetic transport. A public
        # DNS refusal is NOT a successful webpage read; local math must survive.
        token='1:QA_SYNTHETIC';owner=10001;ops=[];sent=[];poll=[0]
        t.cargar_env=lambda:{'TELEGRAM_TOKEN':token}
        requests=['Abre https://example.com/','/navigator https://example.com/','/calcular 17+35*2']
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
                poll[0]+=1;i=poll[0]
                if i>1:assert cuerpo['offset']==501+i
                if i>len(requests):raise KeyboardInterrupt
                msg={'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'message_id':75+i,'date':int(__import__('time').time()),'text':requests[i-1]}
                return {'ok':True,'result':[{'update_id':501+i,'message':msg}]}
            raise AssertionError(op)
        oldbot=t.TelegramBot.__init__;t.TelegramBot.__init__=lambda self,token:oldbot(self,token,solicitante=sink)
        oldworker=t.ingresos.IncomeWorker.__init__
        t.ingresos.IncomeWorker.__init__=lambda self,*a,**kw:oldworker(self,*a,path=root/'income.sqlite3',loader=lambda:[],**kw)
        try:t.ejecutar(lector_directo=callback)
        except KeyboardInterrupt:pass
        assert len(calls)==12 and len(sent)==3 and all('Navegación no completada' in x and 'Página descargada' not in x for x in sent[:2]) and '87' in sent[2],sent
        assert t.OFFSET_FILE.read_text()=='505' and 'deleteWebhook' not in ops and policy.ready()
        print('DIRECT_WEB_NORMAL_POLL_ACTUAL_REFUSAL_TWICE_CALC87_CURSOR505_PASS',flush=True)
