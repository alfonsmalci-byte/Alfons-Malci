"""P1 QA only: compose the pinned numeric guard with record transaction isolation.
Usage: python qa_income_record_storage.py <pinned .44 delta or original module directory>
No live data, network, update or release. Compose on the original modules only.
"""
import ast, hashlib, sqlite3, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
import qa_income_bounds as bounds

NAMES=('luna_ingresos.py','luna_ingresos_integracion.py')
PINNED=('63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e',
        '50725bfb905c2c8d9c361fbca868603b058c379d0c52bb87eb03add4ed1c4151')
DELTA='b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'
DONOR='2e13ce8f66cfce0a24096dd086d31dc3c297de7ae15a473f1054db773f4e53f7'

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def sources(path):
    if path.is_dir():
        result={n:(path/n).read_bytes().decode() for n in NAMES}
    else:
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DELTA: raise ValueError('Unexpected .44 delta')
        tree=ast.parse(raw.decode())
        if len(tree.body)!=1 or not isinstance(tree.body[0],ast.Assign) or len(tree.body[0].targets)!=1 or not isinstance(tree.body[0].targets[0],ast.Name) or tree.body[0].targets[0].id!='BASES':
            raise ValueError('Unexpected delta structure')
        bases=ast.literal_eval(tree.body[0].value)
        result={}
        for n in NAMES:
            entries=[d[n] for d in bases.values() if n in d]
            if len(entries)!=1 or entries[0]['base'] is not None: raise ValueError('Unexpected entry')
            result[n]=entries[0]['nuevo']
    if tuple(sha(result[n]) for n in NAMES)!=PINNED: raise ValueError('Unexpected module digest')
    return result

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Unexpected anchor')
    return s.replace(a,b,1)

DIAG='No pude confirmar la operación de Ingresos por un problema de almacenamiento. Consulta /ingresos antes de repetir un registro. No se ha movido dinero.'

def compose(base):
    if tuple(sha(base[n]) for n in NAMES)!=PINNED: raise ValueError('Unexpected base')
    if hashlib.sha256(Path(bounds.__file__).read_bytes()).hexdigest()!=DONOR: raise ValueError('Numeric donor changed')
    c=bounds.candidate(base[NAMES[0]])
    record=bounds.candidate(bounds.ORIGINAL)
    record_fixed=once(record,'    with db:\n','    if db.in_transaction:\n        raise sqlite3.OperationalError("Registro requiere una transacción propia")\n    with db:\n')
    c=once(c,record,record_fixed)
    a=base[NAMES[1]]
    i=a.index('def command(')
    command=a[i:]
    command=once(command,'    db=core.db_open(path or db_path())\n    try:\n','    db=None\n    try:\n        db=core.db_open(path or db_path())\n')
    command=once(command,'    finally:\n        db.close()\n','    except (sqlite3.Error, OSError):\n        return '+repr(DIAG)+'\n    finally:\n        if db is not None:\n            db.close()\n')
    a=a[:i]+command
    return dict(zip(NAMES,(c,a)))

def load(files,label):
    c=types.ModuleType('luna_ingresos'); a=types.ModuleType('luna_ingresos_integracion')
    with patch.dict(sys.modules,{'luna_ingresos':c,'luna_ingresos_integracion':a}):
        exec(compile(files[NAMES[0]],label+'-core','exec'),c.__dict__)
        exec(compile(files[NAMES[1]],label+'-adapter','exec'),a.__dict__)
    return c,a

