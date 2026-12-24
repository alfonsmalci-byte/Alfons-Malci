"""Inert QA for Luna Ingresos .44 candidate; never modifies installed code/data.
Run: python qa_income_timing.py /path/to/verified/luna_ingresos.py
Uses only a temporary SQLite database and no network.
"""
import hashlib
import sys
import tempfile
import unittest
import types
from pathlib import Path
from contextlib import closing

EXPECTED = '63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e'
OLD = '''    rows = db.execute("SELECT track,COUNT(*),SUM(received),SUM(cost),SUM(minutes) FROM results GROUP BY track ORDER BY SUM(received)-SUM(cost) DESC").fetchall()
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
'''
NEW = '''    rows = db.execute("SELECT track,COUNT(*),SUM(received),SUM(cost),SUM(minutes),SUM(CASE WHEN minutes>0 THEN 1 ELSE 0 END) FROM results GROUP BY track ORDER BY SUM(received)-SUM(cost) DESC, track").fetchall()
    for track, n, income, cost, mins, timed in rows:
        net = income-cost
        rate = f"{net*60/mins/100:.2f} EUR/h" if timed==n and mins>0 else f"sin dato de tiempo completo ({timed}/{n} registros con minutos positivos)"
        lines.append(f"- {track}: {n} registros, ingresos {income/100:.2f} EUR, costes {cost/100:.2f} EUR, margen antes de impuestos {net/100:.2f} EUR, {rate}")
    if not rows:
        lines.append("Sin ingresos comprobados. Probar un servicio pequeño antes de contratar nube.")
    comparable=[(track,(income-cost)*60/mins/100,n) for track,n,income,cost,mins,timed in rows if n>=3 and timed==n and mins>0]
    trained=[row for row in comparable if row[1]>0]
    if trained:
        best=max(trained,key=lambda x:x[1])
        lines.append(f"Prioridad aprendida de registros: {best[0]} ({best[1]:.2f} EUR/h; {best[2]} registros). Es un dato histórico, no una predicción. Revisar alternativas sin gasto.")
    elif comparable:
        lines.append("Aprendizaje: ninguna actividad comparable presenta margen positivo; no se recomienda por rentabilidad histórica.")
    else:
        lines.append("Aprendizaje: hacen falta al menos 3 resultados por actividad y tiempo positivo en todos sus registros; no se presume rentabilidad.")
'''


def candidate(source):
    if hashlib.sha256(source.encode()).hexdigest()!=EXPECTED or source.count(OLD)!=1:
        raise ValueError('base inesperada; no aplicar')
    return source.replace(OLD, NEW, 1)


def module(source):
    m=types.ModuleType('income_qa_only')
    exec(compile(source,'<verified-income-qa>','exec'),m.__dict__)
    return m


class TimingQA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'synthetic.sqlite3'
        self.db=self.fixed.db_open(self.path)
        self.addCleanup(self.db.close)

    def add(self, track, *rows):
        for income,cost,minutes in rows:
            self.fixed.record(self.db,track,income,cost,minutes,'synthetic')

    def test_original_false_hourly_priority(self):
        self.add('web',(10000,0,0),(10000,0,0),(1000,0,60))
        r=self.original.report(self.db)
        self.assertIn('Prioridad aprendida de registros: web (210.00 EUR/h; 3 registros)',r)

    def test_incomplete_times_preserve_totals_not_rate(self):
        self.add('web',(10000,0,0),(10000,0,0),(1000,0,60))
        r=self.fixed.report(self.db)
        self.assertIn('margen antes de impuestos 210.00 EUR',r)
        self.assertIn('1/3 registros con minutos positivos',r)
        self.assertNotIn('210.00 EUR/h',r)
        self.assertNotIn('Prioridad aprendida',r)

    def test_unknown_cost_time_does_not_hide_loss(self):
        self.add('web',(2000,0,60),(2000,0,60),(2000,0,60),(0,10000,0))
        r=self.fixed.report(self.db)
        self.assertIn('margen antes de impuestos -40.00 EUR',r)
        self.assertNotIn('Prioridad aprendida',r)
        self.assertIn('3/4 registros con minutos positivos',r)

    def test_only_complete_activity_can_win(self):
        self.add('web',(100000,0,0),(100000,0,0),(1000,0,60))
        self.add('traduccion',(2000,500,60),(2000,500,60),(2000,500,60))
        r=self.fixed.report(self.db)
        self.assertIn('Prioridad aprendida de registros: traduccion (15.00 EUR/h; 3 registros)',r)

    def test_negative_or_zero_not_recommended(self):
        self.add('web',*((1000,2000,60),)*3)
        self.add('atencion',*((1000,1000,60),)*3)
        r=self.fixed.report(self.db)
        self.assertNotIn('Prioridad aprendida',r)
        self.assertIn('ninguna actividad comparable presenta margen positivo',r)

    def test_one_timed_result_is_not_learned(self):
        self.add('web',(1000,0,60))
        r=self.fixed.report(self.db)
        self.assertIn('10.00 EUR/h',r)
        self.assertNotIn('Prioridad aprendida',r)

    def test_empty_and_report_read_only(self):
        self.assertIn('Sin ingresos comprobados',self.fixed.report(self.db))
        self.add('web',*((2000,1000,60),)*3)
        before=self.path.read_bytes()
        self.fixed.report(self.db)
        self.assertEqual(self.path.read_bytes(),before)
        with closing(self.fixed.db_open(self.path)) as db:
            self.assertIn('10.00 EUR/h; 3 registros',self.fixed.report(db))

    def test_wrong_base_refused(self):
        with self.assertRaises(ValueError):
            candidate(self.source+'\n')


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit(__doc__)
    source=Path(sys.argv.pop()).read_text(encoding='utf-8')
    fixed=candidate(source)
    TimingQA.source=source
    TimingQA.original=module(source)
    TimingQA.fixed=module(fixed)
    unittest.main(verbosity=2)
