"""Offline-only QA: persistent pause generation, no network/Telegram.
Prototype against the exact .44 scan and pause fixtures; not a deployable patch.
"""
import ast
import hashlib
import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

INTERVAL = 28800
DELTA_SHA = 'b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'
ORIGINAL = '''def scan(db, loader=fetch, now=None):
    now = int(time.time() if now is None else now)
    # Reserva persistente de la ventana incluso si la red falla: evita peticiones duplicadas.
    with db:
        db.execute("BEGIN IMMEDIATE")
        paused = db.execute("SELECT v FROM meta WHERE k='paused'").fetchone()
        if paused and paused[0]=="1":
            return "Búsqueda pausada por el propietario."
        row = db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()
        if row and now - int(row[0]) < INTERVAL:
            return "Consulta omitida: próxima ventana cada 8 horas; usa report."
        db.execute("INSERT OR REPLACE INTO meta VALUES('attempt',?)", (str(now),))
    try:
        rows = [r for job in loader() if (r := classify(job))]
        rows = list({r[0]:r for r in rows}.values())
    except Exception as exc:
        with db:
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Error de fuente: " + type(exc).__name__,))
        return "Consulta fallida; se conservan resultados anteriores, sin inventar datos."
    with db:
        db.executemany("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)", [(*r, now) for r in rows])
        db.execute("INSERT OR REPLACE INTO meta VALUES('success',?)", (str(now),))
        db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Lectura correcta",))
    return f"Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons."

'''
ORIGINAL_PAUSE = '''def pause(db, value):
    with db:
        db.execute("INSERT OR REPLACE INTO meta VALUES('paused',?)",("1" if value else "0",))
'''

def check_fixture(path=None):
    raw=ORIGINAL.encode(); h=2166136261
    for b in raw: h=((h^b)*16777619)&0xffffffff
    assert len(raw)==1487 and h==0x878126b6
    if path:
        raw=Path(path).read_bytes(); assert hashlib.sha256(raw).hexdigest()==DELTA_SHA
        tree=ast.parse(raw.decode()); assert len(tree.body)==1 and isinstance(tree.body[0],ast.Assign)
        bases=ast.literal_eval(tree.body[0].value)
        assert any(ORIGINAL in d.get('luna_ingresos.py',{}).get('nuevo','') for d in bases.values())
        assert any(ORIGINAL_PAUSE in d.get('luna_ingresos_integracion.py',{}).get('nuevo','') for d in bases.values())

def get(db,key,default=None):
    row=db.execute('SELECT v FROM meta WHERE k=?',(key,)).fetchone()
    return row[0] if row else default

def put(db,key,value):
    db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(key,value))

def pause(db,value):
    if db.in_transaction: raise RuntimeError('transaccion externa')
    with db:
        db.execute('BEGIN IMMEDIATE')
        target='1' if value else '0'
        if get(db,'paused','0')!=target:
            put(db,'paused',target)
            put(db,'pause_generation',uuid.uuid4().hex)
            if value and get(db,'status')=='Consulta en curso':
                put(db,'status','Consulta descartada por pausa')

def scan(db,loader,now):
    # Lab fixture only: retain rate limit and prevent stale completions.
    # Compose with existing clock/storage QA before deployment.
    with db:
        db.execute('BEGIN IMMEDIATE')
        if get(db,'paused','0')=='1': return 'pausada'
        prior=get(db,'attempt')
        if prior is not None and now-int(prior)<INTERVAL: return 'omitida'
        generation=get(db,'pause_generation','')
        token=uuid.uuid4().hex
        put(db,'attempt',str(now)); put(db,'attempt_token',token)
        put(db,'status','Consulta en curso')
    try:
        rows=list({r[0]:r for r in loader()}.values()); error=None
    except Exception as exc:
        rows=[]; error=type(exc).__name__
    with db:
        db.execute('BEGIN IMMEDIATE')
        if get(db,'attempt_token')!=token or get(db,'attempt')!=str(now): return 'superada'
        if get(db,'paused','0')=='1' or get(db,'pause_generation','')!=generation:
            put(db,'status','Consulta descartada por pausa'); return 'descartada'
        if error:
            put(db,'status','Error de fuente: '+error); return 'fallida'
        db.executemany('INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',[(*r,now) for r in rows])
        put(db,'success',str(now)); put(db,'status','Lectura correcta')
    return 'correcta'

