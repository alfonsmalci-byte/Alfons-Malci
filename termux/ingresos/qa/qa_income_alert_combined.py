"""P1 QA: compose regional, freshness, link and batch gates on exact .44 modules.
Run: python qa_income_alert_combined.py <canonical .44 delta or exact module directory>
Only synthetic SQLite/transport. No release, no network, no installed Luna.
"""
import ast
import hashlib
import sqlite3
import sys
import tempfile
import threading
import time
import types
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
        raw = path.read_bytes()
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

# Preserve Dot's one-batch-per-confirmed-scan semantics. Compose existing QA
# rather than independently replacing other report, storage or numeric edits.
GATE = '''def confirmed_scan(meta):
    stamp = meta.get("success")
    if not isinstance(stamp, str) or not stamp.isascii() or not stamp.isdecimal() or len(stamp) > 12:
        return None
    epoch = int(stamp)
    if stamp != str(epoch) or not 0 < epoch <= min(int(time.time()), 253402300799):
        return None
    if meta.get("attempt") != stamp or meta.get("status") != "Lectura correcta":
        return None
    return epoch


def new_alert(db):
    """Reserve at most one batch; reservation is not Telegram delivery."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        meta = dict(db.execute("SELECT k,v FROM meta"))
        epoch = confirmed_scan(meta)
        if meta.get("paused") == "1" or epoch is None or meta.get("alert_scan") == meta["success"]:
            return ""
        rows = db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC,id ASC", (epoch,)).fetchall()
        eligible = [r for r in rows if isinstance(r[2], str) and " ".join(r[2].casefold().split()) in {"worldwide", "anywhere", "global"} and core.public_link(r[3])]
        if not eligible:
            return ""
        chosen = eligible[:3]
        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)", [(r[0],) for r in chosen])
        db.execute("INSERT OR REPLACE INTO meta VALUES('alert_scan',?)", (meta["success"],))
    return "Luna Ingresos: etiqueta mundial declarada (requisitos pendientes de verificar):\\n" + "\\n".join(f"- {title} | {region} | Remotive: {url}" for _,title,region,url in chosen) + "\\nConsulta /ingresos para ver el análisis. No se ha contactado ni gastado nada."

'''

def compose(files):
    for name in DIGESTS:
        if sha(files[name].encode()) != DIGESTS[name]:
            raise ValueError('Review required for changed base')
    core = files['luna_ingresos.py']
    adapter = files['luna_ingresos_integracion.py']
    anchor = 'def public_link(value):\n    try:\n'
    if core.count(anchor) != 1:
        raise ValueError('Unexpected link anchor')
    core = core.replace(anchor, 'def public_link(value):\n    if not isinstance(value, str) or not 1 <= len(value) <= 2048 or any(ord(c) < 33 or ord(c) > 126 or c == chr(92) for c in value):\n        return False\n    try:\n', 1)
    start = adapter.index('def new_alert(db):\n')
    end = adapter.index('class IncomeWorker:', start)
    adapter = adapter[:start] + GATE + '\n' + adapter[end:]
    adapter = adapter.replace('import threading\n', 'import threading\nimport time\n', 1)
    return {'luna_ingresos.py': core, 'luna_ingresos_integracion.py': adapter}

def load(files, label):
    core = types.ModuleType('luna_ingresos')
    adapter = types.ModuleType('luna_ingresos_integracion')
    with patch.dict(sys.modules, {'luna_ingresos': core, 'luna_ingresos_integracion': adapter}):
        exec(compile(files['luna_ingresos.py'], label+'-core', 'exec'), core.__dict__)
        exec(compile(files['luna_ingresos_integracion.py'], label+'-adapter', 'exec'), adapter.__dict__)
    return core, adapter

