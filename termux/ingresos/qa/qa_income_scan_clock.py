"""QA only: reproduce scan clock/metadata failure from fixed .44 delta.
No network, user data, production install or changes to catalogue.
Optional argument: path to the exact delta; verifies SHA and fixture.
"""
import ast
import hashlib
import sqlite3
import sys
import time
import unittest
from pathlib import Path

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
ANCHOR = '''        row = db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()
        if row and now - int(row[0]) < INTERVAL:
            return "Consulta omitida: próxima ventana cada 8 horas; usa report."
'''
REPLACEMENT = '''        meta = dict(db.execute("SELECT k,v FROM meta WHERE k IN ('attempt','success')"))
        def epoch(raw):
            if not isinstance(raw, str) or not raw.isascii() or not raw.isdecimal() or len(raw)>12:
                return None
            value = int(raw)
            return value if raw==str(value) and 0<value<=253402300799 else None
        attempt = epoch(meta.get("attempt"))
        success = epoch(meta.get("success"))
        reason = None
        if not 0<now<=253402300799:
            reason = "reloj no válido"
        elif ("attempt" in meta and attempt is None) or ("success" in meta and success is None):
            reason = "marca temporal dañada"
        elif success is not None and (attempt is None or success>attempt):
            reason = "historial temporal incoherente"
        elif attempt is not None and attempt>now:
            reason = "reloj anterior a último intento"
        if reason:
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Consulta bloqueada: "+reason,))
            return "Consulta bloqueada: "+reason+"; datos conservados."
        if attempt is not None and now-attempt<INTERVAL:
            return "Consulta omitida: próxima ventana cada 8 horas; usa report."
'''


def verify_fixture(path=None):
    data = ORIGINAL.encode()
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xffffffff
    if len(data)!=1487 or h!=0x878126b6:
        raise ValueError('Fixture differs from retrieved source')
    if path:
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest()!=DELTA_SHA:
            raise ValueError('Wrong delta')
        tree = ast.parse(raw.decode())
        assert len(tree.body)==1 and isinstance(tree.body[0],ast.Assign)
        bases = ast.literal_eval(tree.body[0].value)
        matches = [d['luna_ingresos.py']['nuevo'] for d in bases.values() if 'luna_ingresos.py' in d]
        assert len(matches)==1 and ORIGINAL in matches[0]


def compose(source):
    if source.count(ANCHOR)!=1:
        raise ValueError('Review required: scan anchor changed')
    return source.replace(ANCHOR, REPLACEMENT, 1)


def load(source):
    env = dict(time=time, INTERVAL=28800, fetch=lambda: [], classify=lambda x:x)
    exec(compile(source,'scan-fixture','exec'),env)
    return env['scan']


class QA(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.addCleanup(self.db.close)
        self.db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE jobs(id TEXT PRIMARY KEY,a,b,c,d,e,f,g,observed); CREATE TABLE results(id INTEGER PRIMARY KEY); INSERT INTO jobs VALUES(1,2,3,4,5,6,7,8,100); INSERT INTO results VALUES(1);')
        self.old=load(ORIGINAL); self.new=load(compose(ORIGINAL)); self.calls=0
    def loader(self):
        self.calls+=1
        return []
    def meta(self, **kw):
        with self.db:
            self.db.executemany('INSERT OR REPLACE INTO meta VALUES(?,?)',kw.items())
    def get(self,k):
        return self.db.execute('SELECT v FROM meta WHERE k=?',(k,)).fetchone()[0]
    def run_scan(self, now=40000):
        return self.new(self.db,self.loader,now=now)
    def assert_history(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],1)
        self.assertEqual(self.db.execute('SELECT count(*) FROM results').fetchone()[0],1)
        self.assertEqual(self.calls,0)
    def test_original_invalid_attempt_raises_without_diagnosis(self):
        self.meta(attempt='bad',success='100',status='Lectura correcta')
        with self.assertRaises(ValueError): self.old(self.db,self.loader,now=40000)
        self.assertEqual(self.get('status'),'Lectura correcta'); self.assert_history()
    def test_invalid_attempt_is_diagnostic_and_preserved(self):
        for raw in ('bad','-1','0','000100','１２３','9'*100):
            self.meta(attempt=raw,success='100',status='Lectura correcta')
            self.assertIn('marca temporal dañada',self.run_scan());self.assertEqual(self.get('attempt'),raw);self.assertEqual(self.get('success'),'100');self.assertIn('bloqueada',self.get('status'))
        self.assert_history()
    def test_invalid_success_blocks_without_discarding_history(self):
        self.meta(attempt='100',success='bad')
        self.assertIn('marca temporal dañada',self.run_scan()); self.assertEqual(self.get('success'),'bad');self.assert_history()
    def test_missing_attempt_with_success_is_not_first_run(self):
        self.meta(success='100')
        self.assertIn('historial temporal incoherente',self.run_scan());self.assert_history()
        self.assertIsNone(self.db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone())
    def test_success_newer_than_attempt(self):
        self.meta(attempt='100',success='200')
        self.assertIn('historial temporal incoherente',self.run_scan()); self.assert_history()
    def test_clock_rollback_waits_full_interval(self):
        self.meta(attempt='100000',success='100000',status='Lectura correcta')
        self.assertIn('reloj anterior',self.run_scan(99999));self.assertEqual(self.get('attempt'),'100000');self.assert_history()
        self.assertIn('omitida',self.run_scan(128799));self.assert_history()
        self.assertIn('0 coincidencias',self.run_scan(128800));self.assertEqual(self.calls,1);self.assertEqual(self.get('attempt'),'128800')
    def test_first_run_and_due_window(self):
        self.assertIn('0 coincidencias',self.run_scan(100));self.assertEqual(self.calls,1)
        self.assertIn('omitida',self.run_scan(28899));self.assertEqual(self.calls,1)
        self.assertIn('0 coincidencias',self.run_scan(28900));self.assertEqual(self.calls,2)
    def test_pause_even_with_corrupt_history(self):
        self.meta(paused='1',attempt='bad',status='Lectura correcta')
        self.assertIn('pausada',self.run_scan());self.assertEqual(self.get('status'),'Lectura correcta');self.assert_history()
    def test_invalid_now_does_not_consume_window(self):
        self.meta(attempt='100',success='100')
        self.assertIn('reloj no válido',self.run_scan(0));self.assertEqual(self.get('attempt'),'100');self.assert_history()


if __name__=='__main__':
    verify_fixture(Path(sys.argv.pop(1)) if len(sys.argv)>1 else None)
    unittest.main(verbosity=2)
