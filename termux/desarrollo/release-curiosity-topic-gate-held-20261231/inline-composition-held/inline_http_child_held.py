"""HELD bounded public HTML reader for inline JS. No JavaScript here."""
import hashlib,importlib.abc,importlib.util,json,os,stat,sys,ssl,types,re,base64
from pathlib import Path
MODULES=('luna_web_real','luna_navegacion','luna_recursos','luna_texto_web','luna_herramientas_v10','luna_evidencia_chat','luna_producto_jsonld')
def sha(x):return hashlib.sha256(x).hexdigest()
def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate key')
        out[key]=value
    return out

def admit():
    if not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:raise ValueError('entry flags')
    stage=Path(sys.argv[1]);pin=sys.argv[2]
    if stage.resolve(strict=True)!=stage or stage.stat().st_uid!=os.getuid() or stat.S_IMODE(stage.stat().st_mode)!=0o700:raise ValueError('stage identity')
    fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    def verified_bytes(name,limit):
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=fd)
        try:
            a=os.fstat(f)
            if not stat.S_ISREG(a.st_mode) or a.st_uid!=os.getuid() or a.st_nlink!=1 or stat.S_IMODE(a.st_mode)!=0o600 or a.st_size>limit:raise ValueError('source metadata')
            with os.fdopen(f,'rb',closefd=False) as stream:raw=stream.read(limit+1)
            b=os.fstat(f);c=os.stat(name,dir_fd=fd,follow_symlinks=False)
            if len(raw)!=a.st_size or (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns) or (b.st_dev,b.st_ino)!=(c.st_dev,c.st_ino):raise ValueError('source changed')
            return raw
        finally:os.close(f)
    try:
        raw=verified_bytes('map.json',4096)
        if sha(raw)!=pin:raise ValueError('map pin')
        m=json.loads(raw,object_pairs_hook=unique)
        if set(m)!={n+'.py' for n in MODULES} or set(os.listdir(fd))!=set(m)|{'map.json','ca.pem'}:raise ValueError('source closure')
        ca=verified_bytes('ca.pem',256*1024)
        if sha(ca)!='e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12':raise ValueError('CA authority')
        sources={}
        for n in MODULES:
            b=verified_bytes(n+'.py',65536)
            if sha(b)!=m[n+'.py']:raise ValueError('source pin')
            sources[n]=b
    finally:os.close(fd)
    if any(n in sys.modules for n in MODULES):raise ValueError('preloaded source')
    if any(not p or Path(p).resolve()==stage or stage in Path(p).resolve().parents for p in sys.path):raise ValueError('stage on sys.path')
    class Finder(importlib.abc.MetaPathFinder,importlib.abc.Loader):
        def find_spec(self,name,path=None,target=None):
            if name in sources:return importlib.util.spec_from_loader(name,self,origin=str(stage/(name+'.py')))
            return None
        def create_module(self,spec):return None
        def exec_module(self,mod):
            n=mod.__name__;mod.__file__=str(stage/(n+'.py'))
            exec(compile(sources[n],mod.__file__,'exec'),mod.__dict__)
    sys.meta_path.insert(0,Finder())
    raw=sys.stdin.buffer.read(4097)
    if len(raw)>4096:raise ValueError('input bound')
    req=json.loads(raw,object_pairs_hook=unique)
    if set(req)!={'url'} or not isinstance(req['url'],str) or len(req['url'])>2500:raise ValueError('request shape')
    import luna_navegacion as n,luna_web_real as w
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if ctx.cert_store_stats()!={'x509':0,'crl':0,'x509_ca':0}:raise ValueError('ambient TLS authority')
    blocks=re.findall(rb'-----BEGIN CERTIFICATE-----\n[A-Za-z0-9+/=\n]+-----END CERTIFICATE-----\n',ca)
    if len(blocks)!=113 or ca.count(b'-----BEGIN CERTIFICATE-----')!=113 or ca.count(b'-----END CERTIFICATE-----')!=113:raise ValueError('CA PEM syntax')
    ctx.load_verify_locations(cadata=b''.join(blocks).decode('ascii'))
    expected={base64.b64decode(b''.join(b.splitlines()[1:-1]),validate=True) for b in blocks}
    if len(expected)!=113 or set(ctx.get_ca_certs(binary_form=True))!=expected or not ctx.check_hostname or ctx.verify_mode!=ssl.CERT_REQUIRED or ctx.cert_store_stats()['x509_ca']!=113:raise ValueError('TLS authority')
    # Scope the actual context factory to this verified module only; all
    # socket IO, hostname validation, framing and parsing remain genuine.
    n.ssl=types.SimpleNamespace(create_default_context=lambda:ctx)
    return req,n,w

