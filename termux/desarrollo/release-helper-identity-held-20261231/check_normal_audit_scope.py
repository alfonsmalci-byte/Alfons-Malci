"""Directed normal-root receipt and gate scope, actual isolated named audit case."""
import fcntl,hashlib,json,os,stat,subprocess,sys,tempfile,types,resource
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
stage=here.parent/'p1-voice-composition-held/stage';comp=here.parent/'p1-voice-composition-held/composed'
scope_pin='120c89018079e55db3e423cec97495461d2e98ea8755376ba99eebfcd9288fa7'
oldpin='3dcdce72aa1587448cf25d0b29ad7f0ba58fdde7a044c6f1261c5ca9be6f1985'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path,pin,name):
    raw=path.read_bytes();assert sha(raw)==pin
    m=types.ModuleType(name);m.__file__=str(path)
    exec(compile(raw,str(path),'exec'),m.__dict__)
    return m
def put(path,data):
    path.write_bytes(data);path.chmod(0o600)
def ensure_rejected(f):
    try:f()
    except (ValueError,OSError,RuntimeError):pass
    else:raise AssertionError('unsafe scope admitted')
def run_child(fd,gatefd,lockfd):
    resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
    with os.fdopen(fd,'rb') as f:
        assert stat.S_ISFIFO(os.fstat(f.fileno()).st_mode)
        raw=f.read(8193)
    assert len(raw)<=8192
    cfg=json.loads(raw);assert cfg['parent']==os.getppid() and cfg['uid']==os.getuid()
    root,base,bundle,helpers,policyfile=map(Path,(cfg['root'],cfg['base'],cfg['bundle'],cfg['helpers'],cfg['policy']))
    scope=load(helpers/'normal_audit_scope_qa.py',scope_pin,'normal_scope')
    au=load(helpers/'managed_audit_launch_qa.py',oldpin,'audit_helper')
    g,mp=au.load_helpers(helpers)
    sys.addaudithook(au.block_external)
    scope.normal_scope(g,root,base,bundle,policyfile,cfg['pin'],cfg['releasepin'],gatefd)
    policy=mp.ManagedPolicy.load(root,policyfile,cfg['pin'],scope.PACKAGE);assert policy.ready()
    au.verified_lock(g,root,lockfd)
    with mp.verified_imports(policy) as finder:
        import luna_auditoria_capacidades as a
        assert sha(Path(a.__file__).read_bytes())==au.AUDIT
        case=next(x for x in a.CASOS if x[0]=='Fecha y hora local')
        assert a.ejecutar(root,casos=[case],notificar=False,_lock_fd=lockfd)=='terminada'
        r=a.estado(root);assert r['fuente']=='control aislado' and r['casos'][0]['estado']=='ok'
        assert not any(n.startswith('test_') for n in finder.loaded)
        scope.normal_scope(g,root,base,bundle,policyfile,cfg['pin'],cfg['releasepin'],gatefd)
        assert policy.ready()
    print('NORMAL_AUDIT_REAL_CLOCK_WITH_INHERITED_GATES_PASS',flush=True)
if len(sys.argv)==5 and sys.argv[1]=='--child':
    run_child(*map(int,sys.argv[2:]));sys.exit(0)
