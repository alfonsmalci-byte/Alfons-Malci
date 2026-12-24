"""Offline QA only: verify and exercise the exact 0.1 alert function in isolation.
No Telegram credentials, network, installed Luna, or production database.
Run: python test_alert_batch_eligibility.py /path/to/candidate/luna_ingresos_integracion.py
"""
import ast
import hashlib
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

BASE_SHA = '50725bfb905c2c8d9c361fbca868603b058c379d0c52bb87eb03add4ed1c4151'

def candidate(source):
    """Return an inert proposed edit; never modify a file in place."""
    edits = (
        ('        rows=db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC",(int(meta["success"]),)).fetchall()',
         '        if meta.get("alert_scan")==meta["success"]:\n            return ""\n        rows=db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC,id ASC",(int(meta["success"]),)).fetchall()'),
        ('        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)",[(r[0],) for r in eligible])',
         '        # Only reserve IDs included in this attempt; not a delivery receipt.\n        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)",[(r[0],) for r in chosen])\n        db.execute("INSERT OR REPLACE INTO meta VALUES(\'alert_scan\',?)",(meta["success"],))'),
    )
    for old,new in edits:
        if source.count(old)!=1:
            raise ValueError('Unexpected base or duplicate edit anchor')
        source=source.replace(old,new,1)
    ast.parse(source)
    return source

def alert_from(source):
    nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='new_alert']
    if len(nodes)!=1:
        raise ValueError('Expected exactly one alert function')
    scope={'re':re}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<verified-alert-fixture>','exec'),scope)
    return scope['new_alert']

def seed(db, observed=100):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS notified(id TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, region TEXT, salary TEXT, publication TEXT, track TEXT, observed INTEGER);
    ''')
    with db:
        db.executemany('INSERT OR REPLACE INTO meta VALUES(?,?)',[('success',str(observed)),('status','Lectura correcta')])
        db.executemany('INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',[
            (str(i),f'Job {i}','Synthetic',f'https://remotive.com/remote-jobs/test/{i}', 'USA' if i==6 else 'Europe','',f'2026-12-{i:02d}','web',observed)
            for i in range(1,7)])

def ids(db):
    return {r[0] for r in db.execute('SELECT id FROM notified')}

class AlertQA(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        seed(self.db)
    def test_original_loses_two_unannounced_opportunities(self):
        msg=original(self.db)
        self.assertIn('Job 5',msg); self.assertNotIn('Job 2',msg)
        self.assertEqual(ids(self.db),{'1','2','3','4','5'})
        seed(self.db,200)
        self.assertEqual(original(self.db),'')
    def test_candidate_only_reserves_three_and_limits_same_scan(self):
        msg=fixed(self.db)
        self.assertIn('Job 5',msg); self.assertIn('Job 3',msg)
        self.assertNotIn('Job 2',msg); self.assertNotIn('Job 6',msg)
        self.assertEqual(ids(self.db),{'3','4','5'})
        self.assertEqual(fixed(self.db),'')
        self.assertEqual(ids(self.db),{'3','4','5'})
    def test_next_success_can_announce_unreserved_jobs(self):
        fixed(self.db); seed(self.db,200)
        msg=fixed(self.db)
        self.assertIn('Job 2',msg); self.assertIn('Job 1',msg)
        self.assertNotIn('Job 3',msg); self.assertNotIn('Job 6',msg)
        self.assertEqual(ids(self.db),{'1','2','3','4','5'})
        self.assertEqual(fixed(self.db),'')
    def test_pause_or_failed_source_never_reserves(self):
        with self.db:
            self.db.execute("INSERT INTO meta VALUES('paused','1')")
        self.assertEqual(fixed(self.db),''); self.assertEqual(ids(self.db),set())
        with self.db:
            self.db.execute("UPDATE meta SET v='0' WHERE k='paused'")
            self.db.execute("UPDATE meta SET v='Error de fuente' WHERE k='status'")
        self.assertEqual(fixed(self.db),''); self.assertEqual(ids(self.db),set())
    def test_atomic_reservation_on_db_error(self):
        self.db.execute("CREATE TRIGGER reject_scan BEFORE INSERT ON meta WHEN NEW.k='alert_scan' BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError): fixed(self.db)
        self.assertEqual(ids(self.db),set())
        self.db.execute('DROP TRIGGER reject_scan')
        self.assertTrue(fixed(self.db))
    def test_two_workers_one_batch_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'synthetic.sqlite3'
            with sqlite3.connect(p) as db: seed(db)
            db.close()
            gate=threading.Barrier(2); results=[]; errors=[]
            def run():
                db=sqlite3.connect(p,timeout=5)
                try:
                    gate.wait(timeout=3); results.append(fixed(db))
                except Exception as exc: errors.append(exc)
                finally: db.close()
            ts=[threading.Thread(target=run) for _ in range(2)]
            for t in ts: t.start()
            for t in ts: t.join(6)
            self.assertFalse(any(t.is_alive() for t in ts)); self.assertEqual(errors,[])
            self.assertEqual(sum(bool(m) for m in results),1)
            db=sqlite3.connect(p)
            try:
                self.assertEqual(ids(db),{'3','4','5'}); self.assertEqual(fixed(db),'')
            finally: db.close()

if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit(__doc__)
    raw=Path(sys.argv.pop()).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=BASE_SHA: raise SystemExit('Base SHA mismatch')
    src=raw.decode('utf-8'); original=alert_from(src); fixed=alert_from(candidate(src))
    unittest.main(verbosity=2)
