"""Held host-only real V3 entry: active privacy gate, source-free public retry, inherited locks."""
import hashlib,json,os,sys,sqlite3,tempfile,importlib.util,contextlib,fcntl
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent;comp=here.parent/'p1-voice-composition-held/composed';stage=here/'fixture-stage'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pinned(p,h):
 b=p.read_bytes();assert sha(b)==h,(p.name,sha(b));return b
r=json.loads(pinned(here/'composition-receipt.json','61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c'))
m=json.loads(pinned(here/'source-map.json',r['source_map']));assert {x.name:sha(x.read_bytes()) for x in stage.glob('*.py')}==m
role=json.loads(pinned(here/'role-ledger.json',r['role_ledger']));assert role['canonical_product_map_sha256']==r['source_map']
# No physical/device network: run inside nontargeted private user/network namespace.
assert not any(x.split()[1]=='00000000' for x in Path('/proc/net/route').read_text().splitlines()[1:])
raw=pinned(comp/'adaptive_lifecycle_seal_qa.py','a294cb099ce8bc7eb899db80d6ae10f82abfd873b8f7506e1cba5ecce6e868ce')
oldmp='476cf820365054b6bd0f64b72c3c4cceebbc337a02bb330e045f9348ff411f7d';oldrole='82a2edb66add8c27db448d9901718299df759218a892ab11e2bfb19fe1948d46'
mpb=pinned(comp/'adaptive_managed_maintenance_qa.py',oldmp);assert mpb.count(oldrole.encode())==1
mpnew=mpb.replace(oldrole.encode(),r['role_ledger'].encode());mppin=sha(mpnew)
oldworker='0c093dda0cd0c234b4eff959f7b6a9974e07402b56b3dd79bd79ab9d48032a3f';wb=pinned(here.parent/'p1-normal-policy-held/candidate/adaptive_managed_workers_qa.py',oldworker)
oldcur,newcur=r['source_delta']['luna_curiosidad.py'];assert wb.count(oldcur.encode())==wb.count(oldmp.encode())==1
wn=wb.replace(oldcur.encode(),newcur.encode()).replace(oldmp.encode(),mppin.encode());wp=sha(wn)
for n,b in [('adaptive_managed_maintenance_qa.py',mpnew),('adaptive_managed_workers_qa.py',wn)]:
 compile(b,n,'exec');(here/n).write_bytes(b)
