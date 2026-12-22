"""P1 offline QA: consistent read snapshot for Ingresos reports.
Pinned 8.0.44 candidate, synthetic SQLite WAL DBs only. Not a release.
Optional argument: exact extracted luna_ingresos.py to guard fixture.
"""
import datetime as dt
import hashlib
import sqlite3
import tempfile
import unittest
import sys
from contextlib import contextmanager
from pathlib import Path

SOURCE_SHA = '63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e'
ORIGINAL = '''def report(db):
    meta = dict(db.execute("SELECT k,v FROM meta"))
    lines = ["LUNA INGRESOS — investigación privada y presupuesto cero", "Fuente: Remotive (publicación retrasada 24 h). " + meta.get("status", "Sin consulta todavía.")]
    if "success" in meta:
        ts = dt.datetime.fromtimestamp(int(meta["success"]), dt.timezone.utc)
        lines.append("Última lectura correcta UTC: " + ts.isoformat())
        for track, (pattern, action) in TRACKS.items():
            items = db.execute("SELECT title,company,url,region,salary,publication FROM jobs WHERE observed=? AND track=? ORDER BY publication DESC LIMIT 3",(int(meta["success"]),track)).fetchall()
            count = db.execute("SELECT COUNT(*) FROM jobs WHERE observed=? AND track=?",(int(meta["success"]),track)).fetchone()[0]
            lines.append(f"\\n{track}: {count} coincidencias en muestra, no tamaño del mercado. {action}")
            for title, company, url, region, salary, pub in items:
                lines.append(f"- {title} — {company} | zona: {region or 'sin dato'} | salario anunciado: {salary or 'sin dato'} | {pub or 'fecha desconocida'} | Remotive: {url}")
    else:
        lines.extend(f"- {track}: {action}" for track, (_,action) in TRACKS.items())
    lines.append("\\nResultados registrados por el propietario (no verificados bancariamente):")
    rows = db.execute("SELECT track,COUNT(*),SUM(received),SUM(cost),SUM(minutes) FROM results GROUP BY track ORDER BY SUM(received)-SUM(cost) DESC").fetchall()
    for track, n, income, cost, mins in rows:
        net = income-cost
        rate = f"{net*60/mins/100:.2f} EUR/h" if mins else "sin dato de tiempo"
        lines.append(f"- {track}: {n} registros, ingresos {income/100:.2f} EUR, costes {cost/100:.2f} EUR, margen antes de impuestos {net/100:.2f} EUR, {rate}")
    if not rows:
        lines.append("Sin ingresos comprobados. Probar un servicio pequeño antes de contratar nube.")
    trained=[(track,(income-cost)*60/mins/100,n) for track,n,income,cost,mins in rows if n>=3 and mins>0]
    if trained:
        best=max(trained,key=lambda x:x[1])
        lines.append(f"Prioridad aprendida de registros: {best[0]} ({best[1]:.2f} EUR/h; {best[2]} registros). Es un dato histórico, no una predicción. Revisar alternativas sin gasto.")
    else:
        lines.append("Aprendizaje: faltan al menos 3 resultados por actividad con tiempo registrado; no se presume rentabilidad.")
    lines.append(WARNING + " Toda candidatura, contacto, contratación o gasto requiere decisión del propietario.")
    return "\\n".join(lines)
'''

# Proposed wrapper: use on the entire read operation, including the adapter's
# pause/status prefix, and only with code that does not commit or roll back.
@contextmanager
def read_snapshot(db):
    db.execute('SAVEPOINT luna_income_report_snapshot')
    try:
        yield
    except BaseException:
        db.execute('ROLLBACK TO luna_income_report_snapshot')
        db.execute('RELEASE luna_income_report_snapshot')
        raise
    else:
        db.execute('RELEASE luna_income_report_snapshot')


def full_report(db, renderer):
    with read_snapshot(db):
        state = dict(db.execute('SELECT k,v FROM meta'))
        return ('Búsqueda automática: ' + ('pausada' if state.get('paused') == '1' else 'activada') + '\n' + renderer(db))


def compiled():
    ns = dict(dt=dt, TRACKS={'web':('web','Servicio digital')}, WARNING='Sin acciones financieras.')
    exec(compile(ORIGINAL, '<pinned report>', 'exec'), ns)
    return ns['report']

