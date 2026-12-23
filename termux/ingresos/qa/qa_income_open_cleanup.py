"""P1 QA: verify cleanup of partially opened Ingresos SQLite connections.
Standalone reproduction of db_open from pinned .44; no live data or network.
Optional argument: exact .44 delta for source/digest verification.
"""
import ast, hashlib, os, sqlite3, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ORIGINAL = '''def db_open(path):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(path, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, region TEXT, salary TEXT, publication TEXT, track TEXT, observed INTEGER);
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS notified(id TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, track TEXT NOT NULL, received INTEGER NOT NULL, cost INTEGER NOT NULL, minutes INTEGER NOT NULL, note TEXT, created INTEGER NOT NULL);
    """)
    os.chmod(path, 0o600)
    return db
'''

def candidate(src):
    start = '    db.execute("PRAGMA busy_timeout=10000")\n'
    assert src.count(start) == 1 and src.endswith('    return db\n')
    i = src.index(start)
    body = src[i: -len('    return db\n')]
    # Indentation in the SQL string is harmless to SQLite.
    return (src[:i] + '    try:\n' + ''.join('    '+s for s in body.splitlines(True))
            + '    except BaseException:\n        try:\n            db.close()\n        except sqlite3.Error:\n            pass  # Preserve original error; closure is not confirmed.\n        raise\n    return db\n')

def load(src):
    ns={'Path':Path,'sqlite3':sqlite3,'os':os}; exec(compile(src,'qa-db-open','exec'),ns); return ns['db_open']

old=load(ORIGINAL); new=load(candidate(ORIGINAL)); connect=sqlite3.connect

class Connection(sqlite3.Connection):
    fail_at=None
    def execute(self, sql, *args, **kwargs):
        if self.fail_at=='pragma' and sql.startswith('PRAGMA'): raise sqlite3.OperationalError('synthetic pragma failure')
        return super().execute(sql,*args,**kwargs)
    def executescript(self, sql):
        if self.fail_at=='schema': raise sqlite3.OperationalError('synthetic schema failure')
        return super().executescript(sql)

class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.path=Path(t.name)/'synthetic.sqlite3'; self.connections=[]
        def factory(*args,**kwargs):
            db=connect(*args,**kwargs,factory=Connection); self.connections.append(db); self.addCleanup(db.close); return db
        p=patch.object(sqlite3,'connect',side_effect=factory); p.start(); self.addCleanup(p.stop)
        self.addCleanup(setattr,Connection,'fail_at',None)
    def assert_closed(self,db):
        with self.assertRaises(sqlite3.ProgrammingError): db.execute('SELECT 1')
    def test_original_chmod_failure_leaves_open(self):
        with patch.object(os,'chmod',side_effect=PermissionError('synthetic chmod failure')):
            with self.assertRaises(PermissionError): old(self.path)
        self.assertEqual(self.connections[-1].execute('SELECT 1').fetchone(),(1,))
    def test_pragma_failure_closes(self):
        Connection.fail_at='pragma'
        with self.assertRaisesRegex(sqlite3.OperationalError,'pragma'): new(self.path)
        self.assert_closed(self.connections[-1])
    def test_schema_failure_closes(self):
        Connection.fail_at='schema'
        with self.assertRaisesRegex(sqlite3.OperationalError,'schema'): new(self.path)
        self.assert_closed(self.connections[-1])
    def test_chmod_failure_closes_and_preserves_history(self):
        db=new(self.path)
        with db: db.execute("INSERT INTO receipts VALUES('42:1')")
        db.close()
        with patch.object(os,'chmod',side_effect=PermissionError('synthetic chmod failure')):
            with self.assertRaises(PermissionError): new(self.path)
        self.assert_closed(self.connections[-1])
        db=new(self.path); self.assertEqual(db.execute('SELECT id FROM receipts').fetchall(),[('42:1',)])
    def test_success_returns_live_private_db(self):
        db=new(self.path); self.assertEqual(db.execute('SELECT count(*) FROM results').fetchone(),(0,)); self.assertEqual(self.path.stat().st_mode & 0o777,0o600)
    def test_connect_failure_does_not_close_unowned_connection(self):
        db=new(self.path)
        with patch.object(sqlite3,'connect',side_effect=sqlite3.OperationalError('synthetic connect failure')):
            with self.assertRaisesRegex(sqlite3.OperationalError,'connect'): new(self.path)
        self.assertEqual(db.execute('SELECT 1').fetchone(),(1,))
    def test_real_writer_lock(self):
        db=new(self.path); db.execute("INSERT INTO meta VALUES('pending','writer')")
        # Force short timeout for the competing connection; the original schema setup can block.
        original=Connection.executescript
        def no_wait(self,sql):
            sqlite3.Connection.execute(self,'PRAGMA busy_timeout=0')
            sqlite3.Connection.execute(self,'BEGIN IMMEDIATE')
            return original(self,sql)
        with patch.object(Connection,'executescript',no_wait):
            with self.assertRaisesRegex(sqlite3.OperationalError,'locked'): new(self.path)
        self.assert_closed(self.connections[-1]); self.assertTrue(db.in_transaction); db.commit()
        self.assertEqual(new(self.path).execute("SELECT v FROM meta WHERE k='pending'").fetchone(),('writer',))

if __name__=='__main__':
    if len(sys.argv)>1:
        raw=Path(sys.argv.pop(1)).read_bytes(); assert hashlib.sha256(raw).hexdigest()=='b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'
        tree=ast.parse(raw.decode()); assert len(tree.body)==1 and isinstance(tree.body[0],ast.Assign)
        bases=ast.literal_eval(tree.body[0].value); src=next(x['luna_ingresos.py']['nuevo'] for x in bases.values() if 'luna_ingresos.py' in x)
        assert hashlib.sha256(src.encode()).hexdigest()=='63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e'
        assert src[src.index('def db_open('):src.index('\nclass NoRedirect')]==ORIGINAL
    print('original sha256',hashlib.sha256(ORIGINAL.encode()).hexdigest(),flush=True)
    with patch('socket.socket',side_effect=AssertionError('network prohibited')): unittest.main(verbosity=2)
