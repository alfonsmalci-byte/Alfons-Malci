"""Offline P1 QA: compose the existing scan/pause prototype into exact .44 modules.
Input: fixed .44 delta or exact extracted module directory. No deployment or network.
Other QA (report, numeric limits, region/link/batch filters) remains to be merged.
"""
import ast, hashlib, sqlite3, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch

DIGESTS = {'luna_ingresos.py':'63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e',
           'luna_ingresos_integracion.py':'50725bfb905c2c8d9c361fbca868603b058c379d0c52bb87eb03add4ed1c4151'}
DELTA = 'b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'

def sha(raw): return hashlib.sha256(raw).hexdigest()

def sources(path):
    if path.is_dir():
        files = {name:(path/name).read_bytes() for name in DIGESTS}
    else:
        raw=path.read_bytes()
        if sha(raw)!=DELTA: raise ValueError('Unexpected delta')
        tree=ast.parse(raw.decode())
        if len(tree.body)!=1 or not isinstance(tree.body[0],ast.Assign) or len(tree.body[0].targets)!=1 or not isinstance(tree.body[0].targets[0],ast.Name) or tree.body[0].targets[0].id!='BASES': raise ValueError('Unexpected delta format')
        bases=ast.literal_eval(tree.body[0].value)
        files={}
        for name in DIGESTS:
            entries=[d[name] for d in bases.values() if name in d]
            if len(entries)!=1 or entries[0]['base'] is not None: raise ValueError('Unexpected module entry')
            files[name]=entries[0]['nuevo'].encode()
    for name,raw in files.items():
        if sha(raw)!=DIGESTS[name]: raise ValueError('Unexpected source '+name)
    return {n:b.decode() for n,b in files.items()}

# Adapt the previous qa_income_scan_pause_combined.py to the public scan API,
# actual classifier, actual database schema and adapter. No new worker.
SCAN = '''def _get(db,key,default=None):
    row=db.execute("SELECT v FROM meta WHERE k=?",(key,)).fetchone()
    return row[0] if row else default

def _put(db,key,value):
    if _get(db,key)!=value:
        db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(key,value))

def _epoch(raw):
    if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>12:
        return None
    n=int(raw)
    return n if raw==str(n) and 0<n<=253402300799 else None

def set_paused(db,value):
    if db.in_transaction: raise RuntimeError("Transacción externa")
    with db:
        db.execute("BEGIN IMMEDIATE")
        target="1" if value else "0"
        if _get(db,"paused","0")!=target:
            _put(db,"paused",target); _put(db,"pause_generation",uuid.uuid4().hex)
            if value and _get(db,"status")=="Consulta en curso":
                _put(db,"status","Consulta descartada por pausa")

def _owns(db,now,token,generation):
    return (_get(db,"attempt")==str(now) and _get(db,"attempt_token")==token
            and _get(db,"paused","0")=="0" and _get(db,"pause_generation","")==generation)

def _finish(db,now,token,generation,rows=None,error=None):
    if db.in_transaction: return False
    with db:
        db.execute("BEGIN IMMEDIATE")
        if not _owns(db,now,token,generation): return False
        if error is not None:
            _put(db,"status",error); return True
        db.executemany("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)",[(*r,now) for r in rows])
        _put(db,"success",str(now)); _put(db,"success_generation",generation); _put(db,"status","Lectura correcta")
        return True

def _failure(db,now,token,generation,error):
    try:
        if not _finish(db,now,token,generation,error=error): return "Consulta descartada; se conservan resultados anteriores."
    except sqlite3.Error:
        return "Consulta fallida; diagnóstico no guardado, se conservan resultados anteriores."
    return "Consulta fallida; se conservan resultados anteriores, sin inventar datos."

def scan(db, loader=fetch, now=None):
    if db.in_transaction: return "Consulta omitida: transacción externa."
    now=int(time.time()) if now is None else now
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            meta=dict(db.execute("SELECT k,v FROM meta"))
            if meta.get("paused","0")=="1": return "Búsqueda pausada por el propietario."
            attempt=_epoch(meta.get("attempt")); success=_epoch(meta.get("success"))
            reason=None
            if type(now) is not int or not 0<now<=253402300799: reason="reloj no válido"
            elif ("attempt" in meta and attempt is None) or ("success" in meta and success is None): reason="marca dañada"
            elif success is not None and (attempt is None or success>attempt): reason="historial incoherente"
            elif attempt is not None and attempt>now: reason="reloj anterior"
            elif meta.get("paused","0") not in ("0","1"): reason="pausa dañada"
            if reason:
                _put(db,"status","Consulta bloqueada: "+reason); return "Consulta bloqueada: "+reason
            if attempt is not None and now-attempt<INTERVAL: return "Consulta omitida: próxima ventana cada 8 horas; usa report."
            generation=meta.get("pause_generation",""); token=uuid.uuid4().hex
            _put(db,"attempt",str(now)); _put(db,"attempt_token",token); _put(db,"status","Consulta en curso")
    except sqlite3.Error: return "Consulta fallida: reserva no confirmada."
    try:
        if not _owns(db,now,token,generation): return "Consulta descartada antes de red."
    except sqlite3.Error: return "Consulta fallida: reserva no verificable."
    try:
        rows=[r for job in loader() if (r:=classify(job))]
        rows=list({r[0]:r for r in rows}.values())
    except Exception as exc:
        return _failure(db,now,token,generation,"Error de fuente: "+type(exc).__name__)
    try:
        if not _finish(db,now,token,generation,rows=rows): return "Consulta descartada; se conservan resultados anteriores."
    except (sqlite3.Error,UnicodeError) as exc:
        return _failure(db,now,token,generation,"Error de almacenamiento: "+type(exc).__name__)
    return f"Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons."

'''