class SnapshotQA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        path = str(Path(tmp.name)/'synthetic.sqlite3')
        self.db = sqlite3.connect(path); self.addCleanup(self.db.close)
        self.w = sqlite3.connect(path); self.addCleanup(self.w.close)
        self.assertEqual(self.db.execute('PRAGMA journal_mode=WAL').fetchone()[0], 'wal')
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT,company TEXT,url TEXT,region TEXT,salary TEXT,publication TEXT,observed INTEGER,track TEXT);
        CREATE TABLE results(track TEXT,received INTEGER,cost INTEGER,minutes INTEGER);
        INSERT INTO meta VALUES('success','100'),('attempt','100'),('status','Lectura correcta'),('paused','0');
        INSERT INTO jobs VALUES('one','Oferta anterior','Empresa','https://remotive.com/test','worldwide','','2026-01-01',100,'web');
        INSERT INTO results VALUES('web',1000,100,60);''')
        self.render = compiled()
        self.fired = []

    def race(self, prefix):
        def hook(sql):
            if not self.fired and sql.startswith(prefix):
                self.fired.append(sql)
                with self.w:
                    self.w.execute("UPDATE jobs SET observed=200,title='Oferta nueva'")
                    self.w.execute("UPDATE meta SET v='200' WHERE k IN ('success','attempt')")
                    self.w.execute("UPDATE meta SET v='1' WHERE k='paused'")
                    self.w.execute("INSERT INTO results VALUES('web',2000,0,60)")
        self.db.set_trace_callback(hook)

    def assert_race(self):
        self.assertEqual(len(self.fired), 1)
        self.assertEqual(self.w.execute("SELECT v FROM meta WHERE k='success'").fetchone()[0], '200')

    def test_original_mixes_generations(self):
        self.race('SELECT title,company')
        out = self.render(self.db); self.assert_race()
        self.assertIn('1970-01-01T00:01:40',out)
        self.assertIn('web: 0 coincidencias',out)
        self.assertIn('2 registros',out)

    def test_snapshot_preserves_generation_during_scan(self):
        self.race('SELECT title,company')
        out = full_report(self.db,self.render); self.assert_race()
        self.assertIn('activada',out); self.assertIn('Oferta anterior',out)
        self.assertIn('web: 1 coincidencias',out); self.assertIn('1 registros',out)
        self.assertNotIn('Oferta nueva',out)
        self.assertFalse(self.db.in_transaction)
        out2 = full_report(self.db,self.render)
        self.assertIn('pausada',out2); self.assertIn('Oferta nueva',out2)
        self.assertIn('2 registros',out2)

    def test_snapshot_consistent_between_rows_and_count(self):
        self.race('SELECT COUNT(*) FROM jobs')
        out = full_report(self.db,self.render); self.assert_race()
        self.assertIn('Oferta anterior',out); self.assertIn('web: 1 coincidencias',out)

    def test_original_rows_and_count_disagree(self):
        self.race('SELECT COUNT(*) FROM jobs')
        out = self.render(self.db); self.assert_race()
        self.assertIn('Oferta anterior',out); self.assertIn('web: 0 coincidencias',out)

    def test_read_only_no_mutation(self):
        before=tuple(self.db.iterdump()); self.db.execute('PRAGMA query_only=ON')
        self.assertIn('Oferta anterior',full_report(self.db,self.render))
        self.assertFalse(self.db.in_transaction); self.assertEqual(before,tuple(self.db.iterdump()))

    def test_does_not_commit_outer_transaction(self):
        self.db.execute("UPDATE meta SET v='1' WHERE k='paused'")
        self.assertIn('pausada',full_report(self.db,self.render))
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.w.execute("SELECT v FROM meta WHERE k='paused'").fetchone()[0],'0')
        self.db.rollback()

    def test_exception_preserves_outer_transaction(self):
        self.db.execute("UPDATE meta SET v='1' WHERE k='paused'")
        def fail(db): raise ValueError('synthetic render failure')
        with self.assertRaises(ValueError): full_report(self.db,fail)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("SELECT v FROM meta WHERE k='paused'").fetchone()[0],'1')
        self.db.rollback()

    def test_exception_without_outer_transaction(self):
        def fail(db): raise ValueError('synthetic render failure')
        with self.assertRaises(ValueError): full_report(self.db,fail)
        self.assertFalse(self.db.in_transaction)
        self.assertIn('Oferta anterior',full_report(self.db,self.render))

if __name__ == '__main__':
    if len(sys.argv)>1:
        raw=Path(sys.argv.pop(1)).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA or raw.decode().count(ORIGINAL)!=1:
            raise SystemExit('Unexpected source or fixture mismatch')
    h=2166136261
    for b in ORIGINAL.encode(): h=((h^b)*16777619)&0xffffffff
    assert h==0x14f5e0d9, hex(h)
    unittest.main(verbosity=2)
