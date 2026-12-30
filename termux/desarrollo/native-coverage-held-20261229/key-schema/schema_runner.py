"""Actual candidate watcher entry with synthetic state/results, no real provider."""
import os,sys,stat,tempfile,subprocess,hashlib,json,threading,concurrent.futures,contextlib,io
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).parent.resolve()
if sys.argv[1:]==['child']:
 sys.path.insert(0,str(here/'qa-src'))
 def deny(event,args):
  if event.startswith(('socket.','subprocess.','os.exec','os.spawn','os.posix_spawn','os.system')):raise AssertionError('external forbidden')
 sys.addaudithook(deny)
 import gestor_keys_luna as g
 assert Path(g.__file__).resolve().parent==here/'qa-src' and not g.ENV_FILE.exists() and Path.home().name.startswith('luna-key-home-')
 path=g.STATE_FILE;path.parent.mkdir(parents=True,mode=0o700)
 def actual(estado='no_configurada'):
  vals={n:g.Resultado(n,'no_configurada','falta',False) for n in g.ORDEN}
  if estado!='no_configurada':vals['groq']=g.Resultado('groq',estado,'fixture',True,'a'*10)
  return vals
 def values(estado='no_configurada'):return {n:g.asdict(v) for n,v in actual(estado).items()}
 def put(raw):path.write_bytes(raw);path.chmod(0o600)
 def write(v):put(json.dumps(v).encode())
 base=values();bad=[b'{',b'[]',b'\xff',b'null',b'{}',b'{"groq":null}',b'{"groq":{"estado":"revocada"}}',b'{"groq":{},"groq":{}}',b'['*2000+b']'*2000,b' '*65537]
 for key,value in [('proveedor','gemini'),('estado','revocada'),('configurada',0),('detalle',[]),('huella','not-a-hash')]:
  data=values();data['groq'][key]=value;bad.append(json.dumps(data).encode())
 bad += [json.dumps(base).replace('"falta"','NaN',1).encode(),json.dumps(base).replace('"groq": {','"groq": null, "groq": {',1).encode()]
 calls=[];notices=[]
 def forbidden(*a,**kw):calls.append('call');raise AssertionError('invalid state used provider')
 g.validar_todas=forbidden;g.enviar_telegram=lambda *a,**kw:notices.append(a)
 for raw in bad:
  put(raw)
  try:g.vigilar(notificar=True)
  except g.EstadoPrivadoInvalido:pass
  else:raise AssertionError('malformed state accepted')
  assert path.read_bytes()==raw and not calls and not notices
 print('INVALID_17_ACTUAL_CYCLES_PRESERVE_NO_VALIDATION_NO_NOTICE',len(bad))
 # Authentic absence: real first state, no routine notice.
 path.unlink();g.validar_todas=lambda _:actual()
 with contextlib.redirect_stdout(io.StringIO()):
  g.vigilar(notificar=True)
 assert g._cargar_estado()==values() and not notices
 print('AUTHENTIC_ABSENCE_REAL_STARTUP_SILENT')
 # Same current state no extra replace/notice (reduces disk writes).
 before=path.stat()
 with contextlib.redirect_stdout(io.StringIO()):g.vigilar(notificar=True)
 assert path.stat().st_ino==before.st_ino and not notices
 print('UNCHANGED_STATE_NO_REWRITE_NO_NOTICE')
 # Two real concurrent cycles captured the same old inode. Different result:
 # only one commits, the stale loser must not overwrite/notify.
 def race(same):
  write(values('rechazada'));notices.clear();bar=threading.Barrier(2)
  def result(_):
   bar.wait(timeout=3)
   return actual('activa' if same or threading.current_thread().name.endswith('_0') else 'limitada')
  g.validar_todas=result
  def invoke(i):
   try:g.vigilar(notificar=True);return 'OK'
   except g.EstadoPrivadoConflicto:return 'STALE'
  with contextlib.redirect_stdout(io.StringIO()):
   with concurrent.futures.ThreadPoolExecutor(2) as ex:done=list(ex.map(invoke,(0,1)))
  assert sorted(done)==(['OK','OK'] if same else ['OK','STALE']),done
  assert len(notices)==1 and 'volvió a autenticar' in notices[0][0]
  assert g._cargar_estado()['groq']['estado'] in ('activa','limitada')
 race(False);print('DIFFERENT_CONCURRENT_CYCLES_STALE_REFUSED_ONE_NOTICE')
 race(True);print('IDENTICAL_CONCURRENT_CYCLES_NOOP_ONE_NOTICE')
 # Malformed replacement while provider is in flight: preserve it and
 # never report a recovery from the stale result.
 write(values('rechazada'));notices.clear()
 def mutate(_):
  put(b'{');return actual('activa')
 g.validar_todas=mutate
 try:g.vigilar(notificar=True)
 except g.EstadoPrivadoInvalido:pass
 else:raise AssertionError('malformed concurrent replacement accepted')
 assert path.read_bytes()==b'{' and not notices
 print('INVALID_IN_FLIGHT_REPLACEMENT_PRESERVED_NO_NOTICE')
 raise SystemExit(0)
with tempfile.TemporaryDirectory(prefix='luna-key-home-') as td:
 z=subprocess.run([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'child'],env={'HOME':td,'TMPDIR':td,'PATH':os.environ['PATH'],'LANG':'C.UTF-8','PREFIX':os.environ['PREFIX'],'LD_LIBRARY_PATH':os.environ['LD_LIBRARY_PATH'],'LUNA_QA_APP_PREFIX':os.environ['LUNA_QA_APP_PREFIX']},capture_output=True,timeout=30)
 assert z.returncode==0,z.stderr.decode()[-1500:]
 print(z.stdout.decode().strip())
