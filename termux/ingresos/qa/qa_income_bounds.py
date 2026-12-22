"""Offline QA only: isolate numeric validation from Luna Ingresos.
Run without args for exact record() fixture, or pass pinned module path.
No network, no live database or file writes; no release promotion.
"""
import hashlib
import re
import sqlite3
import sys
import time
import unittest
from pathlib import Path

SOURCE_SHA = '63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e'
ORIGINAL = '''def record(db, track, received, cost, minutes, note, receipt=None):
    if track not in TRACKS or not all(type(v) is int and v >= 0 for v in (received,cost,minutes)):
        raise ValueError("Resultado inválido")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if receipt is not None:
            if not isinstance(receipt,str) or not re.fullmatch(r"-?\\d+:\\d+",receipt):
                raise ValueError("Recibo inválido")
            if db.execute("INSERT OR IGNORE INTO receipts VALUES(?)",(receipt,)).rowcount == 0:
                return False
        db.execute("INSERT INTO results(track,received,cost,minutes,note,created) VALUES(?,?,?,?,?,?)",
                   (track, received, cost, minutes, clean(note), int(time.time())))
    return True

'''
ANCHOR = '        raise ValueError("Resultado inválido")\n'
LIMIT = '''    # Same amount ceiling as cents(); duration max 365 days per recorded activity.
    if received > 100_000_000 or cost > 100_000_000 or minutes > 525_600:
        raise ValueError("Resultado fuera de límites: importe máximo 1000000 EUR y tiempo máximo 525600 minutos por registro")
'''

def candidate(source):
    if source.count(ORIGINAL) != 1 or ORIGINAL.count(ANCHOR) != 1:
        raise ValueError('Unexpected record() base; review before composing')
    return source.replace(ORIGINAL, ORIGINAL.replace(ANCHOR, ANCHOR+LIMIT), 1)

def compile_fixture(source):
    ns = dict(TRACKS={'web': None}, clean=lambda x: str(x)[:240], re=re, time=time)
    exec(compile(source, '<isolated record fixture>', 'exec'), ns)
    return ns['record']

class Bounds(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE receipts(id TEXT PRIMARY KEY);
            CREATE TABLE results(id INTEGER PRIMARY KEY, track TEXT NOT NULL, received INTEGER NOT NULL, cost INTEGER NOT NULL, minutes INTEGER NOT NULL, note TEXT, created INTEGER NOT NULL);''')
        self.old = compile_fixture(ORIGINAL)
        self.new = compile_fixture(candidate(ORIGINAL))
    def rows(self):
        return self.db.execute('SELECT received,cost,minutes FROM results ORDER BY id').fetchall()
    def receipts(self):
        return self.db.execute('SELECT id FROM receipts ORDER BY id').fetchall()
    def test_original_overflow_escapes_valueerror(self):
        with self.assertRaises(OverflowError):
            self.old(self.db,'web',100,0,10**40,'test','42:1')
        self.assertEqual(self.rows(),[])
        self.assertEqual(self.receipts(),[])
    def test_oversized_duration_rejected_before_receipt(self):
        with self.assertRaises(ValueError):
            self.new(self.db,'web',100,0,10**40,'test','42:1')
        self.assertEqual(self.receipts(),[])
        self.assertTrue(self.new(self.db,'web',100,0,60,'test','42:1'))
    def test_int64_max_rejected(self):
        with self.assertRaises(ValueError):
            self.new(self.db,'web',100,0,2**63-1,'test','42:1')
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.rows(),[])
    def test_amount_limit_matches_parser(self):
        for income,cost in ((100_000_001,0),(0,100_000_001),(10**40,0)):
            with self.assertRaises(ValueError):
                self.new(self.db,'web',income,cost,1,'test','42:1')
        self.assertEqual(self.rows(),[])
        self.assertEqual(self.receipts(),[])
    def test_maximum_and_zero_still_valid(self):
        self.assertTrue(self.new(self.db,'web',100_000_000,100_000_000,525_600,'test','42:1'))
        self.assertTrue(self.new(self.db,'web',0,0,0,'test','42:2'))
        self.assertEqual(self.rows(),[(100_000_000,100_000_000,525_600),(0,0,0)])
    def test_over_limit_one_minute(self):
        with self.assertRaises(ValueError):
            self.new(self.db,'web',100,0,525_601,'test','42:1')
    def test_previous_rows_and_dedup_unchanged(self):
        self.old(self.db,'web',200,0,30,'test','42:1')
        before=self.db.serialize() if hasattr(self.db,'serialize') else tuple(self.db.iterdump())
        with self.assertRaises(ValueError):
            self.new(self.db,'web',100,0,10**40,'test','42:2')
        self.assertFalse(self.new(self.db,'web',200,0,30,'test','42:1'))
        after=self.db.serialize() if hasattr(self.db,'serialize') else tuple(self.db.iterdump())
        self.assertEqual(before,after)
    def test_guard_does_not_patch_unknown_source(self):
        with self.assertRaises(ValueError):
            candidate(ORIGINAL.replace('return True','return False'))

if __name__ == '__main__':
    if len(sys.argv)>1:
        raw=Path(sys.argv.pop(1)).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA or raw.decode().count(ORIGINAL)!=1:
            raise SystemExit('Unexpected source or fixture mismatch')
        compile(candidate(raw.decode()),'<candidate source>','exec')
        print('Pinned module source and candidate syntax checked')
    else:
        print('Exact record() fixture only, no full-module test')
    unittest.main(verbosity=2)