class QA(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'synthetic.sqlite3'
        self.db=C.db_open(self.path); self.addCleanup(self.db.close)
        C.record(self.db,'web',100,0,10,'synthetic','42:1')
    def rows(self): return self.db.execute('SELECT received,cost,minutes FROM results ORDER BY id').fetchall()
    def receipts(self): return self.db.execute('SELECT id FROM receipts ORDER BY id').fetchall()
    def command(self,id=2,arg='web | 2 | 0 | 30',adapter=None):
        return (adapter or A).command('/ingresos_resultado',arg,42,id,path=self.path)
    def test_original_rolls_back_caller(self):
        self.db.execute("INSERT INTO meta VALUES('pending','uncommitted')")
        with self.assertRaises(sqlite3.OperationalError): OLD_C.record(self.db,'web',200,0,30,'x','42:2')
        self.assertFalse(self.db.in_transaction)
        self.assertIsNone(self.db.execute("SELECT v FROM meta WHERE k='pending'").fetchone())
        self.assertEqual(self.receipts(),[('42:1',)])
    def test_candidate_preserves_caller_and_refuses_record(self):
        self.db.execute("INSERT INTO meta VALUES('pending','uncommitted')")
        with self.assertRaises(sqlite3.OperationalError): C.record(self.db,'web',200,0,30,'x','42:2')
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("SELECT v FROM meta WHERE k='pending'").fetchone(),('uncommitted',))
        self.assertEqual(self.rows(),[(100,0,10)])
        self.db.commit()
        self.assertTrue(C.record(self.db,'web',200,0,30,'x','42:2'))
    def test_original_open_failure_escapes(self):
        with patch.object(OLD_C,'db_open',side_effect=sqlite3.OperationalError('private path')):
            with self.assertRaises(sqlite3.OperationalError): self.command(adapter=OLD_A)
    def test_candidate_open_failure_does_not_confirm_or_leak(self):
        for error in (sqlite3.OperationalError('private path'),PermissionError('private path')):
            with patch.object(C,'db_open',side_effect=error): self.assertEqual(self.command(),DIAG)
        self.assertEqual(self.receipts(),[('42:1',)])
        self.assertEqual(self.rows(),[(100,0,10)])
    def test_real_writer_lock_and_retry(self):
        other=sqlite3.connect(self.path,timeout=0)
        other.execute('PRAGMA busy_timeout=0')
        self.db.execute("INSERT INTO meta VALUES('pending','writer')")
        with patch.object(C,'db_open',return_value=other): self.assertEqual(self.command(),DIAG)
        with self.assertRaises(sqlite3.ProgrammingError): other.execute('SELECT 1')
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("SELECT v FROM meta WHERE k='pending'").fetchone(),('writer',))
        self.db.commit()
        self.assertIn('Resultado registrado',self.command())
        self.assertIn('ya se registró',self.command())
        self.assertEqual(self.rows(),[(100,0,10),(200,0,30)])
    def test_trigger_failure_rolls_back_receipt(self):
        self.db.execute("CREATE TRIGGER reject_result BEFORE INSERT ON results BEGIN SELECT RAISE(ABORT,'synthetic error'); END")
        self.assertEqual(self.command(),DIAG)
        self.assertEqual(self.receipts(),[('42:1',)])
        self.assertEqual(self.rows(),[(100,0,10)])
        self.db.execute('DROP TRIGGER reject_result')
        self.assertIn('Resultado registrado',self.command())
        self.assertEqual(self.receipts(),[('42:1',),('42:2',)])
    def test_numeric_donor_and_receipt_retry(self):
        with self.assertRaises(ValueError): C.record(self.db,'web',200,0,525601,'x','42:2')
        self.assertNotIn('Resultado registrado',self.command(arg='web | 2 | 0 | '+str(10**40)))
        self.assertEqual(self.receipts(),[('42:1',)])
        self.assertIn('Resultado registrado',self.command())
        self.assertIn('ya se registró',self.command())
        self.assertEqual(self.rows(),[(100,0,10),(200,0,30)])
    def test_explicit_report_preserves_history(self):
        self.assertIn('1 registros',A.command('/ingresos','',42,99,path=self.path))
        self.assertEqual(self.rows(),[(100,0,10)])
    def test_unknown_command_not_open_db(self):
        with patch.object(C,'db_open',side_effect=AssertionError('unexpected db')):
            self.assertIsNone(A.command('/otro','',42,2,path=self.path))

if __name__=='__main__':
    base=sources(Path(sys.argv.pop(1)))
    OLD_C,OLD_A=load(base,'original'); candidate=compose(base); C,A=load(candidate,'candidate')
    print('candidate',[(n,sha(candidate[n])) for n in NAMES],flush=True)
    with patch('socket.socket',side_effect=AssertionError('network prohibited')):
        unittest.main(verbosity=2)
