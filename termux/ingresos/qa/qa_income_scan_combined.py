"""Offline QA only; no production installation. Fixed .44 donor scan fixture.
Compose clock/storage guards and reject late results from superseded scans.
Usage: python qa_income_scan_combined.py [exact .44 delta path]
"""
import ast
import hashlib
import sqlite3
import sys
import time
import unittest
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


def verify_fixture(path=None):
    data = ORIGINAL.encode(); h=2166136261
    for b in data:
        h=((h^b)*16777619)&0xffffffff
    assert len(data)==1487 and h==0x878126b6
    if path:
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==DELTA_SHA
        tree=ast.parse(raw.decode()); assert len(tree.body)==1 and isinstance(tree.body[0],ast.Assign)
        bases=ast.literal_eval(tree.body[0].value)
        matches=[d['luna_ingresos.py']['nuevo'] for d in bases.values() if 'luna_ingresos.py' in d]
        assert len(matches)==1 and ORIGINAL in matches[0]


def epoch(raw):
    if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>12:
        return None
    n=int(raw)
    return n if raw==str(n) and 0<n<=253402300799 else None


def status_if_changed(db,status):
    current=db.execute("SELECT v FROM meta WHERE k='status'").fetchone()
    if current!=(status,):
        db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)",(status,))


def owns_attempt(db,now):
    return db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()==(str(now),)


def mark_failure(db,now,status):
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not owns_attempt(db,now):
                return 'superada'
            status_if_changed(db,status)
        return 'guardado'
    except sqlite3.Error:
        return 'no guardado'


def candidate(db,loader,now):
    # No external work without a committed reservation. A pre-existing transaction
    # belongs to the caller; refuse rather than committing/rolling it back.
    if db.in_transaction:
        return 'Consulta no iniciada: transacción externa.'
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('paused','attempt','success')"))
            if meta.get('paused')=='1':
                return 'Búsqueda pausada por el propietario.'
            attempt=epoch(meta.get('attempt')); success=epoch(meta.get('success'))
            reason=None
            if type(now) is not int or not 0<now<=253402300799:
                reason='reloj no válido'
            elif ('attempt' in meta and attempt is None) or ('success' in meta and success is None):
                reason='marca temporal dañada'
            elif success is not None and (attempt is None or success>attempt):
                reason='historial temporal incoherente'
            elif attempt is not None and attempt>now:
                reason='reloj anterior a último intento'
            if reason:
                status_if_changed(db,'Consulta bloqueada: '+reason)
                return 'Consulta bloqueada: '+reason+'; datos conservados.'
            if attempt is not None and now-attempt<INTERVAL:
                return 'Consulta omitida: próxima ventana cada 8 horas; usa report.'
            db.execute("INSERT OR REPLACE INTO meta VALUES('attempt',?)",(str(now),))
            status_if_changed(db,'Consulta en curso')
    except sqlite3.Error:
        return 'Consulta no iniciada: reserva local no confirmada.'
    try:
        rows=[r for job in loader() if (r:=classify(job))]
        rows=list({r[0]:r for r in rows}.values())
    except Exception as exc:
        result=mark_failure(db,now,'Error de fuente: '+type(exc).__name__)
        return 'Consulta fallida; diagnóstico '+result+'.'
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not owns_attempt(db,now):
                return 'Consulta superada por una reserva posterior; sin cambios.'
            db.executemany('INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',[(*r,now) for r in rows])
            db.execute("INSERT OR REPLACE INTO meta VALUES('success',?)",(str(now),))
            status_if_changed(db,'Lectura correcta')
    except (sqlite3.Error,UnicodeError) as exc:
        result=mark_failure(db,now,'Error de almacenamiento: '+type(exc).__name__)
        return 'Consulta recibida; almacenamiento no confirmado; diagnóstico '+result+'.'
    return f'Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons.'


def classify(row):
    return row  # prevalidated synthetic data, not production classification


