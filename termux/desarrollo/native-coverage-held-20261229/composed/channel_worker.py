"""QA only: actual old/new channel review with synthetic no-release transport."""
import sys, os, time, json, hashlib
from pathlib import Path
root=Path.home()
assert root.name.startswith('luna-old-normal-home.') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv)==3 and sys.argv[1] in ('late','active','resume') and sys.argv[2] in ('8.0.43','8.0.44')
mode,version=sys.argv[1:]
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):
        raise AssertionError('external operation forbidden')
sys.addaudithook(deny)
sys.path.insert(0,str(root))
import luna_canal_entrega as c
assert Path(c.__file__).parent==root
assert hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()=='000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31'
assert c.version_local(root)==version and not (root/'.luna_transaccion_actualizacion.json').exists()
def wait():
    until=time.monotonic()+(60 if "LUNA_QA_APP_PREFIX" in os.environ else 15)
    while not (root/'channel-continue').is_file():
        assert time.monotonic()<until
        time.sleep(.015)
if mode=='late':
    (root/'channel-before-lock').touch()
    wait()
calls=[]
def read(url,limit):
    assert url==c.CATALOGO and limit==131072
    calls.append(url)
    if mode=='active':
        (root/'channel-entered').touch()
        wait()
    return b'{"canal":"luna-termux-1","schema":1,"versiones":[]}'
def forbidden(*args,**kwargs):raise AssertionError('install/notify forbidden')
assert c.revisar(root,leer=read,instalar=forbidden,avisar=forbidden,recursos=lambda:(True,{}))=='actual'
assert len(calls)==1
state=c.estado(root)
assert state['version']==version and state['estado']=='actual' and state['aviso_pendiente']==''
assert (root/c.ESTADO).stat().st_mode & 0o777==0o600
print('ACTUAL_CHANNEL_REVIEW_NO_RELEASE',mode,version,'PASS',flush=True)