def compose(files):
    for name in DIGESTS:
        if sha(files[name].encode())!=DIGESTS[name]: raise ValueError('Review required')
    c=files['luna_ingresos.py']; a=files['luna_ingresos_integracion.py']
    c=c.replace('import time\n','import time\nimport uuid\n',1)
    start=c.index('def scan('); end=c.index('def cents(',start); c=c[:start]+SCAN+'\n'+c[end:]
    start=a.index('def pause('); end=a.index('def new_alert(',start)
    a=a[:start]+'def pause(db, value):\n    return core.set_paused(db,value)\n\n'+a[end:]
    # Minimal generation/freshness gate, not a replacement for Dot's batch work.
    old='if meta.get("paused")=="1" or meta.get("status")!="Lectura correcta" or "success" not in meta:'
    new='if (meta.get("paused","0")!="0" or meta.get("status")!="Lectura correcta" or core._epoch(meta.get("success")) is None or meta.get("attempt")!=meta.get("success") or meta.get("success_generation","")!=meta.get("pause_generation","")):'
    if a.count(old)!=1: raise ValueError('Unexpected alert anchor')
    a=a.replace(old,new,1)
    a=a.replace('una consulta ya iniciada puede continuar.','una petición ya iniciada puede continuar, pero se descarta su resultado atrasado.',1)
    return {'luna_ingresos.py':c,'luna_ingresos_integracion.py':a}

def load(files,label):
    c=types.ModuleType('luna_ingresos'); a=types.ModuleType('luna_ingresos_integracion')
    with patch.dict(sys.modules,{'luna_ingresos':c,'luna_ingresos_integracion':a}):
        exec(compile(files['luna_ingresos.py'],label+'-core','exec'),c.__dict__)
        exec(compile(files['luna_ingresos_integracion.py'],label+'-adapter','exec'),a.__dict__)
    return c,a