print('PIN_CHANGED_ONLY',mppin,wp,flush=True)
with tempfile.TemporaryDirectory(prefix='luna-curiosity-managed-') as name:
 base=Path(name);root=base/'root';root.mkdir(mode=0o700);helpers=base/'helpers';helpers.mkdir(mode=0o700)
 os.environ['HOME']=str(root);os.environ['TMPDIR']=str(base);tempfile.tempdir=str(base)
 # Compose and execute the single current registry, not a second helper authority.
 rr=json.loads(pinned(here/'retarget-receipt.json','a90d1315edc3fac69c62616c2b6e7deef1adb0a93bf404f95e5e66de2a533c70'))
 rp='007b8f693d4658e762fa797d547c5e9451345cd2aef1081bfa72b96c54b2779f';regraw=pinned(here/'retarget/normal_helper_registry_qa.py',rp)
 ns={'__file__':str(helpers/'normal_helper_registry_qa.py'),'__name__':'normal_registry'};exec(compile(regraw,ns['__file__'],'exec'),ns)
 for n,h in ns['PINS'].items():
  b=pinned(here/'retarget'/(n+'.py'),h);p=helpers/(n+'.py');p.write_bytes(b);p.chmod(0o600)
 g,mp,st,oc,des,ct,ap,pdf,ocr,wk,au=ns['bind_launchers'](helpers)
 assert wk.load_helpers(helpers)==au.load_helpers(helpers)==(g,mp)
 assert ct.PACKAGE_PIN==au.PACKAGE==r['delta'] and st.DELTA_PIN==r['delta'] and st.NEW_PIN_MAP==r['package_map'] and pdf.PACKAGE_PIN==r['delta'] and pdf.MAP_PIN==r['source_map']
 assert ns['PINS']['adaptive_managed_workers_qa']==wp and ns['PINS']['adaptive_managed_maintenance_qa']==mppin
 (helpers/'map.json').write_bytes(pinned(here/'map.json',r['package_map']));(helpers/'map.json').chmod(0o600)
 (helpers/'delta.literal').write_bytes(pinned(here/'delta.literal',r['delta']));(helpers/'delta.literal').chmod(0o600)
 print('FULL_ELEVEN_HELPER_REGISTRY_REBOUND_EXACT',flush=True)
 active=root/g.SEALS[0];active.mkdir(mode=0o700)
 for n,h in m.items():
  b=(stage/n).read_bytes();assert sha(b)==h
  for d in (root,active):
   p=d/n;p.write_bytes(b);p.chmod(0o600)
 for n in g.LOCKS:(root/n).touch(mode=0o600)
 (active/'manifest.json').write_bytes(g.json_bytes({'version':'8.0.44','creado':'QA_TOPIC_GATE_FIXTURE','files':m}));(active/'manifest.json').chmod(0o600)
 extra='test_preserved_probe.py';eb=b'raise AssertionError("preserved probe executed")\n';p=root/extra;p.write_bytes(eb);p.chmod(0o600)
 pd=mp.make_policy(m,{extra:sha(eb)},r['delta'],None,{n:0o600 for n in [*m,extra]});pf=base/'policy.json';pin=mp.save_policy(pf,pd);policy=mp.ManagedPolicy.load(root,pf,pin,r['delta']);assert policy.ready()
 cfg={'root':str(root),'policy':str(pf),'pin':pin,'package':r['delta'],'base':str(helpers),'helper':wp,'python':str(Path(sys.executable).resolve()),'parent':os.getpid(),'uid':os.getuid()}
 with mp.verified_imports(policy) as finder:
  W=wk.Worker(cfg,parent_policy=policy);W.install()
  import luna_curiosidad as cur
  cur.cerebro.fijar_modo('nube');assert cur.mantenimiento_disponible()[0]
  C=cur.Curiosidad(root)
  with contextlib.closing(C._db()):pass
  encoded='Contacto demo%2540example.invalid';evidence='{"fuentes":[],"coincidencias":[]}'
  with sqlite3.connect(C.ruta) as db:
   db.execute('INSERT INTO temas(clave,tema,origen,evidencia,fecha) VALUES (?,?,?,?,?)',(cur.clave(encoded),encoded,'usuario',evidence,123));i=db.execute('SELECT last_insert_rowid()').fetchone()[0]
  calls=[]
  def audit(event,args):
   if event=='subprocess.Popen':
    exe,argv,cwd,env=args;assert argv[1:5]==['-I','-S','-B','-c'] and argv[5]==wk.BOOTSTRAP and Path(cwd)==root and Path(exe).resolve()==Path(sys.executable).resolve()
    assert all(not any(x in k for x in ('SECRET','TOKEN','API_KEY')) for k in env);calls.append(1)
   elif event.startswith(('socket.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError(event)
  sys.addaudithook(audit)
  with policy.open_maintenance() as stream:
   fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
   with W.maintenance_handoff(stream):
    ans=C.ciclo_servicio();assert 'Tema retenido' in ans and encoded not in ans,ans
    with sqlite3.connect(C.ruta) as db:
     assert db.execute('SELECT estado,intentos,fallos,evidencia,fecha FROM temas WHERE id=?',(i,)).fetchone()==('tema_retenido',0,0,evidence,123)
     assert not db.execute('SELECT ultimo FROM reloj').fetchone()
    assert len(calls)==1
    assert 'en cola' in C.agregar('Historia de SQLite y tablas')
    ans=C.ciclo_servicio();assert 'sin_fuentes' in ans,ans
    assert len(calls)==2
    assert '24 horas' in C.ciclo_servicio() and len(calls)==2
    with sqlite3.connect(C.ruta) as db:
     assert db.execute('SELECT estado,intentos FROM temas WHERE tema=?',('Historia de SQLite y tablas',)).fetchone()==('sin_fuentes',1)
     assert db.execute('SELECT ultimo FROM reloj').fetchone()
    probe=os.open(root/g.LOCKS[1],os.O_RDONLY)
    try:
     try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
     except BlockingIOError:pass
     else:raise AssertionError('maintenance lock lost')
    finally:os.close(probe)
   # Channel lock free after child exit; real inherited maintenance remains owned.
   probe=os.open(root/g.LOCKS[0],os.O_RDONLY)
   try:fcntl.flock(probe,fcntl.LOCK_EX|fcntl.LOCK_NB)
   finally:os.close(probe)
  assert policy.ready() and (root/extra).read_bytes()==eb
  assert not any(n.startswith('test_') for n in finder.loaded)
  try:os.waitpid(-1,os.WNOHANG)
  except ChildProcessError:pass
  else:raise AssertionError('child not reaped')
  print('ACTUAL_ACTIVE_CURIO_FULL_REGISTRY_TWO_CHILDREN_HISTORIC_RETAINED_PUBLIC_NO_SOURCE_DAILY_LIMIT_LOCK_REAP_MAP_PASS',flush=True)
