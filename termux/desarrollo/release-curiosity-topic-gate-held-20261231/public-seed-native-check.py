"""Held native emulator V3 entry: genuine fixed public documentary seed, inherited locks."""
import hashlib,json,os,sys,sqlite3,tempfile,importlib.util,contextlib,fcntl
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent;stage=here/'fixture-stage'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pinned(p,h):
 b=p.read_bytes();assert sha(b)==h,(p.name,sha(b));return b
r=json.loads(pinned(here/'composition-receipt.json','61a9ea1b17188e1d60431e38248a7951ab27cac73182911b46980ee4fa25716c'))
m=json.loads(pinned(here/'source-map.json',r['source_map']));assert {x.name:sha(x.read_bytes()) for x in stage.glob('*.py')}==m
role=json.loads(pinned(here/'role-ledger.json',r['role_ledger']));assert role['canonical_product_map_sha256']==r['source_map']
# Actual signed Android 15 application UID; host permits only the two fixed public documentary endpoints.
import subprocess,stat
assert os.getuid()>=10000 and sys.version_info[:3]==(3,14,11)
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1' and subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
assert Path(sys.executable).resolve().parent.parent==here.parent/'runtime'
mppin='b8d19d5c2bdb56bb7b36a6a0b2fe50d98834bc374529b6dc8ba0b2e311a5fd7f';wp='572928b9e51cd6d1c464991919310f9ca39a63dc25dcf3667d597776d30cf4f5'
print('NATIVE_TOPIC_EXACT_206_REAL_UID',os.getuid(),flush=True)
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
 lib=Path(sys.executable).resolve().parent.parent/'lib';stlib=lib.stat();runtime_lib={'path':str(lib),'dev':stlib.st_dev,'ino':stlib.st_ino,'uid':stlib.st_uid,'mode':stat.S_IMODE(stlib.st_mode)}
 cfg={'runtime_lib':runtime_lib,'root':str(root),'policy':str(pf),'pin':pin,'package':r['delta'],'base':str(helpers),'helper':wp,'python':str(Path(sys.executable).resolve()),'parent':os.getpid(),'uid':os.getuid()}
 with mp.verified_imports(policy) as finder:
  W=wk.Worker(cfg,parent_policy=policy);W.install()
  import luna_curiosidad as cur
  cur.cerebro.fijar_modo('nube');assert cur.mantenimiento_disponible()[0]
  C=cur.Curiosidad(root)
  with contextlib.closing(C._db()):pass
  # No owner query, history or credentials: only the first built-in public seed.
  topic='SQLite memoria e índices'
  assert cur.SEMILLAS[topic]==('https://www.sqlite.org/fts5.html','https://docs.python.org/3/library/sqlite3.html')
  with sqlite3.connect(C.ruta) as db:
   assert db.execute('SELECT tema FROM temas ORDER BY id LIMIT 1').fetchone()==(topic,)
   assert not db.execute('SELECT ultimo FROM reloj').fetchone()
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
    ans=C.ciclo_servicio();print('PUBLIC_SEED_WORKER_RESULT',ans,flush=True)
    assert len(calls)==1
    with sqlite3.connect(C.ruta) as db:
     row=db.execute('SELECT id,estado,intentos,fallos,evidencia,fecha FROM temas WHERE tema=?',(topic,)).fetchone()
     assert row is not None
     i,state,attempts,failures,raw,date=row
     print('PUBLIC_SEED_DURABLE_STATE',state,attempts,failures,bool(raw),flush=True)
     assert state in ('una_fuente','dos_dominios') and attempts==1 and failures==0 and raw and date>0
     ev=json.loads(raw);sources=ev['fuentes']
     assert len(sources) in (1,2) and len({cur.dominio(x['url']) for x in sources})==len(sources)
     from urllib.parse import urlparse
     assert all(urlparse(x['url']).scheme=='https' and urlparse(x['url']).hostname in ('www.sqlite.org','docs.python.org') and x['extracto'].strip() and x['fecha'] for x in sources)
     reports=db.execute('SELECT fecha,informe FROM informes_web').fetchall()
     assert len(reports)==1 and reports[0][0]==date and json.loads(reports[0][1])==cur.informe_automatico(topic,ev,date)
     assert db.execute('SELECT ultimo FROM reloj').fetchone()
     print('PUBLIC_SEED_REAL_DOCUMENT_SOURCES',len(sources),sorted(cur.dominio(x['url']) for x in sources),flush=True)
    text=C.conocimiento(str(i))
    assert all(x['url'] in text and x['extracto'] in text for x in sources)
    assert '24 horas' in C.ciclo_servicio() and len(calls)==1
    with sqlite3.connect(C.ruta) as db:
     assert db.execute('SELECT evidencia,fecha FROM temas WHERE id=?',(i,)).fetchone()==(raw,date)
     assert db.execute('SELECT COUNT(*) FROM informes_web').fetchone()==(1,)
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
  print('ACTUAL_CURIO_FIXED_PUBLIC_SEED_DURABLE_ONE_CHILD_DAILY_LIMIT_LOCK_REAP_MAP_PASS',flush=True)
