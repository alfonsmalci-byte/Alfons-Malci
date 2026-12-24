"""P1 QA only: compose the pinned scan, report and alert donors. No deployment.
Run from termux/ingresos/qa: python qa_income_joint_freshness.py <exact .44 delta or module directory>.
The donor outputs must match their recorded SHA256 before composition. No network.
"""
import ast, hashlib, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
import qa_income_scan_modules as scan
import qa_income_alert_combined as alert
import qa_income_report_combined as report

NAMES = ('luna_ingresos.py', 'luna_ingresos_integracion.py')
PINNED = (
    ('5ab7170ff05e86a5d6d0e55b30e770566e306501e75e5d43d525b5fb71100f7c', '64df503e6c8066619d39b6ce4be88bc31484f7e3161374b06aafc46dd03f6bcb'),
    ('62f2baad322cbb7f609c17caba46cb762d84eb0c1416199690e08de7ecaa9591', '3bafe9c4aa4820edb9be388aec6dabc5a726fabbcc4405a1928da3d481075100'),
    ('ea204b28628f9084bec8f81ae4eaf16a19877d7af1c10a3d50b77802f99e893e', '0644461f29b02f43b36cbe0e8891560fc0357b5f9ee94a5ca344e338ba900b08'),
)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def sources(path):
    if path.is_dir():
        files = {n:(path/n).read_bytes().decode() for n in NAMES}
    else:
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!='b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44':
            raise ValueError('Unexpected .44 package')
        t=ast.parse(raw.decode())
        if len(t.body)!=1 or not isinstance(t.body[0],ast.Assign) or len(t.body[0].targets)!=1 or not isinstance(t.body[0].targets[0],ast.Name) or t.body[0].targets[0].id!='BASES':
            raise ValueError('Unexpected structure')
        bases=ast.literal_eval(t.body[0].value)
        files={}
        for n in NAMES:
            entries=[d[n] for d in bases.values() if n in d]
            if len(entries)!=1 or entries[0]['base'] is not None: raise ValueError('Unexpected entry')
            files[n]=entries[0]['nuevo']
    if any(sha(files[n])!=scan.DIGESTS[n] for n in NAMES): raise ValueError('Unexpected base modules')
    return files

def segment(s,a,b):
    if s.count(a)!=1 or s.count(b)!=1: raise ValueError('Unexpected anchors')
    i=s.index(a); j=s.index(b,i+len(a)); return s[i:j]

def graft(dst,src,a,b):
    return dst.replace(segment(dst,a,b),segment(src,a,b),1)

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Unexpected anchor')
    return s.replace(a,b,1)

PREDICATE = '''def confirmed_scan(meta):
    # Both views must agree on freshness, including pause/resume generations.
    stamp = _epoch(meta.get("success"))
    if stamp is None or stamp > int(time.time()):
        return None
    if meta.get("paused","0") != "0" or meta.get("attempt") != str(stamp) or meta.get("status") != "Lectura correcta":
        return None
    generation=meta.get("pause_generation", "")
    if generation and not re.fullmatch(r"[0-9a-f]{32}",generation):
        return None
    if meta.get("success_generation", "") != generation:
        return None
    return stamp

'''