class QA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'synthetic.sqlite3'
        self.db = NEW[0].db_open(self.path); self.addCleanup(self.db.close)
        self.now = 100000
        self.jobs = [dict(id=i, title=f'Translator {i}', company_name='Synthetic', url=f'https://remotive.com/remote-jobs/writing/test-{i}',candidate_required_location=region,publication_date='2026-01-01') for i,region in enumerate(['Worldwide','Anywhere','Global','Worldwide','Worldwide','Anywhere in US','Europe — UK only'],1)]
    def seed(self, now=None):
        return NEW[0].scan(self.db,lambda:self.jobs,now=self.now if now is None else now)
    def meta(self, **values):
        with self.db:
            self.db.executemany('INSERT OR REPLACE INTO meta VALUES(?,?)',values.items())
    def reserved(self):
        return [r[0] for r in self.db.execute('SELECT id FROM notified ORDER BY id')]
    def test_original_loses_unannounced_and_regional(self):
        self.seed(); msg=OLD[1].new_alert(self.db)
        self.assertIn('Translator',msg); self.assertEqual(self.reserved(),list('1234567'))
        self.assertEqual(len([s for s in msg.splitlines() if s.startswith('- ')]),3)
    def test_batch_and_next_scan_preserve_others(self):
        self.seed(); msg=NEW[1].new_alert(self.db)
        self.assertEqual(self.reserved(),list('123')); self.assertIn('Translator 1',msg);self.assertNotIn('Translator 4',msg)
        self.assertEqual(NEW[1].new_alert(self.db),'')
        self.assertIn('omitida',self.seed(self.now+1))
        self.seed(self.now+NEW[0].INTERVAL);msg=NEW[1].new_alert(self.db)
        self.assertIn('Translator 4',msg);self.assertNotIn('Translator 6',msg);self.assertEqual(self.reserved(),list('12345'))
        self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],7)
    def test_old_success_after_failed_reservation_does_not_notify(self):
        self.seed(); self.meta(attempt=str(self.now+NEW[0].INTERVAL))
        self.assertEqual(NEW[1].new_alert(self.db),'');self.assertEqual(self.reserved(),[])
        self.assertTrue(OLD[1].new_alert(self.db))
    def test_invalid_or_future_date_no_receipt(self):
        self.seed()
        for value in ('0','-1','broken',' 100000','000100000','9'*100,str(int(time.time())+86400)):
            with self.subTest(value=value):
                self.meta(attempt=value,success=value);self.assertEqual(NEW[1].new_alert(self.db),'');self.assertEqual(self.reserved(),[])
    def test_pause_no_request_and_no_notification(self):
        self.seed();NEW[1].command('/ingresos_pausar','',42,1,path=self.path)
        self.assertIn('pausada',NEW[0].scan(self.db,lambda:self.fail('Unexpected loader'),now=self.now+NEW[0].INTERVAL))
        self.assertEqual(NEW[1].new_alert(self.db),'');self.assertEqual(self.reserved(),[])
    def test_malformed_links_do_not_abort_real_scan(self):
        bad=[dict(self.jobs[0],id=99,url=123),dict(self.jobs[0],id=98,url='https://remotive.com/remote-jobs/test\nInjected')]
        self.assertIn('7 coincidencias',NEW[0].scan(self.db,lambda:bad+self.jobs,now=self.now))
        self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],7)
    def test_historical_bad_link_preserved_not_notified(self):
        self.seed()
        with self.db:self.db.execute("UPDATE jobs SET url='https://remotive.com/remote-jobs/test'||char(10)||'Injected' WHERE id='1'")
        msg=NEW[1].new_alert(self.db);self.assertNotIn('Injected',msg);self.assertEqual(self.reserved(),list('234'))
        self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],7)
    def test_atomic_batch_rollback(self):
        self.seed();self.db.executescript("CREATE TRIGGER reject_batch BEFORE INSERT ON meta WHEN NEW.k='alert_scan' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        with self.assertRaises(sqlite3.IntegrityError):NEW[1].new_alert(self.db)
        self.assertEqual(self.reserved(),[]);self.db.execute('DROP TRIGGER reject_batch');self.assertTrue(NEW[1].new_alert(self.db))
    def test_worker_actual_methods_only_one_batch_after_restart(self):
        calls=[];messages=[]
        owner=types.SimpleNamespace(chat_id=42);tg=types.SimpleNamespace(enviar=lambda chat,msg:messages.append((chat,msg)))
        def loader():calls.append(1);return self.jobs
        with patch.object(NEW[0].time,'time',return_value=self.now):
            for _ in range(2):NEW[1].IncomeWorker(tg,owner,self.path,loader).once()
        self.assertEqual(calls,[1]);self.assertEqual(len(messages),1);self.assertEqual(messages[0][0],42);self.assertEqual(self.reserved(),list('123'))
    def test_concurrent_reservations_one_batch(self):
        self.seed();barrier=threading.Barrier(2);msgs=[];errors=[]
        def run():
            db=sqlite3.connect(self.path,timeout=5)
            try:barrier.wait(timeout=3);msgs.append(NEW[1].new_alert(db))
            except Exception as e:errors.append(e)
            finally:db.close()
        ts=[threading.Thread(target=run) for _ in range(2)]
        for t in ts:t.start()
        for t in ts:t.join(6)
        self.assertFalse(any(t.is_alive() for t in ts));self.assertEqual(errors,[]);self.assertEqual(sum(bool(m) for m in msgs),1);self.assertEqual(self.reserved(),list('123'))
    def test_existing_receipts_and_economic_records_preserved(self):
        self.seed();NEW[0].record(self.db,'traduccion',1000,100,60,'synthetic','42:1')
        with self.db:self.db.execute("INSERT INTO notified VALUES('2')")
        before=self.db.execute('SELECT * FROM results').fetchall();NEW[1].new_alert(self.db)
        self.assertEqual(self.reserved(),list('1234'));self.assertEqual(self.db.execute('SELECT * FROM results').fetchall(),before)

if __name__ == '__main__':
    base=sources(Path(sys.argv.pop(1)))
    candidate=compose(base)
    print('Exact module SHA256 verified; composed module SHA256:',{n:sha(s.encode()) for n,s in candidate.items()},flush=True)
    with patch('socket.socket.connect',side_effect=AssertionError('Network prohibited')):
        OLD=load(base,'original'); NEW=load(candidate,'candidate')
        unittest.main(verbosity=2)
