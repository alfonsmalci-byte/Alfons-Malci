"""P1 QA: compose report date and read-snapshot repairs on exact .44 modules.
Run: python qa_income_report_combined.py /path/to/canonical-delta.txt
Alternatively pass a directory containing the two exact extracted modules.
No network, no production data, no installation or catalog changes.
"""
import ast
import hashlib
import importlib.util
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

DIGESTS = {
    'luna_ingresos.py': '63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e',
    'luna_ingresos_integracion.py': '50725bfb905c2c8d9c361fbca868603b058c379d0c52bb87eb03add4ed1c4151',
}
DELTA_SHA = 'b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def sources(path):
    if path.is_dir():
        files = {name: (path / name).read_bytes() for name in DIGESTS}
    else:
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        if sha(raw) != DELTA_SHA:
            raise ValueError('Unexpected package digest')
        tree = ast.parse(raw.decode('utf-8'))
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.Assign) or len(tree.body[0].targets) != 1 or not isinstance(tree.body[0].targets[0], ast.Name) or tree.body[0].targets[0].id != 'BASES':
            raise ValueError('Unexpected package structure')
        bases = ast.literal_eval(tree.body[0].value)
        files = {}
        for name in DIGESTS:
            matches = [d[name] for d in bases.values() if name in d]
            if len(matches) != 1 or matches[0]['base'] is not None:
                raise ValueError('Unexpected module entry')
            files[name] = matches[0]['nuevo'].encode('utf-8')
    for name, raw in files.items():
        if sha(raw) != DIGESTS[name]:
            raise ValueError('Unexpected module digest: '+name)
    return {name: raw.decode('utf-8') for name, raw in files.items()}

HEADER = '''    if "success" in meta:
        ts = dt.datetime.fromtimestamp(int(meta["success"]), dt.timezone.utc)
        lines.append("Última lectura correcta UTC: " + ts.isoformat())
'''
SAFE = '''    def valid_epoch(value):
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
WRAPPER = '''def report(db, *, with_state=False):
    # Read-only scope. No network or Telegram operations within the snapshot.
    db.execute("SAVEPOINT luna_income_report_snapshot")
    try:
        if with_state:
            state = dict(db.execute("SELECT k,v FROM meta"))
            prefix = "Búsqueda automática: " + ("pausada" if state.get("paused") == "1" else "activada cuando el servicio Telegram esté activo") + "\\n"
        else:
            prefix = ""
        return prefix + _report_snapshot(db)
    finally:
        db.execute("RELEASE luna_income_report_snapshot")

def _report_snapshot(db):
'''
ADAPTER = '''            state=dict(db.execute("SELECT k,v FROM meta"))
            return ("Búsqueda automática: "+("pausada" if state.get("paused")=="1" else "activada cuando el servicio Telegram esté activo")+"\\n"+core.report(db))