def read_page(req,n,w):
    try:
        n.validar_url_inline(req['url'])
        final,html=n.descargar_publico(req['url'],origen_restringido=n.origen_web(req['url']),modo_inline=True)
        n.validar_url_inline(final)
        if n.origen_web(final)!=n.origen_web(req['url']):raise n.NavegacionError('origin')
        data=html.encode('utf-8')
        if not 0<len(data)<=60000:raise n.NavegacionError('bound')
        out={'final':final,'html_b64':base64.b64encode(data).decode('ascii')}
    except (w.WebError,n.NavegacionError,UnicodeError):
        out={'error':'HTML público inline no completado o no admitido.'}
    out['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    sys.stdout.buffer.write(json.dumps(out,ensure_ascii=False,allow_nan=False).encode())

# Direct public reader, without fixture transport. Host-only QA until native
# runtime, CA provenance and actual device connectivity have been established.
import ipaddress,resource,socket
if len(sys.argv)!=3:raise ValueError("direct reader arguments")
def cap(kind,soft,hard):
    old=resource.getrlimit(kind)
    values=tuple(min(x,y) if x!=resource.RLIM_INFINITY else y for x,y in zip(old,(soft,hard)))
    resource.setrlimit(kind,values)
native='LUNA_QA_APP_PREFIX' in os.environ
app=Path('/data/data/com.termux/files/usr')
if native:
    staged=Path(os.environ['PREFIX']).resolve(strict=True)
    if Path(os.environ['LUNA_QA_APP_PREFIX'])!=app or Path(sys.executable).resolve().parent!=(staged/'bin').resolve():raise ValueError('native runtime')
    vm=next(int(r.split()[1]) for r in Path('/proc/self/status').read_text().splitlines() if r.startswith('VmSize:'))
    if not 1<=vm<=64*1024*1024:raise ValueError('native baseline')
    va=(vm+256*1024)*1024
else:va=384*1024*1024
cap(resource.RLIMIT_AS,va,va)
cap(resource.RLIMIT_CPU,2,3)
cap(resource.RLIMIT_CORE,0,0)
cap(resource.RLIMIT_FSIZE,0,0)
prefix=Path(sys.base_prefix).resolve(strict=True)
stage=Path(sys.argv[1]).resolve(strict=True)
def fence(event,args):
    if event.startswith(('subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise OSError("external execution denied")
    if event=='socket.__new__' and args[1] not in (socket.AF_INET,socket.AF_INET6):raise OSError("non-IP socket denied")
    if event=='socket.connect':
        a=args[1]
        if not isinstance(a,tuple) or len(a)<2 or a[1] not in (80,443):raise OSError("public HTTP port required")
        p=ipaddress.ip_address(a[0])
        if not p.is_global or p.is_reserved or p.is_multicast:raise OSError("non-public IP denied")
    if event=='open':
        path,mode,flags=args
        if isinstance(path,int):return
        q=Path(os.fsdecode(path))
        if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):raise OSError("write denied")
        if not q.is_absolute():raise OSError("relative file denied")
        q=q.resolve()
        allowed=q.is_relative_to(prefix) or q.is_relative_to(stage) or (native and (q.is_relative_to(app) or q.is_relative_to(staged))) or q==Path('/proc/meminfo')
        if not allowed:raise OSError("file outside reader scope")
req,n,w=admit()  # exact descriptor-based stage admission, no live path
sys.addaudithook(fence)
read_page(req,n,w)