def compose(base, strict=True):
    donors=[m.compose(base) for m in (scan,alert,report)]
    for d,expected in zip(donors,PINNED):
        if tuple(sha(d[n]) for n in NAMES)!=expected: raise ValueError('Donor changed')
    c,a=(donors[0][n] for n in NAMES)
    c=graft(c,donors[1][NAMES[0]],'def public_link(','def db_open(')
    c=graft(c,donors[2][NAMES[0]],'def report(','def main(')
    # Replace the entire alert donor section, not the pause donor.
    old=segment(a,'def new_alert(','class IncomeWorker:')
    a=once(a,old,segment(donors[1][NAMES[1]],'def confirmed_scan(','class IncomeWorker:'))
    a=once(a,'import threading\n','import threading\nimport time\n')
    a=graft(a,donors[2][NAMES[1]],'        if cmd=="/ingresos":','        if cmd=="/ingresos_pausar":')
    if strict:
        # Single canonical predicate. Existing legacy scans (both generations absent) remain readable.
        c=once(c,'def report(db, *, with_state=False):',PREDICATE+'def report(db, *, with_state=False):')
        c=once(c,'if attempt != success or meta.get("status") != "Lectura correcta":','if confirmed_scan(meta) != success:')
        c=once(c,'    attempt = valid_epoch(meta.get("attempt"))\n','')
        c=once(c,'("pausada" if state.get("paused") == "1" else "activada cuando el servicio Telegram esté activo")','({"1":"pausada", "0":"activada cuando el servicio Telegram esté activo"}.get(state.get("paused","0"), "bloqueada: estado de pausa no válido"))')
        a=once(a,segment(a,'def confirmed_scan(','def new_alert('),'')
        a=once(a,'epoch = confirmed_scan(meta)','epoch = core.confirmed_scan(meta)')
        a=once(a,'if meta.get("paused") == "1" or epoch is None or','if epoch is None or')
        a=once(a,'    with db:\n        db.execute("BEGIN IMMEDIATE")\n        meta =','    if db.in_transaction: return ""\n    with db:\n        db.execute("BEGIN IMMEDIATE")\n        meta =')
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
        self.path=Path(tmp.name)/'synthetic.sqlite3'; self.db=C.db_open(self.path); self.addCleanup(self.db.close)
        self.other=C.db_open(self.path); self.addCleanup(self.other.close)
        self.now=100000; self.later=self.now+C.INTERVAL
        self.clock=patch.object(C.time,'time',return_value=self.now); self.clock.start(); self.addCleanup(self.clock.stop)
        self.jobs=[dict(id=i,title=f'Translator {i}',company_name='Synthetic',url=f'https://remotive.com/remote-jobs/writing/test-{i}',candidate_required_location='Worldwide') for i in range(1,6)]
        self.jobs.append(dict(self.jobs[0],id=6,candidate_required_location='Europe only'))
        self.jobs.append(dict(self.jobs[0],id=7,url='https://remotive.com/remote-jobs/bad\nlink'))
        self.assertIn('6 coincidencias',C.scan(self.db,lambda:self.jobs))
        C.record(self.db,'web',100,0,10,'synthetic','42:1')
    def meta(self): return dict(self.db.execute('SELECT k,v FROM meta'))
    def put(self,k,v):
        with self.other: C._put(self.other,k,v)
    def report(self): return A.command('/ingresos','',42,2,path=self.path)
    def history(self):
        self.assertEqual(self.db.execute('SELECT received FROM results').fetchall(),[(100,)])
        self.assertEqual(self.db.execute('SELECT id FROM receipts').fetchall(),[('42:1',)])
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],6)
    def test_unreconciled_donors_reproduce(self):
        A.pause(self.other,True); A.pause(self.other,False)
        self.assertIn('Muestra de la última consulta confirmada',UNSAFE[0].report(self.db))
        self.assertIn('Translator',UNSAFE[1].new_alert(self.db))
    def test_pause_resume_views_agree(self):
        A.pause(self.other,True)
        self.assertIn('pausada',self.report()); self.assertIn('Historial de oportunidades',self.report()); self.assertEqual(A.new_alert(self.db),'')
        A.pause(self.other,False)
        self.assertIn('Historial de oportunidades',self.report()); self.assertEqual(A.new_alert(self.db),'')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM notified').fetchone()[0],0); self.history()
    def test_corrupt_pause_not_activated(self):
        self.put('paused','unknown'); self.assertIn('bloqueada: estado de pausa',self.report()); self.assertIn('Historial',self.report()); self.assertEqual(A.new_alert(self.db),''); self.history()
    def test_generation_corrupt_even_if_equal(self):
        self.put('pause_generation','invalid'); self.put('success_generation','invalid')
        self.assertIn('Historial',self.report()); self.assertEqual(A.new_alert(self.db),''); self.history()
    def test_new_confirmed_scan_batch_and_history(self):
        A.pause(self.other,True); A.pause(self.other,False)
        with patch.object(C.time,'time',return_value=self.later):
            C.scan(self.db,lambda:self.jobs)
            self.assertIn('Muestra de la última consulta confirmada',self.report())
            msg=A.new_alert(self.db); self.assertEqual(msg.count('Remotive: https://'),3)
            self.assertNotIn('Translator 6',msg); self.assertEqual(A.new_alert(self.db),'')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM notified').fetchone()[0],3); self.history()
    def test_future_and_invalid_dates(self):
        for stamp in ('bad',str(self.later),'0100000'):
            self.put('success',stamp); self.put('attempt',stamp)
            self.assertNotIn('Muestra de la última consulta confirmada',self.report()); self.assertEqual(A.new_alert(self.db),''); self.assertIn('1 registros',self.report()); self.history()
    def test_legacy_and_no_external_commit(self):
        self.assertIn('Muestra de la última consulta confirmada',self.report())
        self.db.execute("INSERT INTO receipts VALUES('42:99')")
        self.assertEqual(A.new_alert(self.db),''); self.assertTrue(self.db.in_transaction)
        C.report(self.db); self.assertTrue(self.db.in_transaction); self.db.rollback(); self.history()
    def test_worker_no_revived_alert(self):
        A.pause(self.other,True); A.pause(self.other,False)
        sends=[]; transport=types.SimpleNamespace(enviar=lambda *args:sends.append(args))
        def loader(): self.fail('unexpected network')
        A.IncomeWorker(transport,types.SimpleNamespace(chat_id=42),self.path,loader).once()
        self.assertEqual(sends,[]); self.history()

if __name__=='__main__':
    base=sources(Path(sys.argv.pop(1)))
    UNSAFE=load(compose(base,False),'unreconciled'); candidate=compose(base); C,A=load(candidate,'joint')
    print('candidate',[(n,sha(candidate[n])) for n in NAMES],flush=True)
    with patch('socket.socket',side_effect=AssertionError('network prohibited')):
        unittest.main(verbosity=2)
