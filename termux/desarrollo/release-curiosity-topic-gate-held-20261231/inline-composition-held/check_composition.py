"""Actual product command + managed policy + loopback HTTPS + actual JS engine."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,sys,tempfile,contextlib,http.client,socket,ssl
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as mp
import inline_reader_binding_held as b
from fixture_broker_qa import build_fixture
def sha(x):return hashlib.sha256(x).hexdigest()
def put(path,data,mode=0o600):
    path.write_bytes(data);path.chmod(mode)
def check_html_admission(engine):
    script='<script>document.getElementById("r").textContent="wrong";</script>'
    base='<span id="r">real</span>'
    for tag in ('noscript','template','textarea','xmp','noembed','noframes','plaintext','title'):
        try: engine.document(base+'<'+tag+'>'+script+'</'+tag+'>')
        except engine.Held:pass
        else:raise AssertionError('special HTML context admitted: '+tag)
    try: engine.document(base+'<noscript><button id="go">Go</button></noscript><script>void 0</script>','Go')
    except engine.Held:pass
    else:raise AssertionError('inert click admitted')
    assert engine.document('<title>A &amp; B</title>'+base+'<script>void 0</script>')['title']=='A & B'
    assert engine.document(base+'<button id="go" onclick="void 0">Go</button>','Go')['buttons']=={'go':True}
    assert engine.document(base+'<script type="application/json" id="d">{"ok":true}</script><script>void 0</script>')['ids']['d']=='{"ok":true}'
    print('LUNA_INLINE_HTML_ADMISSION_PASS NEGATIVE=9 POSITIVE=3',flush=True)
def run():
    p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('authority',type=Path);p.add_argument('binary',type=Path);p.add_argument('binary_pin');p.add_argument('fixture_cert',type=Path);p.add_argument('voice_root',type=Path);p.add_argument('voice_manifest',type=Path);p.add_argument('voice_pin');a=p.parse_args()
    stage,authority,binary,cert=(x.resolve(strict=True) for x in (a.stage,a.authority,a.binary,a.fixture_cert))
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    root_parent=Path(os.environ.get('TMPDIR','/tmp')).resolve()
    env=None
    if hasattr(sys,'getandroidapilevel'):
        prefix=Path(os.environ['PREFIX']);app=Path('/data/data/com.termux/files/usr')
        env={'PREFIX':str(prefix),'LUNA_QA_APP_PREFIX':str(app),'LD_LIBRARY_PATH':str(prefix/'lib')+':'+str(app/'lib'),'PATH':str(prefix/'bin')+':'+str(app/'bin')+':/system/bin'}
    with tempfile.TemporaryDirectory(prefix='inline-managed-fixture-',dir=root_parent) as name:
        fixture=Path(name);root=fixture/'luna';root.mkdir(mode=0o700);work=fixture/'work';work.mkdir(mode=0o700);seal=root/g.SEALS[0];seal.mkdir(mode=0o700)
        raw=(authority/'product-map.json').read_bytes();assert sha(raw)==b.MAP_PIN
        m=json.loads(raw);assert len(m)==206
        for n,h in m.items():
            src=(stage/n).read_bytes();assert sha(src)==h;put(root/n,src);put(seal/n,src)
        put(seal/'manifest.json',g.json_bytes({'version':'8.0.44','creado':'QA synthetic inline','files':m}))
        policyraw=mp.make_policy(m,{},'f'*64,None,{n:0o600 for n in m})
        policy=mp.ManagedPolicy(root,policyraw,mp.policy_pin(policyraw),'f'*64)
        assert policy.ready()
        owner=86420;put(root/'.telegram_owner',str(owner).encode());put(root/'memoria_telegram.json',b'{}')
        state={n:(root/n).read_bytes() for n in ('.telegram_owner','memoria_telegram.json')}
        with mp.verified_imports(policy) as finder:
            import telegram_luna as t,luna_navegacion as nav,luna_web_real as w
            from luna_recursos import memoria_kb
            from luna_herramientas_v10 import proteger_secretos
            assert Path(t.__file__).parent==root
            # Actual production broker admission. A private endpoint is
            # genuinely refused by its original DNS/IP guard, no fallback.
            prod=b.bind_inline(policy,authority,work,binary,a.binary_pin,runtime_env=env)
            try:prod('https://127.0.0.1/',None)
            except b.Held:pass
            else:raise AssertionError('private endpoint admitted')
            try:b.bind_inline(policy,authority,work,binary,'0'*64,runtime_env=env)
            except (b.Held,g.Held):pass
            else:raise AssertionError('wrong engine pin')
            admit=b.make_admission(policy,authority,work,binary,a.binary_pin,env);e,p,c,ca=admit()
            actual_parent=b.exact_module('actual_public_http_parent',p)
            with actual_parent.stage_sources(lambda n:policy.read_managed(policy.root,n)[0],work,ca) as (src,pin):
                denied=actual_parent.bounded(src,pin,c.decode('utf-8'),{'url':'https://127.0.0.1/'},8,runtime_env=env)
                assert denied=={'error':'HTML público inline no completado o no admitido.'}
            engine_module=b.exact_module('fixture_real_engine',e)
            check_html_admission(engine_module)
            engine=engine_module.Authority(binary,a.binary_pin,work)
            qa_p,qa_c=build_fixture(p,c,cert.read_bytes());parent=b.exact_module('fixture_loopback_http_parent',qa_p)
            fetched=[]
            def fetch(url):
                fetched.append(url)
                with parent.stage_sources(lambda n:policy.read_managed(policy.root,n)[0],work,cert.read_bytes()) as (src,pin):
                    return parent.html_result(parent.bounded(src,pin,qa_c.decode('utf-8'),{'url':url},8,runtime_env=env))
            reader=b.BoundInline(admit,engine,fetch,nav.validar_url_inline,nav.origen_web,proteger_secretos,memoria_kb)
            sent=[]
            token='71:'+'s'*35
            def sink(url,*,metodo,cuerpo,timeout):
                assert url==f'https://api.telegram.org/bot{token}/sendMessage' and metodo=='POST' and cuerpo['chat_id']==owner
                sent.append(cuerpo['text']);return {'ok':True,'result':{'message_id':len(sent),'chat':{'id':owner}}}
            bot=t.TelegramBot(token,solicitante=sink);bot.verified_username='synthetic_qa'
            class NoModel:
                def __getattr__(self,n):raise AssertionError('model or provider access '+n)
            app=t.Aplicacion(bot,NoModel(),propietario=t.Propietario.exigir_existente(root/'.telegram_owner'),lector_js_inline=reader)
            def msg(command,path,click=None,*,entity=True,extra=None):
                url='https://inline.example.invalid'+path;txt=command+' '+url+(' | '+click if click is not None else '')
                m={'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},'text':txt,'message_id':1}
                if entity:m['entities']=[{'type':'bot_command','offset':0,'length':len(command)},{'type':'url','offset':len(command)+1,'length':len(url)}]
                if extra:m.update(extra)
                return m
            def received(m,*,derived=False):
                before=len(sent);app.manejar(m,_derivado=derived)
                assert len(sent)==before+1,(m,sent[before:]);return sent[-1]
            def positive(path,click=None,want='91'):
                out=received(msg('/navigator_inline_clic' if click else '/navigator_inline',path,click))
                assert 'JavaScript inline ejecutado' in out and ('ID r: '+want) in out and 'no es un navegador completo' in out and 'visibilidad CSS' in out,out
            def blocked(path,click=None):
                out=received(msg('/navigator_inline_clic' if click else '/navigator_inline',path,click))
                assert 'no completado' in out and 'ejecutado en lector' not in out,out
            positive('/positive');positive('/click','Go','42');blocked('/external');positive('/redirect');blocked('/cross')
            blocked('/queryredirect');blocked('/wrong-mime');blocked('/too-large');blocked('/infinite');positive('/positive')
            expected=['/positive','/click','/external','/redirect','/cross','/queryredirect','/wrong-mime','/too-large','/infinite','/positive']
            assert [x.removeprefix('https://inline.example.invalid') for x in fetched]==expected
            count=len(fetched)
            for x,d in [(msg('/navigator_inline','/positive',extra={'forward_origin':{'type':'user'}}),False),
                        (msg('/navigator_inline','/positive',extra={'reply_to_message':{}}),False),
                        (msg('/navigator_inline','/positive',extra={'from':{'id':owner+1,'is_bot':False}}),False),
                        (msg('/navigator_inline','/positive',extra={'photo':[{}]}),False),
                        (msg('/navigator_inline','/positive'),True),
                        (msg('/navigator_inline','/positive?x=1'),False),
                        (msg('/navigator_inline','/positive',extra={'entities':[{'type':'text_link','offset':0,'length':9,'url':'https://else.invalid/'}]}),False),
                        (msg('/navigator_inline@other','/positive'),False),
                        (msg('/navigator_inline','/positive','Go'),False)]:
                assert 'no completado' in received(x,derived=d).lower()
            assert len(fetched)==count
            app.lector_js_inline=None;out=received(msg('/navigator_inline','/positive'));assert 'No descargué' in out and len(fetched)==count
            app.lector_js_inline=reader
            # Exact code mutation rejected by actual managed policy before GET.
            target=root/'luna_navegacion.py';original=target.read_bytes();put(target,original+b'\n')
            try:assert 'no completado' in received(msg('/navigator_inline','/positive')).lower() and len(fetched)==count
            finally:put(target,original)
            assert policy.ready()
            assert '/navigator_inline URL' in w.capacidad_navegador(lector_inline=True) and 'no está configurado' in w.capacidad_navegador()
            # Only the fixture routes the actual multipart request to a local TLS
            # peer. No real bot, key, internet or fake synthesis.
            import voice_binding_held as vb
            app.runtime_voz=vb.bind_voice(policy,authority,a.voice_root.resolve(strict=True),
                a.voice_manifest.resolve(strict=True),a.voice_pin,work)
            requests=[]
            original_open=t._abrir_api
            @contextlib.contextmanager
            def fixture_open(request,timeout):
                assert request.full_url==f'https://api.telegram.org/bot{token}/sendVoice'
                assert request.get_method()=='POST' and 0<len(request.data)<=2*1024*1024+4096
                context=ssl.create_default_context(cafile=str(cert))
                conn=http.client.HTTPSConnection('inline.example.invalid',8443,timeout=timeout,context=context)
                with socket.create_connection(('127.0.0.1',8443),timeout=timeout) as raw:
                    conn.sock=context.wrap_socket(raw,server_hostname='inline.example.invalid')
                    try:
                        conn.request('POST','/voice-fixture',body=request.data,headers=dict(request.header_items()))
                        response=conn.getresponse()
                        assert response.status==200
                        requests.append(1)
                        with response:yield response
                    finally:conn.close()
            try:
                t._abrir_api=fixture_open
                before=len(sent)
                command='/voz'
                app.manejar({'chat':{'id':owner,'type':'private'},'from':{'id':owner,'is_bot':False},
                    'message_id':2,'text':command+' La Luna funciona en una prueba local.',
                    'entities':[{'type':'bot_command','offset':0,'length':len(command)}]})
                assert requests==[1] and len(sent)==before,(len(requests),len(sent)-before)
            finally:t._abrir_api=original_open
            print('LUNA_VOICE_MANAGED_ACTUAL_OPUS_MULTIPART_TLS_FIXTURE_PASS NO_REAL_TELEGRAM=1',flush=True)
            assert all((root/n).read_bytes()==v for n,v in state.items())
            assert not list(work.iterdir())
            print('LUNA_INLINE_PRODUCT_ACTUAL_PASS POSITIVE=4 HELD_PUBLIC=6 DIRECT_NEGATIVE=9 POLICY_NEGATIVE=1 UNAVAILABLE=1 PRIVATE_IP_HELD=1 BAD_PIN_HELD=1 HISTORY_UNCHANGED=1 FIXTURE_TLS_ONLY=1',flush=True)
if __name__=='__main__':run()