assert len(sys.argv)==1
raw=(stage.parent/'source-map.json').read_bytes();assert sha(raw)=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==m
scope=load(here/'normal_audit_scope_qa.py',scope_pin,'normal_scope')
with tempfile.TemporaryDirectory(prefix='luna-old-normal-home.') as a,tempfile.TemporaryDirectory(prefix='luna-maintenance-normal-qa.') as b,tempfile.TemporaryDirectory(prefix='luna-key-recovery-') as c:
 root,base,bundle=map(Path,(a,b,c));helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root)
 for src,digest in ((comp/'adaptive_lifecycle_seal_qa.py','a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce'),(comp/'adaptive_managed_maintenance_qa.py','476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d'),(here.parent/'p1-helper-identity-held/managed_audit_launch_qa.py',oldpin),(here/'normal_audit_scope_qa.py',scope_pin)):
    data=src.read_bytes();assert sha(data)==digest;put(helpers/src.name,data)
 au=load(helpers/'managed_audit_launch_qa.py',oldpin,'audit_helper')
 g,mp=au.load_helpers(helpers)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
    data=(stage/n).read_bytes();assert sha(data)==h
    for d in (root,active):put(d/n,data)
 put(active/'manifest.json',g.json_bytes({'version':'8.0.44','creado':'QA_NORMAL_AUDIT_SCOPE','files':m}))
 for n in scope.LOCKS:put(root/n,b'')
 tx=root/scope.TXN;tx.mkdir(mode=0o700)
 pf=tx/scope.POLICY;pin=mp.save_policy(pf,mp.make_policy(m,{},scope.PACKAGE,None,{n:0o600 for n in m}))
 policy=mp.ManagedPolicy.load(root,pf,pin,scope.PACKAGE);assert policy.ready()
 # Synthetic receipt data; no claim that lifecycle/recovery itself ran.
 profile={'synthetic':'normal scope test'};plan=g.json_bytes({'synthetic':'plan'});reap=g.json_bytes({'synthetic':'parent reap'})
 put(tx/'plan.json',plan);put(bundle/'parent-reap.json',reap)
 put(root/'memoria_telegram_offset.json',b'513');put(root/'.telegram_owner',b'999999');put(root/'memoria_telegram.json',b'[]')
 gate=base/'admission';put(gate,b'OPEN\n')
 doc={'schema':1,'phase':'commit','profile':profile,'profile_pin':sha(g.json_bytes(profile)),'plan_sha':sha(plan),'policy_pin':pin,'source':'new','root':scope.identity(root),'base':scope.identity(base),'bundle':scope.identity(bundle),'gate':scope.identity(gate),'locks':{n:scope.identity(root/n) for n in scope.LOCKS},'worker':'0'*64,'reap_sha':sha(reap),'cursor':'513','owner_sha':sha(b'999999'),'history_sha':sha(b'[]')}
 receipt=base/'release.json';put(receipt,g.json_bytes(doc));rp=sha(receipt.read_bytes())
 gatefd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW);lockfd=os.open(root/'.luna_auditoria.lock',os.O_RDWR|os.O_NOFOLLOW)
 try:
    verify=lambda:scope.normal_scope(g,root,base,bundle,pf,pin,rp,gatefd)
    ensure_rejected(verify) # unheld gate
    fcntl.flock(gatefd,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(lockfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert verify()==doc
    ensure_rejected(lambda:au.root_check(root,base)) # original fixture not broadened
    os.pwrite(gatefd,b'CLOSE',0);ensure_rejected(verify);os.pwrite(gatefd,b'OPEN\n',0)
    # Restore exact original length/bytes; gate held throughout.
    assert verify()==doc
    put(receipt,g.json_bytes(dict(doc,phase='rollback')));ensure_rejected(verify);put(receipt,g.json_bytes(doc))
    put(tx/'plan.json',b'changed');ensure_rejected(verify);put(tx/'plan.json',plan)
    put(bundle/'parent-reap.json',b'changed');ensure_rejected(verify);put(bundle/'parent-reap.json',reap)
    put(root/'memoria_telegram_offset.json',b'514');ensure_rejected(verify);put(root/'memoria_telegram_offset.json',b'513')
    journal=root/'.luna_adaptive_lifecycle_HELD_QA.json';put(journal,b'{}');ensure_rejected(verify);journal.unlink()
    assert verify()==doc
    cfg={'root':str(root),'base':str(base),'bundle':str(bundle),'helpers':str(helpers),'policy':str(pf),'pin':pin,'releasepin':rp,'parent':os.getpid(),'uid':os.getuid()}
    readfd,writefd=os.pipe()
    data=json.dumps(cfg,separators=(',',':')).encode();assert len(data)<4096
    try:
       assert os.write(writefd,data)==len(data);os.close(writefd);writefd=-1
       # Bounded result, no PIPE backlog: one fixed synthetic clock case.
       with tempfile.TemporaryFile(dir=base) as out:
          p=subprocess.run([sys.executable,'-I','-S','-B',__file__,'--child',str(readfd),str(gatefd),str(lockfd)],cwd=root,env={'HOME':str(root),'TMPDIR':str(base),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},stdout=out,stderr=out,pass_fds=(readfd,gatefd,lockfd),timeout=15)
          out.seek(0);log=out.read(8193);assert len(log)<=8192
          assert p.returncode==0 and b'NORMAL_AUDIT_REAL_CLOCK_WITH_INHERITED_GATES_PASS' in log,(p.returncode,log)
          print(log.decode().strip())
    finally:
       os.close(readfd)
       if writefd!=-1:os.close(writefd)
    assert verify()==doc and policy.ready()
    for path in (gate,root/'.luna_auditoria.lock'):
       fd=os.open(path,os.O_RDONLY)
       try:
          try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
          except BlockingIOError:pass
          else:raise AssertionError('parent lease lost')
       finally:os.close(fd)
 finally:os.close(gatefd);os.close(lockfd)
 for path in (gate,root/'.luna_auditoria.lock'):
    fd=os.open(path,os.O_RDONLY)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    finally:os.close(fd)
 print('NORMAL_SCOPE_NEGATIVES_REAP_EXACT_SEAL_AND_LEASE_PASS')
