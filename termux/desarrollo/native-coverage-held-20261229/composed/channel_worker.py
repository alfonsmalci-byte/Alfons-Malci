"""QA only: actual old/new channel review with synthetic no-release transport."""
import sys, os, time, json, hashlib
from pathlib import Path
root=Path.home()
assert root.name.startswith('luna-old-normal-home.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv) in (3,4) and sys.argv[1] in ('late','active','resume') and sys.argv[2] in ('8.0.43','8.0.44')
mode,version=sys.argv[1:3]
assert (len(sys.argv)==4)==(version=='8.0.44')
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):
        raise AssertionError('external operation forbidden')
sys.addaudithook(deny)
from contextlib import nullcontext
if version=='8.0.44':
    # Bind this lab process to the exact authenticated transaction policy,
    # not a self-reported live map. Protected source must remain unchanged.
    sys.path.insert(0,str(Path(__file__).parent))
    import adaptive_managed_maintenance_qa as mp
    import adaptive_code_transaction_qa as code
    policy=mp.ManagedPolicy.load(root,root/code.TXN/code.POLICY,sys.argv[3],code.PACKAGE_PIN)
    assert len(policy.managed)==205
    raw=json.dumps(policy.managed,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
    assert hashlib.sha256(raw).hexdigest()=='0ededc252826de73b0ae07989ed3658c98cd7beaaf4cf97e2610055b06a46af7'
    assert policy.managed['luna_canal_entrega.py']=='000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31'
    ctx=mp.verified_imports(policy)
else:
    sys.path.insert(0,str(root))
    ctx=nullcontext()
def wait():
    until=time.monotonic()+(60 if "LUNA_QA_APP_PREFIX" in os.environ else 15)
    while not (root/'channel-continue').is_file():
        assert time.monotonic()<until
        time.sleep(.015)
if mode=='late':
    (root/'channel-before-lock').touch()
    wait()
with ctx as finder:
    if version=='8.0.44':
        import luna_canal_observador as c
        assert 'luna_canal_observador.py' in finder.loaded and 'luna_canal_entrega.py' in finder.loaded
        assert hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()=='65af4b4a2965cd8f742f314dd8b77062d5e1e8e7717bd92a006fc694157205a3'
    else:
        import luna_canal_entrega as c
        assert hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()=='000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31'
    assert Path(c.__file__).parent==root
    assert c.version_local(root)==version and not (root/'.luna_transaccion_actualizacion.json').exists()
    if version=='8.0.44':print('AUTHENTICATED_CHANNEL_OBSERVER_MANAGED_IMPORT_PASS',flush=True)
    calls=[]
    def read(url,limit):
        assert url==c.CATALOGO and limit==131072
        calls.append(url)
        if mode=='active':
            (root/'channel-entered').touch()
            wait()
        entries=[] if version=='8.0.43' else [{'desde':'8.0.44','version':'8.0.45','commit':'a'*40,'sha256':'b'*64}]
        return json.dumps({'canal':'luna-termux-1','schema':1,'versiones':entries}).encode()
    def forbidden(*args,**kwargs):raise AssertionError('install/notify forbidden')
    expected='actual' if version=='8.0.43' else 'disponible_sin_verificar'
    assert c.revisar(root,leer=read,instalar=forbidden,avisar=forbidden,recursos=lambda:(True,{}))==expected
    assert len(calls)==1
    state=c.estado(root)
    assert state['version']==version and state['estado']==expected and state['aviso_pendiente']==''
    assert (root/c.ESTADO).stat().st_mode & 0o777==0o600
    print('ACTUAL_CHANNEL_REVIEW_NO_RELEASE' if version=='8.0.43' else 'ACTUAL_CHANNEL_AVAILABLE_NO_PAYLOAD_OR_INSTALL',mode,version,'PASS',flush=True)
