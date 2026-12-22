"""Offline QA of pinned 8.0.44 report; no live data or network.
Optional argument: exact extracted luna_ingresos.py for source guard.
"""
import datetime as dt
import hashlib
import sqlite3
import sys
import time
import unittest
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
HEADER = '''    if "success" in meta:
        ts = dt.datetime.fromtimestamp(int(meta["success"]), dt.timezone.utc)
        lines.append("Última lectura correcta UTC: " + ts.isoformat())
'''
SAFE_HEADER = '''    def valid_epoch(value):
        # Reject malformed, out-of-range and future timestamps; do not rewrite history.
        try:
            if not isinstance(value, str) or not value.isascii() or not value.isdecimal() or len(value) > 12:
                return None
            stamp = int(value)
            if not 0 < stamp <= int(time.time()):
                return None
            dt.datetime.fromtimestamp(stamp, dt.timezone.utc)
            return stamp
        except (ValueError, OverflowError, OSError):
            return None
    success = valid_epoch(meta.get("success"))
    attempt = valid_epoch(meta.get("attempt"))
    if success is not None:
        ts = dt.datetime.fromtimestamp(success, dt.timezone.utc)
        lines.append("Última lectura correcta UTC: " + ts.isoformat())
        if attempt != success or meta.get("status") != "Lectura correcta":
            lines.append("Historial de oportunidades; no se ha confirmado la consulta más reciente.")
        else:
            lines.append("Muestra de la última consulta confirmada; verificar vigencia de cada anuncio.")
'''

def candidate(source):
    if source.count(ORIGINAL) != 1 or ORIGINAL.count(HEADER) != 1:
        raise ValueError('Unexpected report base; review before composition')
    new = ORIGINAL.replace(HEADER, SAFE_HEADER).replace('int(meta["success"])','success')
    new = new.replace('    else:\n        lines.extend', '    else:\n        if "success" in meta:\n            lines.append("Fecha de última lectura no válida; oportunidades no confirmadas.")\n        lines.extend',1)
    return source.replace(ORIGINAL,new,1)

def compiled(source):
    ns = dict(dt=dt,time=time,TRACKS={'web':('web','Servicio digital')},WARNING='Sin acciones financieras.')
    exec(compile(source,'<isolated report>','exec'),ns)
    return ns['report']

class ReportQA(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE jobs(title TEXT,company TEXT,url TEXT,region TEXT,salary TEXT,publication TEXT,observed INTEGER,track TEXT);
        CREATE TABLE results(track TEXT,received INTEGER,cost INTEGER,minutes INTEGER);
        INSERT INTO jobs VALUES('Oferta sintética','Empresa','https://remotive.com/test','worldwide','','2026-01-01',100,'web');
        INSERT INTO results VALUES('web',1000,100,60);''')
        self.old=compiled(ORIGINAL); self.new=compiled(candidate(ORIGINAL))
    def meta(self, **kw):
        self.db.executemany('INSERT OR REPLACE INTO meta VALUES (?,?)',kw.items()); self.db.commit()
    def test_original_invalid_date_breaks_report(self):
        self.meta(success='broken',status='Lectura correcta')
        with self.assertRaises(ValueError): self.old(self.db)
    def test_bad_date_preserves_results_and_db(self):
        self.meta(success='broken',attempt='100',status='Lectura correcta')
        before=tuple(self.db.iterdump()); out=self.new(self.db)
        self.assertIn('Fecha de última lectura no válida',out)
        self.assertIn('margen antes de impuestos 9.00 EUR',out)
        self.assertNotIn('Oferta sintética',out)
        self.assertEqual(before,tuple(self.db.iterdump()))
    def test_range_and_future(self):
        for value in ('0','-1','9'*100,'253402300800',str(int(time.time())+86400),'１２３',' 100'):
            with self.subTest(value=value):
                self.meta(success=value,attempt=value,status='Lectura correcta')
                self.assertIn('Fecha de última lectura no válida',self.new(self.db))
    def test_history_after_unconfirmed_attempt(self):
        self.meta(success='100',attempt='200',status='Lectura correcta')
        out=self.new(self.db);self.assertIn('Historial de oportunidades',out);self.assertIn('Oferta sintética',out)
    def test_status_failure_even_equal(self):
        self.meta(success='100',attempt='100',status='Error de persistencia')
        self.assertIn('Historial de oportunidades',self.new(self.db))
    def test_valid_read_still_reports_opportunities(self):
        self.meta(success='100',attempt='100',status='Lectura correcta')
        out=self.new(self.db);self.assertIn('Muestra de la última consulta confirmada',out);self.assertIn('Oferta sintética',out)
    def test_never_scanned(self):
        self.assertIn('Sin consulta todavía',self.new(self.db));self.assertNotIn('Oferta sintética',self.new(self.db))
    def test_unknown_source_refused(self):
        with self.assertRaises(ValueError): candidate(ORIGINAL.replace('def report','def other'))

if __name__=='__main__':
    if len(sys.argv)>1:
        raw=Path(sys.argv.pop(1)).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA or raw.decode().count(ORIGINAL)!=1:
            raise SystemExit('Unexpected source or fixture mismatch')
        compile(candidate(raw.decode()),'<candidate source>','exec')
        print('Pinned module source and candidate syntax checked')
    unittest.main(verbosity=2)
