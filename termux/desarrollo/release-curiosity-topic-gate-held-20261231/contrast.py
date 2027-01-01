"""Synthetic only. Deny every network syscall before it reaches DNS/transport."""
import hashlib,json,os,sys,sqlite3,tempfile,pathlib,importlib.util,contextlib
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
here=Path(__file__).resolve().parent
stage=here.parent/'p1-voice-composition-held/stage'
raw=(stage.parent/'source-map.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='49da86c21ff7b6e077c13920261f3669cdf9457791553480e3e1d2991785afd0'
m=json.loads(raw);assert {q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in stage.glob('*.py')}==m
name=sys.argv[1];assert name in ('baseline','candidate')
sys.path.insert(0,str(stage));path=here/f'{name}.py'
sp=importlib.util.spec_from_file_location('luna_curiosidad',path);c=importlib.util.module_from_spec(sp);sys.modules[sp.name]=c;sp.loader.exec_module(c)
secret='Investigar contacto demo%40example.invalid'
encoded='Revisar texto gsk%255F'+'SYNTHETICNOTAREALKEY0123456789'
plain='Revisar texto gsk_'+'SYNTHETICNOTAREALKEY0123456789'
public='Historia de SQLite y tablas'
queries=[]
def audit(event,args):
 if event.startswith('socket.'):
  queries.append(event);raise OSError('synthetic audit: network denied before socket syscall')
 elif event in ('os.system','subprocess.Popen','os.exec','os.posix_spawn'):raise AssertionError(event)
sys.addaudithook(audit)
with tempfile.TemporaryDirectory(prefix='luna-private-curiosity-') as tmp:
 root=Path(tmp);os.environ['HOME']=str(root);c.cerebro.fijar_modo('nube')
 assert c.mantenimiento_disponible()[0],c.mantenimiento_disponible()
 C=c.Curiosidad(root)
 with contextlib.closing(C._db()):pass
 for i,topic in enumerate((secret,encoded,plain)):
  out=C.agregar(topic)
  if name=='baseline': assert 'en cola' in out,(i,out)
  else: assert 'sin datos personales' in out,(i,out)
 # Simulate persisted historical record without exposing topic to report.
 with sqlite3.connect(C.ruta) as db:
  db.execute('DELETE FROM temas WHERE origen=?',('usuario',))
  db.execute('INSERT INTO temas(clave,tema,origen,evidencia,fecha) VALUES (?,?,?,?,?)',(c.clave(encoded),encoded,'usuario','{"fuentes":[],"coincidencias":[]}',123))
  key=db.execute('SELECT id FROM temas WHERE clave=?',(c.clave(encoded),)).fetchone()[0]
 before=len(queries);out=C.ejecutar();after=len(queries)
 with sqlite3.connect(C.ruta) as db:
  vals=db.execute('SELECT estado,intentos,evidencia,fecha,proxima FROM temas WHERE id=?',(key,)).fetchone()
  clock=db.execute('SELECT ultimo FROM reloj').fetchone()
 assert vals[2:4]==('{"fuentes":[],"coincidencias":[]}',123)
 if name=='baseline':
  assert (after-before)>0,(out,queries);assert clock and vals[0]=='sin_fuentes' and vals[1]==1,vals
  print('BASELINE_3_TOPICS_ACCEPTED_HISTORIC_ENCODED_QUERY_REACHES_DNS_BOUNDARY_NETWORK_DENIED',after-before)
 else:
  assert after==before and vals[0]=='tema_retenido' and vals[1]==0 and not clock and vals[4]>0,(out,vals,clock,queries)
  assert encoded not in out and 'retenido' in out
  for topic in (secret,encoded,plain,'Una cuenta Bearer SYNTHETICNOTAREALKEY012345','Consulta https%3A%2F%2Fexample.invalid','Contacto %252540example.invalid','Número %31%32%33%34%35%36%37'):
   before=len(queries);assert c.investigar(topic)=={'fuentes':[],'coincidencias':[]};assert len(queries)==before
  assert all(c.tema_publico(t) for t in c.SEMILLAS)
  assert c.tema_publico('Mejorar rendimiento 20%')
  assert 'en cola' in C.agregar(public)
  before=len(queries);out=C.ejecutar();assert 'sin_fuentes' in out and len(queries)>before,(out,queries)
  assert '24 horas' in C.ejecutar();assert 'sin_fuentes' in C.resumen()
  print('CANDIDATE_3_INPUTS_REJECTED_HISTORIC_RECORD_HELD_BEFORE_DNS_PRIOR_EVIDENCE_AND_QUOTA_PRESERVED_PUBLIC_ACTIVE_REAL_DNS_DENIED')