class QA(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'synthetic.sqlite3'; self.db=C.db_open(self.path); self.addCleanup(self.db.close)
        self.other=C.db_open(self.path); self.addCleanup(self.other.close)
        self.now=100000; self.later=self.now+C.INTERVAL
        self.job=dict(id=1,title='Multilingual Translator',company_name='Synthetic',url='https://remotive.com/remote-jobs/writing/test-1',candidate_required_location='Worldwide')
        self.seed=dict(self.job,id=2,title='Translator old')
        C.scan(self.db,lambda:[self.seed],now=self.now-C.INTERVAL)
        C.record(self.db,'web',100,0,10,'synthetic','42:1')
        self.calls=0; self.msg=[]; self.owner=types.SimpleNamespace(chat_id=42)
        self.telegram=types.SimpleNamespace(enviar=lambda chat,msg:self.msg.append((chat,msg)))
    def get(self,k): return C._get(self.db,k)
    def put(self,k,v):
        with self.other: C._put(self.other,k,v)
    def no_request(self): self.fail('unexpected loader call')
    def history(self):
        self.assertEqual(self.db.execute('SELECT received FROM results').fetchall(),[(100,)])
        self.assertEqual(self.db.execute('SELECT id FROM receipts').fetchall(),[('42:1',)])
        self.assertEqual(self.db.execute("SELECT title FROM jobs WHERE id='2'").fetchone(),('Translator old',))
    def loader(self): self.calls+=1; return [self.job,self.job]
    def worker(self): return A.IncomeWorker(self.telegram,self.owner,self.path,self.loader)
    def test_original_reproduces_pause_race(self):
        def loader(): OLD[1].pause(self.other,True); OLD[1].pause(self.other,False); return [self.job]
        self.assertIn('1 coincidencias',OLD[0].scan(self.db,loader,now=self.now)); self.assertEqual(self.get('success'),str(self.now))
    def test_real_worker_discards_after_pause_resume(self):
        def loader():
            A.command('/ingresos_pausar','',42,2,path=self.path)
            A.command('/ingresos_reanudar','',42,3,path=self.path)
            return [self.job]
        w=A.IncomeWorker(self.telegram,self.owner,self.path,loader)
        with patch.object(C.time,'time',return_value=self.now): w.once()
        self.assertEqual(self.msg,[]); self.assertNotEqual(self.get('success'),str(self.now)); self.history()
        self.assertIsNone(self.db.execute("SELECT id FROM jobs WHERE id='1'").fetchone())
    def test_real_worker_recovers_and_deduplicates(self):
        w=self.worker()
        with patch.object(C.time,'time',return_value=self.now): w.once(); w.once()
        self.assertEqual(self.calls,1); self.assertEqual(len(self.msg),1); self.assertEqual(self.msg[0][0],42)
        self.assertIn('Multilingual Translator',self.msg[0][1]); self.history()
    def test_paused_after_restart(self):
        A.command('/ingresos_pausar','',42,2,path=self.path)
        with patch.object(C.time,'time',return_value=self.now): self.worker().once()
        self.assertEqual(self.calls,0); self.assertEqual(self.msg,[]); self.history()
    def test_old_alert_not_revived_by_resume(self):
        A.pause(self.other,True); A.pause(self.other,False)
        self.assertEqual(A.new_alert(self.db),''); self.history()
    def test_failure_retains_history_and_window(self):
        def loader(): raise OSError('synthetic')
        self.assertIn('fallida',C.scan(self.db,loader,now=self.now)); self.assertEqual(A.new_alert(self.db),'')
        self.assertIn('omitida',C.scan(self.db,self.no_request,now=self.now+1)); self.history()
    def test_storage_rollback(self):
        self.db.executescript("CREATE TRIGGER reject_success BEFORE INSERT ON meta WHEN NEW.k='success' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        self.assertIn('fallida',C.scan(self.db,self.loader,now=self.now)); self.assertIn('almacenamiento',self.get('status'))
        self.assertIsNone(self.db.execute("SELECT id FROM jobs WHERE id='1'").fetchone()); self.history()
        self.db.execute('DROP TRIGGER reject_success'); self.assertIn('1 coincidencias',C.scan(self.db,self.loader,now=self.later))
    def test_old_response_cannot_overwrite_new(self):
        def loader():
            A.pause(self.other,True); A.pause(self.other,False)
            self.assertIn('1 coincidencias',C.scan(self.other,lambda:[dict(self.job,title='Translator new')],now=self.later))
            return [self.job]
        self.assertIn('descartada',C.scan(self.db,loader,now=self.now)); self.assertEqual(self.get('success'),str(self.later))
        self.assertEqual(self.db.execute("SELECT title FROM jobs WHERE id='1'").fetchone(),('Translator new',)); self.history()
    def test_bad_clock_no_network(self):
        self.put('attempt','bad'); self.assertIn('marca dañada',C.scan(self.db,self.no_request,now=self.now)); self.assertEqual(A.new_alert(self.db),''); self.history()
    def test_corrupt_pause_no_network(self):
        self.put('paused','unknown'); self.assertIn('pausa dañada',C.scan(self.db,self.no_request,now=self.now)); self.assertEqual(A.new_alert(self.db),''); self.history()
    def test_real_classifier(self):
        self.assertIn('1 coincidencias',C.scan(self.db,lambda:[self.job,self.job,dict(self.job,id=9,url='http://invalid.example')],now=self.now))
        self.assertIsNone(self.db.execute("SELECT id FROM jobs WHERE id='9'").fetchone()); self.history()
    def test_external_transaction_preserved(self):
        self.db.execute("INSERT INTO receipts VALUES('42:2')"); self.assertIn('externa',C.scan(self.db,self.no_request,now=self.now))
        with self.assertRaises(RuntimeError): A.pause(self.db,True)
        self.assertTrue(self.db.in_transaction); self.db.rollback(); self.history()

if __name__=='__main__':
    base=sources(Path(sys.argv.pop(1))); OLD=load(base,'old'); candidate=compose(base); C,A=load(candidate,'candidate')
    for n,s in candidate.items(): print(n,sha(s.encode()),flush=True)
    with patch('socket.socket',side_effect=AssertionError('network prohibited')):
        unittest.main(verbosity=2)
