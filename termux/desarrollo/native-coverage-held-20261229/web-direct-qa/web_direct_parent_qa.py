"""HELD direct public route, host-only. No fixture arguments and no production trust authority."""
import hashlib,json,os,stat,selectors,subprocess,sys,tempfile,time
from pathlib import Path
from contextlib import contextmanager
MODULES=('luna_web_real.py','luna_navegacion.py','luna_recursos.py','luna_texto_web.py','luna_herramientas_v10.py','luna_evidencia_chat.py','luna_producto_jsonld.py')
PIN='9ccca4428622219baaf9e21731516478a1e083dfca4806dfb785f3a0b541e0d7'
MAX_OUTPUT=65536
sha=lambda x:hashlib.sha256(x).hexdigest()
class Held(ValueError):pass

def exact_fixture_source(root):
    # This pinned map is trusted only for the already validated laboratory candidate.
    raw=(root.parent/'source-map.json').read_bytes()
    if sha(raw)!=PIN:raise Held('candidate pin')
    m=json.loads(raw)
    def read(name):
        b=(root/name).read_bytes()
        if sha(b)!=m[name]:raise Held('source pin')
        return b
    return read

@contextmanager
def stage_sources(read,work,ca):
    if sha(ca)!='e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12':raise Held('CA authority')
    with tempfile.TemporaryDirectory(prefix='luna-reader-route-qa.',dir=work) as tmp:
        stage=Path(tmp).resolve();m={}
        for name in MODULES:
            b=read(name);m[name]=sha(b)
            f=os.open(stage/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            with os.fdopen(f,'wb') as stream:stream.write(b)
        raw=json.dumps(m,sort_keys=True,separators=(',',':')).encode()
        f=os.open(stage/'map.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(f,'wb') as stream:stream.write(raw)
        f=os.open(stage/'ca.pem',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(f,'wb') as stream:stream.write(ca)
        yield stage,sha(raw)

def bounded(stage,pin,entry,req,budget,*,runtime_env=None):
    if sha(entry.encode())!='9faefaefbe21b6cffb061786883808dc12302a52b0cf35492d3448796350397a':raise Held('entry identity')
    if not 0<budget<=12:raise Held('deadline bound')
    payload=json.dumps(req,ensure_ascii=False,allow_nan=False).encode()
    if len(payload)>4096:raise Held('input bound')
    # Only the test fixture may choose this interpreter; production needs its own
    # separately authenticated runtime identity, loader, stdlib and trust roots.
    exe=Path(sys.executable).resolve(strict=True)
    st=exe.stat();proc=Path('/proc/self/exe').stat()
    if (st.st_dev,st.st_ino)!=(proc.st_dev,proc.st_ino):raise Held('interpreter not current')
    end=time.monotonic()+budget;out=bytearray();err=bytearray();problem=None
    env={'HOME':str(stage),'TMPDIR':str(stage),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
    if runtime_env is not None:
        if set(runtime_env)!={'PREFIX','LD_LIBRARY_PATH','PATH','LUNA_QA_APP_PREFIX'}:raise Held('runtime fields')
        prefix=Path(runtime_env['PREFIX']).resolve(strict=True);app=Path(runtime_env['LUNA_QA_APP_PREFIX'])
        if app!=Path('/data/data/com.termux/files/usr') or exe.parent!=(prefix/'bin').resolve() or runtime_env['LD_LIBRARY_PATH']!=str(prefix/'lib')+':'+str(app/'lib') or runtime_env['PATH']!=str(prefix/'bin')+':'+str(app/'bin')+':/system/bin':raise Held('runtime paths')
        if any(os.path.lexists(p/'lib'/'python314.zip') for p in (prefix,app)):raise Held('runtime zip')
        env.update(runtime_env)
    elif hasattr(sys,'getandroidapilevel'):raise Held('native runtime absent')
    p=subprocess.Popen([str(exe),'-I','-S','-B','-c',entry,str(stage),pin],cwd=stage,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
    samples=[];max_rss=192*1024
    def rss_guard():
        if p.poll() is not None:return
        try:
            rows=Path(f'/proc/{p.pid}/status').read_text().splitlines();values={}
            for row in rows:
                k,sep,v=row.partition(':')
                if k in ('VmRSS','VmHWM') and sep:
                    n,unit=v.split();assert unit=='kB';values[k]=int(n)
            if set(values)!={'VmRSS','VmHWM'}:raise ValueError('missing memory')
        except (OSError,ValueError,AssertionError):
            rem=end-time.monotonic()
            if rem<=0:raise Held('deadline')
            try:p.wait(timeout=min(rem,.025))
            except subprocess.TimeoutExpired:raise Held('live memory unmeasurable') from None
            return
        peak=max(values.values());samples.append(peak)
        if peak>max_rss:raise Held('RSS cap')
    try:
        with selectors.DefaultSelector() as sel:
            for f,b,kind in ((p.stdout,out,'out'),(p.stderr,err,'err')):
                os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,(kind,b))
            os.set_blocking(p.stdin.fileno(),False);sel.register(p.stdin,selectors.EVENT_WRITE,('in',None));sent=0
            while sel.get_map():
                rem=end-time.monotonic()
                if rem<=0:problem='deadline';break
                rss_guard()
                for k,_ in sel.select(min(rem,.025)):
                    if time.monotonic()>=end:problem='deadline';break
                    f=k.fileobj;kind,b=k.data
                    try:
                        if kind=='in':
                            sent+=os.write(f.fileno(),payload[sent:])
                            if sent==len(payload):sel.unregister(f);f.close()
                        else:
                            cap=MAX_OUTPUT-len(out)-len(err);x=os.read(f.fileno(),min(8192,cap+1))
                            if not x:sel.unregister(f);f.close()
                            elif len(x)>cap:problem='output';break
                            else:b.extend(x)
                    except BlockingIOError:pass
                    except BrokenPipeError:problem='input';break
                if problem:break
        if not problem:
            while p.poll() is None:
                rem=end-time.monotonic()
                if rem<=0:problem='deadline';break
                rss_guard();time.sleep(min(rem,.025))
            if not problem and p.returncode:problem='exit'
            if time.monotonic()>end:problem='deadline'
        if problem:raise Held(problem)
        if err:raise Held('stderr')
        result=json.loads(out,object_pairs_hook=unique)
        if not isinstance(result,dict) or type(result.get('rss_kib')) is not int or not 0<result['rss_kib']<=max_rss or not samples:raise Held('memory evidence')
        del result['rss_kib'];return result
    finally:
        if p.poll() is None:p.kill();p.wait(timeout=1)
        for f in (p.stdin,p.stdout,p.stderr):f.close()
        try:os.waitpid(p.pid,os.WNOHANG)
        except ChildProcessError:pass
        else:raise AssertionError('not reaped')

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Held('duplicate response')
        d[k]=v
    return d

def presentation(result):
    if not isinstance(result,dict) or set(result)!={'texto'} or not isinstance(result['texto'],str) or not result['texto'].strip() or len(result['texto'].encode('utf-8'))>65536:raise Held('read refused')
    return result['texto']