class QA(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        path=Path(self.tmp.name)/'synthetic.sqlite'
        self.db=sqlite3.connect(path); self.other=sqlite3.connect(path)
        self.addCleanup(self.db.close);self.addCleanup(self.other.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,a,b,c,d,e,f,g,observed);
        CREATE TABLE results(id INTEGER PRIMARY KEY); INSERT INTO results VALUES(1);
        INSERT INTO meta VALUES('attempt','1'),('success','1'),('status','Lectura correcta');
        INSERT INTO jobs VALUES('old','old',3,4,5,6,7,8,1);''')
        self.now=INTERVAL+1; self.later=self.now+INTERVAL
        self.good=('good','good',3,4,5,6,7,8);self.new=('good','new',3,4,5,6,7,8)
        env=dict(time=time,INTERVAL=INTERVAL,fetch=self.no_request,classify=classify)
        exec(compile(ORIGINAL,'fixed-donor-scan','exec'),env);self.old=env['scan']
    def no_request(self):
        self.fail('unexpected loader call')
    def meta(self):
        return dict(self.db.execute('SELECT k,v FROM meta'))
    def setmeta(self,k,v):
        with self.db:self.db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(k,v))
    def assert_history(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM results').fetchone(),(1,))
        self.assertEqual(self.db.execute("SELECT a FROM jobs WHERE id='old'").fetchone(),('old',))
    def test_original_late_success_reverts_newer_success(self):
        def loader():
            self.old(self.other,lambda:[self.new],self.later)
            return [self.good]
        self.old(self.db,loader,self.now)
        self.assertEqual(self.meta()['attempt'],str(self.later))
        self.assertEqual(self.meta()['success'],str(self.now))
        self.assertEqual(self.db.execute("SELECT a FROM jobs WHERE id='good'").fetchone(),('good',))
    def test_late_success_preserves_newer_result(self):
        def loader():
            candidate(self.other,lambda:[self.new],self.later)
            return [self.good]
        self.assertIn('superada',candidate(self.db,loader,self.now))
        self.assertEqual(self.meta()['success'],str(self.later))
        self.assertEqual(self.db.execute("SELECT a FROM jobs WHERE id='good'").fetchone(),('new',));self.assert_history()
    def test_late_failure_preserves_newer_status(self):
        def loader():
            candidate(self.other,lambda:[self.new],self.later)
            raise TimeoutError('private synthetic text')
        self.assertIn('superada',candidate(self.db,loader,self.now))
        self.assertEqual(self.meta()['status'],'Lectura correcta'); self.assertEqual(self.meta()['success'],str(self.later))
    def test_corrupt_marks_no_repeated_write(self):
        self.setmeta('attempt','bad')
        self.assertIn('dañada',candidate(self.db,self.no_request,self.now))
        count=self.db.total_changes
        self.assertIn('dañada',candidate(self.db,self.no_request,self.now))
        self.assertEqual(self.db.total_changes,count);self.assertEqual(self.meta()['attempt'],'bad');self.assert_history()
    def test_corrupt_diagnostic_failure_no_request(self):
        self.setmeta('attempt','bad');self.db.execute('PRAGMA query_only=ON')
        self.assertIn('no iniciada',candidate(self.db,self.no_request,self.now));self.assertEqual(self.meta()['attempt'],'bad')
    def test_missing_attempt_with_success(self):
        with self.db:self.db.execute("DELETE FROM meta WHERE k='attempt'")
        self.assertIn('incoherente',candidate(self.db,self.no_request,self.now));self.assert_history()
    def test_clock_rollback_and_interval(self):
        self.setmeta('attempt',str(self.now))
        self.assertIn('reloj anterior',candidate(self.db,self.no_request,self.now-1))
        self.assertIn('omitida',candidate(self.db,self.no_request,self.later-1))
        self.assertIn('1 coincidencias',candidate(self.db,lambda:[self.good],self.later));self.assert_history()
    def test_storage_rollback_reservation_and_recovery(self):
        self.db.executescript("CREATE TRIGGER reject_success BEFORE INSERT ON meta WHEN NEW.k='success' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        self.assertIn('almacenamiento no confirmado',candidate(self.db,lambda:[self.good],self.now))
        self.assertEqual(self.meta()['attempt'],str(self.now));self.assertEqual(self.meta()['success'],'1');self.assertIn('Error de almacenamiento',self.meta()['status'])
        self.assertIsNone(self.db.execute("SELECT a FROM jobs WHERE id='good'").fetchone())
        self.assertIn('omitida',candidate(self.db,self.no_request,self.now+1))
        self.db.execute('DROP TRIGGER reject_success')
        self.assertIn('1 coincidencias',candidate(self.db,lambda:[self.good],self.later));self.assert_history()
    def test_storage_and_diagnosis_failure_visible(self):
        def loader():
            self.db.execute('PRAGMA query_only=ON'); return [self.good]
        self.assertIn('diagnóstico no guardado',candidate(self.db,loader,self.now));self.assertEqual(self.meta()['status'],'Consulta en curso');self.assertEqual(self.meta()['success'],'1')
    def test_pause_no_request(self):
        self.setmeta('paused','1');self.assertIn('pausada',candidate(self.db,self.no_request,self.now));self.assertEqual(self.meta()['attempt'],'1')
    def test_transaction_not_rolled_back(self):
        self.db.execute('INSERT INTO results VALUES(2)')
        self.assertIn('transacción externa',candidate(self.db,self.no_request,self.now));self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT count(*) FROM results').fetchone(),(2,));self.assertEqual(self.other.execute('SELECT count(*) FROM results').fetchone(),(1,));self.db.rollback()
    def test_reservation_visible_before_loader(self):
        def loader():
            self.assertEqual(dict(self.other.execute('SELECT k,v FROM meta'))['status'],'Consulta en curso')
            self.assertIn('omitida',candidate(self.other,self.no_request,self.now+1));return [self.good]
        self.assertIn('1 coincidencias',candidate(self.db,loader,self.now))


if __name__=='__main__':
    verify_fixture(Path(sys.argv.pop(1)) if len(sys.argv)>1 else None)
    unittest.main(verbosity=2)