'''

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Unexpected or ambiguous source anchor')
    return source.replace(old, new, 1)

def compose(files):
    core = files['luna_ingresos.py']
    adapter = files['luna_ingresos_integracion.py']
    if sha(core.encode()) != DIGESTS['luna_ingresos.py'] or sha(adapter.encode()) != DIGESTS['luna_ingresos_integracion.py']:
        raise ValueError('Review required for changed base')
    start = core.index('def report(db):\n')
    end = core.index('\ndef main():\n', start)
    report = core[start:end]
    report = replace_once(report, HEADER, SAFE)
    if report.count('int(meta["success"])') != 2:
        raise ValueError('Unexpected date anchors')
    report = report.replace('int(meta["success"])', 'success')
    report = replace_once(report, '    else:\n        lines.extend', '    else:\n        if "success" in meta:\n            lines.append("Fecha de última lectura no válida; oportunidades no confirmadas.")\n        lines.extend')
    report = replace_once(report, 'def report(db):\n', WRAPPER)
    core = core[:start] + report + core[end:]
    adapter = replace_once(adapter, ADAPTER, '            return core.report(db, with_state=True)\n')
    return {'luna_ingresos.py': core, 'luna_ingresos_integracion.py': adapter}

def load(files, label):
    import types
    core = types.ModuleType('luna_ingresos')
    adapter = types.ModuleType('luna_ingresos_integracion')
    with patch.dict(sys.modules, {'luna_ingresos': core, 'luna_ingresos_integracion': adapter}):
        exec(compile(files['luna_ingresos.py'], label+'-core', 'exec'), core.__dict__)
        exec(compile(files['luna_ingresos_integracion.py'], label+'-adapter', 'exec'), adapter.__dict__)
    return core, adapter

class QA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'synthetic.sqlite3'
        self.db = NEW[0].db_open(self.path); self.addCleanup(self.db.close)
        self.w = sqlite3.connect(self.path, timeout=0); self.addCleanup(self.w.close)
        self.job = dict(id=1,title='Multilingual Translator',company_name='Synthetic',url='https://remotive.com/remote-jobs/writing/test-1',candidate_required_location='worldwide')
        self.assertIn('1 coincidencias',NEW[0].scan(self.db,lambda:[self.job,self.job],now=100))
        NEW[0].record(self.db,'traduccion',1000,100,60,'synthetic',receipt='42:1')
        self.fired=[]
    def meta(self, **values):
        with self.db:
            self.db.executemany('INSERT OR REPLACE INTO meta VALUES (?,?)',values.items())
    def change(self):
        with self.w:
            self.w.execute("UPDATE jobs SET observed=200,title='Nueva oferta'")
            self.w.execute("UPDATE meta SET v='200' WHERE k IN ('success','attempt')")
            self.w.execute("INSERT OR REPLACE INTO meta VALUES('paused','1')")
            self.w.execute("INSERT INTO results(track,received,cost,minutes,note,created) VALUES('traduccion',2000,0,60,'synthetic',200)")
    def race(self, db, trigger='SELECT title,company'):
        def hook(sql):
            if not self.fired and sql.startswith(trigger):
                try:
                    self.change(); self.fired.append('committed')
                except sqlite3.OperationalError as exc:
                    self.fired.append(getattr(exc,'sqlite_errorcode',None))
        db.set_trace_callback(hook)
    def assert_old(self, out):
        self.assertIn('Multilingual Translator',out)
        self.assertIn('traduccion: 1 coincidencias',out)
        self.assertIn('traduccion: 1 registros',out)
        self.assertNotIn('Nueva oferta',out)
    def test_bad_date_actual_command_keeps_money_and_db(self):
        self.meta(success='broken',paused='1')
        before=tuple(self.db.iterdump())
        with self.assertRaises(ValueError):
            OLD[1].command('/ingresos','',42,2,path=self.path)
        out=NEW[1].command('/ingresos','',42,2,path=self.path)
        self.assertIn('pausada',out);self.assertIn('Fecha de última lectura no válida',out)
        self.assertIn('margen antes de impuestos 9.00 EUR',out);self.assertNotIn('Multilingual Translator',out)
        self.assertEqual(before,tuple(self.db.iterdump()))
    def test_dates_future_and_history(self):
        for value in ('0','-1','9'*100,'１２３',str(int(time.time())+86400)):
            with self.subTest(value=value):
                self.meta(success=value,attempt=value)
                self.assertIn('Fecha de última lectura no válida',NEW[0].report(self.db))
        self.meta(success='100',attempt='200',status='Lectura correcta')
        self.assertIn('Historial de oportunidades',NEW[0].report(self.db))
    def test_original_mixes_actual_modules_wal(self):
        self.assertEqual(self.db.execute('PRAGMA journal_mode=WAL').fetchone()[0],'wal')
        self.race(self.db)
        out=OLD[0].report(self.db)
        self.assertEqual(self.fired,['committed']);self.assertIn('traduccion: 0 coincidencias',out)
        self.assertIn('traduccion: 2 registros',out)
    def test_candidate_actual_command_wal(self):
        self.assertEqual(self.db.execute('PRAGMA journal_mode=WAL').fetchone()[0],'wal')
        open_db=NEW[0].db_open
        def hooked(path):
            db=open_db(path); self.race(db); return db
        with patch.object(NEW[0],'db_open',hooked):
            out=NEW[1].command('/ingresos','',42,2,path=self.path)
        self.assertEqual(self.fired,['committed']); self.assert_old(out); self.assertIn('activada',out)
        out=NEW[1].command('/ingresos','',42,3,path=self.path)
        self.assertIn('pausada',out);self.assertIn('Nueva oferta',out);self.assertIn('2 registros',out)
    def test_default_delete_writer_busy_then_retries(self):
        self.assertEqual(self.db.execute('PRAGMA journal_mode').fetchone()[0],'delete')
        self.race(self.db)
        out=NEW[0].report(self.db,with_state=True)
        self.assertEqual(self.fired,[sqlite3.SQLITE_BUSY]);self.assert_old(out)
        self.assertFalse(self.w.in_transaction);self.assertFalse(self.db.in_transaction)
        self.change(); self.assertIn('Nueva oferta',NEW[0].report(self.db))
    def test_readonly_and_outer_transaction(self):
        before=tuple(self.db.iterdump());self.db.execute('PRAGMA query_only=ON')
        self.assert_old(NEW[0].report(self.db));self.assertFalse(self.db.in_transaction)
        self.assertEqual(before,tuple(self.db.iterdump()));self.db.execute('PRAGMA query_only=OFF')
        self.db.execute("INSERT OR REPLACE INTO meta VALUES('paused','1')")
        self.assertIn('pausada',NEW[0].report(self.db,with_state=True))
        self.assertTrue(self.db.in_transaction)
        self.assertIsNone(self.w.execute("SELECT v FROM meta WHERE k='paused'").fetchone())
        self.db.rollback()
    def test_exception_releases_snapshot_without_committing(self):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES('paused','1')")
        def deny(op,a,b,c,d):
            return sqlite3.SQLITE_DENY if op==sqlite3.SQLITE_READ and a=='jobs' else sqlite3.SQLITE_OK
        self.db.set_authorizer(deny)
        with self.assertRaises(sqlite3.DatabaseError): NEW[0].report(self.db)
        self.db.set_authorizer(None)
        self.assertTrue(self.db.in_transaction)
        self.assertIsNone(self.w.execute("SELECT v FROM meta WHERE k='paused'").fetchone())
        self.db.rollback();self.assert_old(NEW[0].report(self.db))
    def test_actual_commands_pause_dedup_and_learning(self):
        core, adapter=NEW
        adapter.command('/ingresos_pausar','',42,2,path=self.path)
        self.assertIn('pausada',core.scan(self.db,lambda:self.fail('network while paused'),now=101))
        adapter.command('/ingresos_reanudar','',42,3,path=self.path)
        self.assertIn('omitida',core.scan(self.db,lambda:self.fail('duplicate query'),now=101))
        for mid in (4,5):
            self.assertIn('registrado',adapter.command('/ingresos_resultado','traduccion | 10 | 1 | 60',42,mid,path=self.path))
        self.assertIn('ya se registró',adapter.command('/ingresos_resultado','traduccion | 10 | 1 | 60',42,4,path=self.path))
        out=adapter.command('/ingresos','',42,6,path=self.path)
        self.assertIn('3 registros',out);self.assertIn('Prioridad aprendida',out);self.assertIn('9.00 EUR/h',out)

if __name__=='__main__':
    base=sources(Path(sys.argv.pop(1)))
    candidate=compose(base)
    print('Exact module SHA256 verified; composed module SHA256:',{n:sha(s.encode()) for n,s in candidate.items()},flush=True)
    # Block ordinary socket connection as additional precaution; all sources synthetic.
    with patch('socket.socket.connect',side_effect=AssertionError('Network prohibited')):
        OLD=load(base,'original'); NEW=load(candidate,'candidate')
        unittest.main(verbosity=2)
