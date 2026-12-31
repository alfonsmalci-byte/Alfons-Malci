"""Directed normal-root receipt and gate scope, actual isolated named audit case."""
import fcntl,hashlib,json,os,stat,subprocess,sys,tempfile,types,resource
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
launcher_pin='9299d9b8cf434dbd0193a79afbbedde56fa41095b5a50ed0e7f097672881b2fe'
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
assert len(sys.argv)==1
raw=(stage.parent/'source-map.json').read_bytes();assert sha(raw)=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:sha(q.read_bytes()) for q in stage.glob('*.py')}==m
scope=load(here.parent/'p1-normal-audit-scope-held/normal_audit_scope_qa.py',scope_pin,'normal_scope')
with tempfile.TemporaryDirectory(prefix='luna-old-normal-home.') as a,tempfile.TemporaryDirectory(prefix='luna-maintenance-normal-qa.') as b,tempfile.TemporaryDirectory(prefix='luna-key-recovery-') as c:
 root,base,bundle=map(Path,(a,b,c));helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root)
 reg=here.parent/'p1-normal-policy-held/candidate/normal_helper_registry_qa.py'
 r=load(reg,'e28a4855bdf5b650c45083f2b53ad8183faae68d8694748b73c8329e2e3d6b26','normal_registry')
 for n,h in r.PINS.items():
    where=here.parent/'p1-normal-policy-held/candidate' if n=='adaptive_managed_workers_qa' else here.parent/'p1-helper-identity-held' if n=='managed_audit_launch_qa' else comp
    source=where/(n+'.py');data=source.read_bytes();assert sha(data)==h;put(helpers/source.name,data)
 for source,digest in ((here.parent/'p1-normal-audit-scope-held/normal_audit_scope_qa.py',scope_pin),(here/'normal_audit_launcher_qa.py',launcher_pin)):
    data=source.read_bytes();assert sha(data)==digest;put(helpers/source.name,data)
 g,mp,*_,au=r.bind_launchers(helpers)
 launcher=load(helpers/'normal_audit_launcher_qa.py',launcher_pin,'normal_launcher')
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
 gatefd=os.open(gate,os.O_RDWR|os.O_NOFOLLOW)
 try:
    fcntl.flock(gatefd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with mp.verified_imports(policy) as finder:
       L=launcher.NormalLauncher(policy,pf,base,bundle,gatefd,rp,helpers/'normal_audit_launcher_qa.py',launcher_pin,au,g,mp)
       a=L.install()
       import luna_mejora_continua as mc
       assert mc.lanzar is a.lanzar
       calls=[]
       def deny(event,args):
          if event=='subprocess.Popen':
             exe,argv,cwd,env=args
             assert list(argv[1:5])==['-I','-S','-B','-c'] and argv[5]==au.BOOTSTRAP and Path(cwd)==root
             assert argv[7]==launcher_pin and argv[8]==str(helpers/'normal_audit_launcher_qa.py')
             assert not any('SECRET' in k or 'TOKEN' in k or 'API_KEY' in k for k in env)
             calls.append(1)
          elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external forbidden')
       sys.addaudithook(deny)
       try:
          # Exact product coordinator, explicitly synthetic maintenance report.
          report={'version_luna':'8.0.44','ok':False,'verificacion_codigo_ok':False,'pendientes':[{'codigo':'qa_operacional_pendiente'}]}
          blocked=mc.ciclo(root,report);assert 'esperando verificación' in blocked['estado'] and not L.children and not calls
          report['verificacion_codigo_ok']=True
          result=mc.ciclo(root,report)
          assert 'iniciada en segundo plano' in result['estado'] and len(L.children)==len(calls)==1,result
          assert L.finish()==0
          data=a.estado(root);assert data['fuente']=='control aislado' and data['casos'][0]['estado']=='ok'
          assert a._huella_auditoria()==data['codigo_auditoria_sha256']
          assert L.children[0].poll()==0 and L.children[0].stdout.closed and L.children[0].stderr.closed
          try:os.waitpid(L.children[0].pid,os.WNOHANG)
          except ChildProcessError:pass
          else:raise AssertionError('not reaped')
          assert policy.ready() and not any(n.startswith('test_') for n in finder.loaded)
          assert L.verify()==doc
          # Actual audit lock was released after the child; admission gate stays.
          with a._bloqueo_auditoria(root) as free:assert free is not None
          probe=os.open(gate,os.O_RDONLY)
          try:
             try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
             except BlockingIOError:pass
             else:raise AssertionError('parent lease lost')
          finally:os.close(probe)
          print('NORMAL_COORDINATOR_REAL_SNAPSHOT_CHILD_BOUNDED_REAP_MAP_PASS')
       finally:L.close()
 finally:os.close(gatefd)
 fd=os.open(gate,os.O_RDONLY)
 try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 finally:os.close(fd)
 print('NORMAL_COORDINATOR_GATE_RELEASED')
