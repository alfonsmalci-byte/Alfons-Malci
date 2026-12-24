"""Inert isolated QA of scan() from fixed donor 9cbfbcc0f8a6fc7d9e3de87e7fcb1fc74184a6aa.
Synthetic loaders and SQLite; no network, no production data, no installation.
"""
import sqlite3
import time
import unittest

INTERVAL = 8 * 3600


def fetch():
    raise AssertionError('Network forbidden')


def classify(job):
    return job  # synthetic prevalidated rows, not production classification


def scan(db, loader=fetch, now=None):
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


def mark_failure(db, status):
    try:
        with db:
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", (status,))
        return True
    except sqlite3.Error:
        return False


def scan_candidate(db, loader=fetch, now=None):
    now = int(time.time() if now is None else now)
    # No request unless reservation commits. Never reset a previous reservation.
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            paused = db.execute("SELECT v FROM meta WHERE k='paused'").fetchone()
            if paused and paused[0] == '1':
                return 'Búsqueda pausada por el propietario.'
            row = db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()
            if row and now - int(row[0]) < INTERVAL:
                return 'Consulta omitida: próxima ventana cada 8 horas; usa report.'
            db.execute("INSERT OR REPLACE INTO meta VALUES('attempt',?)", (str(now),))
    except (sqlite3.Error, ValueError):
        return 'Consulta no iniciada: reserva local no confirmada.'
    try:
        rows = [r for job in loader() if (r := classify(job))]
        rows = list({r[0]:r for r in rows}.values())
    except Exception as exc:
        saved = mark_failure(db, 'Error de fuente: ' + type(exc).__name__)
        return 'Consulta fallida; no hay resultados nuevos confirmados.' + ('' if saved else ' Diagnóstico no guardado.')
    try:
        with db:
            db.executemany("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)", [(*r, now) for r in rows])
            db.execute("INSERT OR REPLACE INTO meta VALUES('success',?)", (str(now),))
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ('Lectura correcta',))
    except (sqlite3.Error, UnicodeError) as exc:
        saved = mark_failure(db, 'Error de almacenamiento: ' + type(exc).__name__)
        return 'Consulta recibida; almacenamiento no confirmado, sin resultados nuevos confirmados.' + ('' if saved else ' Diagnóstico no guardado.')
    return f'Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons.'


class StorageQA(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, region TEXT, salary TEXT, publication TEXT, track TEXT, observed INTEGER);
        INSERT INTO meta VALUES('success','1'),('status','Lectura correcta'),('attempt','1');
        INSERT INTO jobs VALUES('old','Original','Synthetic','','','','','traduccion',1);''')
        self.now = INTERVAL + 1
        self.old = self.db.execute('SELECT * FROM jobs').fetchall()
        self.good = ('good','Translator','Synthetic','','','','','traduccion')
        self.bad = ('bad','Translator','Synthetic','','','','','traduccion')

    def meta(self):
        return dict(self.db.execute('SELECT k,v FROM meta'))

    def trigger(self):
        self.db.executescript("CREATE TRIGGER reject_bad BEFORE INSERT ON jobs WHEN NEW.id='bad' BEGIN SELECT RAISE(ABORT,'synthetic failure'); END;")

    def assert_preserved(self):
        self.assertEqual(self.db.execute('SELECT * FROM jobs').fetchall(),self.old)
        self.assertEqual(self.meta()['success'],'1')

    def test_original_storage_failure_unreported(self):
        self.trigger()
        with self.assertRaises(sqlite3.IntegrityError):
            scan(self.db,lambda:[self.good,self.bad],self.now)
        self.assert_preserved()
        self.assertEqual(self.meta()['status'],'Lectura correcta')

    def test_candidate_rollback_and_failure_status(self):
        self.trigger()
        msg=scan_candidate(self.db,lambda:[self.good,self.bad],self.now)
        self.assertIn('almacenamiento no confirmado',msg)
        self.assert_preserved()
        self.assertEqual(self.meta()['attempt'],str(self.now))
        self.assertEqual(self.meta()['status'],'Error de almacenamiento: IntegrityError')
        self.assertIn('omitida',scan_candidate(self.db,lambda:self.fail('Unexpected request'),self.now+1))
        self.db.execute('DROP TRIGGER reject_bad')
        self.assertIn('1 coincidencias',scan_candidate(self.db,lambda:[self.good],self.now+INTERVAL))
        self.assertEqual(self.meta()['success'],str(self.now+INTERVAL))
        self.assertEqual(self.meta()['status'],'Lectura correcta')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],2)

    def test_failure_after_writing_jobs_rolls_back(self):
        self.db.executescript("CREATE TRIGGER reject_success BEFORE INSERT ON meta WHEN NEW.k='success' BEGIN SELECT RAISE(ABORT,'synthetic failure'); END;")
        self.assertIn('almacenamiento no confirmado',scan_candidate(self.db,lambda:[self.good],self.now))
        self.assert_preserved()
        self.assertIn('Error de almacenamiento',self.meta()['status'])

    def test_no_network_if_reservation_cannot_commit(self):
        self.db.execute('PRAGMA query_only=ON')
        self.assertIn('no iniciada',scan_candidate(self.db,lambda:self.fail('Unexpected request'),self.now))
        self.assertEqual(self.meta()['attempt'],'1')
        self.assert_preserved()

    def test_storage_and_diagnostic_both_fail(self):
        def loader():
            self.db.execute('PRAGMA query_only=ON')
            return [self.good]
        msg=scan_candidate(self.db,loader,self.now)
        self.assertIn('Diagnóstico no guardado',msg)
        self.assert_preserved()
        self.assertEqual(self.meta()['attempt'],str(self.now))

    def test_source_error_and_diagnostic_both_fail(self):
        def loader():
            self.db.execute('PRAGMA query_only=ON')
            raise TimeoutError('synthetic private detail')
        msg=scan_candidate(self.db,loader,self.now)
        self.assertIn('Diagnóstico no guardado',msg)
        self.assertNotIn('private detail',msg)
        self.assert_preserved()
        self.assertEqual(self.meta()['attempt'],str(self.now))

    def test_pause_no_request(self):
        with self.db:
            self.db.execute("INSERT INTO meta VALUES('paused','1')")
        self.assertIn('pausada',scan_candidate(self.db,lambda:self.fail('Unexpected request'),self.now))
        self.assertEqual(self.meta()['attempt'],'1')
        self.assert_preserved()

    def test_unicode_failure_rolls_back(self):
        bad=(*self.bad[:2],'\ud800',*self.bad[3:])
        self.assertIn('almacenamiento no confirmado',scan_candidate(self.db,lambda:[self.good,bad],self.now))
        self.assert_preserved()
        self.assertEqual(self.meta()['status'],'Error de almacenamiento: UnicodeEncodeError')


if __name__ == '__main__':
    unittest.main(verbosity=2)
