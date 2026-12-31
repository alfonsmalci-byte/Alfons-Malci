"""Actual closure imports in fresh isolated subprocesses; no product/root data."""
import ast,hashlib,importlib.util,os,shutil,subprocess,sys,tempfile,types
from pathlib import Path
here=Path(__file__).parent.resolve()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
pin='6753dbd660069c5fa6c9718ec61538b5fee4b4af7413296276be763ecf1a4a3b'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
registry=here/'normal_helper_registry_qa.py'
assert sha(registry)==pin
def load():
    raw=registry.read_bytes()
    m=types.ModuleType('normal_helper_registry_qa')
    m.__file__=str(registry)
    exec(compile(raw,str(registry),'exec'),m.__dict__)
    return m
def deny(event,args):
    if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):
        raise RuntimeError('external forbidden')
def test(base,kind):
    sys.addaudithook(deny)
    r=load(); names=list(r.PINS)
    if kind=='preload':
        x=types.ModuleType(names[3]);x.__file__=str(base/(names[3]+'.py'));sys.modules[names[3]]=x
    if kind=='lastbad': (base/(names[-1]+'.py')).write_bytes(b'raise RuntimeError("unapproved")\n')
    if kind=='symlink':
        f=base/(names[-1]+'.py');f.rename(base/'alternate');f.symlink_to(base/'alternate')
    if kind in ('preload','lastbad','symlink'):
        try:r.bind_launchers(base)
        except (ValueError,OSError):pass
        else:raise AssertionError(kind)
        assert not any(n in sys.modules for n in names if kind!='preload' or n!=names[3])
        print(kind,'HELD before first helper initialization');return
    mods=r.bind_launchers(base)
    g,mp,stage,op,desc,code,identity,pdf,ocr,worker,audit=mods
    assert (mp.g,desc.g,code.g,identity.g,pdf.g,ocr.g)==(g,)*6
    assert desc.a is stage and desc.o is op and code.m is mp and identity.tx is code and identity.s is stage and identity.d is desc
    assert ocr.known is pdf.known and ocr.verify_product_map is pdf.verify_product_map
    assert worker.load_helpers(base)==audit.load_helpers(base)==(g,mp)
    assert r.bind_launchers(base)==mods and all(sys.modules[n] is m for n,m in zip(names,mods))
    if kind=='reuse':
        print('actual 11-module closure, common helper pair and authentic reuse PASS');return
    if kind=='replaced':
        fake=types.ModuleType(names[6]);fake.__file__=str(base/(names[6]+'.py'));sys.modules[names[6]]=fake
    elif kind=='missing':del sys.modules[names[6]]
    elif kind=='changed':(base/(names[6]+'.py')).write_bytes(b'VALUE=-1\n')
    elif kind=='independent':
        another=load()
        try:another.load_helpers(base)
        except ValueError:pass
        else:raise AssertionError('alternate authority accepted')
        print('independent authority HELD');return
    else:raise AssertionError(kind)
    try:worker.load_helpers(base)
    except (ValueError,OSError):pass
    else:raise AssertionError(kind)
    print(kind,'HELD after original admission')
if len(sys.argv)==3:
    test(Path(sys.argv[1]),sys.argv[2])
else:
    r=load();comp=here.parent/'p1-voice-composition-held/composed';helpers=here.parent/'p1-helper-identity-held'
    for k in ('preload','lastbad','symlink','reuse','replaced','missing','changed','independent'):
        with tempfile.TemporaryDirectory(prefix='luna-normal-helper-qa-') as name:
            base=Path(name)
            for n,pin in r.PINS.items():
                source=(helpers if n in list(r.PINS)[-2:] else comp)/(n+'.py')
                assert sha(source)==pin
                dest=base/source.name;shutil.copyfile(source,dest);dest.chmod(0o600)
            child=subprocess.run([sys.executable,'-I','-S','-B',__file__,name,k],capture_output=True,text=True,timeout=10,env={'PATH':'/usr/bin:/bin','HOME':name,'TMPDIR':name,'LANG':'C.UTF-8'})
            assert child.returncode==0,(k,child.stdout,child.stderr)
            print(child.stdout,end='')
    print('NORMAL_HELPER_REGISTRY_FRESH_8_PASS')
