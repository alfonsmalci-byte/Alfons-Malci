"""Directed execution of pinned normal maintenance worker admission fragments."""
import ast,hashlib,subprocess,sys,tempfile,types,shutil,os,stat
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
baseline=here.parent/'p1-normal-entry-contrast-held/candidate/normal_maintenance_worker_qa.py'
candidate=here/'normal_maintenance_worker_qa.py'
PINS={baseline:'a8f8adfd437d2129465c7e55d6096ce7cdf164da1f5a7733eaa61bc1c4d95eef',candidate:'80a9cab34f4a9547725e9f0e4e890402fa84515b0081edad53b04fa067470499'}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,detail):
    if not ok: raise ValueError(detail)
def fragment(p):
    raw=p.read_bytes()
    assert sha(raw)==PINS[p]
    b=next(n.body for n in ast.parse(raw).body if isinstance(n,ast.Try))
    a=next(i for i,n in enumerate(b) if ast.unparse(n).startswith('registry_path =') or ast.unparse(n)=="sys.path.insert(0, str(here))")
    z=next(i for i,n in enumerate(b) if ast.unparse(n)=="require(g.json_bytes(doc) == raw, 'canonical release')")
    return compile(ast.Module(body=b[a:z],type_ignores=[]),str(p),'exec')
def check(base,case):
    def deny(event,args):
        if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise RuntimeError('external forbidden')
    sys.addaudithook(deny)
    name='adaptive_lifecycle_seal_qa'
    ns=dict(here=base,sys=sys,sha=sha,types=types,require=require,os=os,stat=stat)
    functions=[x for x in ast.parse(candidate.read_bytes()).body if isinstance(x,ast.FunctionDef) and x.name in ('identity','private_read')]
    assert len(functions)==2
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(candidate),'exec'),ns)
    if case in ('baselinepreload','candidatepreload'):
        fake=types.ModuleType(name);fake.__file__=str(base/(name+'.py'));sys.modules[name]=fake
    if case=='baselinepreload':
        exec(fragment(baseline),ns);assert ns['g'] is fake
        print('BASELINE_PRELOAD_OBJECT_ACCEPTED');return
    if case=='badregistry':(base/'normal_helper_registry_qa.py').write_bytes(b"raise AssertionError('must not execute')\n")
    if case=='badmode':(base/'normal_helper_registry_qa.py').chmod(0o644)
    if case in ('candidatepreload','badregistry','badlast','badmode'):
        if case=='badlast':(base/'managed_audit_launch_qa.py').write_bytes(b'VALUE=-1\n')
        try:exec(fragment(candidate),ns)
        except (ValueError,OSError):pass
        else:raise AssertionError(case)
        assert not any(n in sys.modules for n in ('adaptive_managed_maintenance_qa','adaptive_identity_profile_qa','managed_audit_launch_qa'))
        print(case,'HELD');return
    exec(fragment(candidate),ns)
    g,mp=ns['g'],ns['mp']
    assert ns['code'].m is mp and ns['ap'].g is g and ns['ap'].tx is ns['code']
    worker,audit=ns['helpers'][-2:]
    assert worker.load_helpers(base)==audit.load_helpers(base)==(g,mp)
    print('NORMAL_WORKER_ACTUAL_ENTRY_SHARED_CLOSURE_PASS')
if len(sys.argv)==3:
    check(Path(sys.argv[1]),sys.argv[2])
else:
    comp=here.parent/'p1-voice-composition-held/composed'
    helpers=here.parent/'p1-helper-identity-held'
    raw=(here/'normal_helper_registry_qa.py').read_bytes()
    assert sha(raw)=='6753dbd660069c5fa6c9718ec61538b5fee4b4af7413296276be763ecf1a4a3b'
    pins=next(ast.literal_eval(n.value) for n in ast.parse(raw).body if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='PINS')
    for case in ('baselinepreload','candidatepreload','badregistry','badlast','badmode','clean'):
        with tempfile.TemporaryDirectory(prefix='luna-normal-entry-qa-') as name:
            base=Path(name)
            for n,pin in pins.items():
                source=(helpers if n in list(pins)[-2:] else comp)/(n+'.py')
                assert sha(source.read_bytes())==pin
                dest=base/source.name;shutil.copyfile(source,dest);dest.chmod(0o600)
            (base/'normal_helper_registry_qa.py').write_bytes(raw);(base/'normal_helper_registry_qa.py').chmod(0o600)
            proc=subprocess.run([sys.executable,'-I','-S','-B',__file__,name,case],capture_output=True,text=True,timeout=10,env={'HOME':name,'TMPDIR':name,'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
            assert proc.returncode==0,(case,proc.stdout,proc.stderr)
            print(proc.stdout,end='')
    print('NORMAL_WORKER_REGISTRY_ENTRY_6_PASS')