class QA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'synthetic.sqlite'; self.db=sqlite3.connect(self.path); self.other=sqlite3.connect(self.path)
        self.addCleanup(self.db.close); self.addCleanup(self.other.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,a,b,c,d,e,f,g,observed);
        CREATE TABLE results(id INTEGER PRIMARY KEY); INSERT INTO results VALUES(1);
        INSERT INTO meta VALUES('attempt','1'),('success','1'),('status','Lectura correcta');
        INSERT INTO jobs VALUES('old','old',3,4,5,6,7,8,1);''')
        self.now=INTERVAL+1; self.later=self.now+INTERVAL
        self.good=('good','good',3,4,5,6,7,8); self.new=('good','new',3,4,5,6,7,8)
        env=dict(INTERVAL=INTERVAL,fetch=self.no_request,classify=lambda x:x)
        exec(compile(ORIGINAL+ORIGINAL_PAUSE,'fixed-donor-fixture','exec'),env)
        self.old=env['scan']; self.old_pause=env['pause']
    def no_request(self):
        self.fail('unexpected loader call')
    def assert_history(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM results').fetchone(),(1,))
        self.assertEqual(self.db.execute("SELECT a FROM jobs WHERE id='old'").fetchone(),('old',))
    def test_original_pause_resume_allows_old_completion(self):
        def loader():
            self.old_pause(self.other,True); self.old_pause(self.other,False); return [self.good]
        self.old(self.db,loader,self.now)
        self.assertEqual(get(self.db,'status'),'Lectura correcta')
        self.assertEqual(get(self.db,'success'),str(self.now))
    def test_pause_discards_completion_and_retains_history(self):
        def loader(): pause(self.other,True); return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'descartada')
        self.assertEqual(get(self.db,'success'),'1'); self.assertEqual(get(self.db,'attempt'),str(self.now))
        self.assertIsNone(self.db.execute("SELECT a FROM jobs WHERE id='good'").fetchone()); self.assert_history()
    def test_pause_resume_during_request_invalidates_old_generation(self):
        def loader(): pause(self.other,True); pause(self.other,False); return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'descartada')
        self.assertEqual(get(self.db,'status'),'Consulta descartada por pausa')
        self.assertEqual(scan(self.db,self.no_request,self.now+1),'omitida'); self.assert_history()
        self.assertEqual(scan(self.db,lambda:[self.new],self.later),'correcta')
    def test_error_after_pause_not_reported_as_source_error(self):
        def loader(): pause(self.other,True); raise TimeoutError('synthetic')
        self.assertEqual(scan(self.db,loader,self.now),'descartada')
        self.assertEqual(get(self.db,'status'),'Consulta descartada por pausa')
    def test_idempotent_resume_does_not_invalidate_active_request(self):
        def loader(): pause(self.other,False); return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'correcta')
    def test_paused_after_reopen_no_request(self):
        pause(self.other,True)
        with sqlite3.connect(self.path) as reopened:
            self.assertEqual(scan(reopened,self.no_request,self.now),'pausada')
        self.assertEqual(get(self.db,'attempt'),'1'); self.assert_history()
    def test_late_completion_cannot_overwrite_new_attempt(self):
        def loader():
            pause(self.other,True); pause(self.other,False)
            self.assertEqual(scan(self.other,lambda:[self.new],self.later),'correcta'); return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'superada')
        self.assertEqual(get(self.db,'success'),str(self.later))
        self.assertEqual(self.db.execute("SELECT a FROM jobs WHERE id='good'").fetchone(),('new',)); self.assert_history()
    def test_failed_pause_write_rolls_back_both_keys(self):
        self.db.executescript("CREATE TRIGGER reject_generation BEFORE INSERT ON meta WHEN NEW.k='pause_generation' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        with self.assertRaises(sqlite3.Error): pause(self.other,True)
        self.assertIsNone(get(self.db,'paused')); self.assertIsNone(get(self.db,'pause_generation')); self.assert_history()

if __name__=='__main__':
    import sys
    check_fixture(sys.argv.pop(1) if len(sys.argv)>1 else None)
    unittest.main(verbosity=2)
