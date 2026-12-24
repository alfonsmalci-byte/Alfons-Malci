"""P1 QA: do not reserve alerts after observed shutdown/owner change.
Run with the exact .44 delta or original module directory. No deployment/network.
Graft only IncomeWorker.once onto later composed candidates after checking anchors.
"""
import ast, hashlib, sqlite3, sys, tempfile, threading, types, unittest
from pathlib import Path
from unittest.mock import patch

NAMES=('luna_ingresos.py','luna_ingresos_integracion.py')
PINNED=('63be391b26cb1c28c5b2eb5833f10898e70c669cf79f1d61c27d5feb4838644e',
        '50725bfb905c2c8d9c361fbca868603b058c379d0c52bb87eb03add4ed1c4151')
DELTA='b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def sources(path):
    if path.is_dir():
        result={n:(path/n).read_bytes().decode() for n in NAMES}
    else:
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DELTA: raise ValueError('Unexpected .44 delta')
        t=ast.parse(raw.decode())
        if len(t.body)!=1 or not isinstance(t.body[0],ast.Assign) or len(t.body[0].targets)!=1 or not isinstance(t.body[0].targets[0],ast.Name) or t.body[0].targets[0].id!='BASES':
            raise ValueError('Unexpected structure')
        bases=ast.literal_eval(t.body[0].value)
        result={}
        for n in NAMES:
            entries=[d[n] for d in bases.values() if n in d]
            if len(entries)!=1 or entries[0]['base'] is not None: raise ValueError('Unexpected entry')
            result[n]=entries[0]['nuevo']
    if tuple(sha(result[n]) for n in NAMES)!=PINNED: raise ValueError('Unexpected original modules')
    return result

ORIGINAL='''    def once(self):
        chat_id=self.owner.chat_id
        if not isinstance(chat_id,int):
            return
        db=core.db_open(self.path)
        try:
            core.scan(db,self.loader)
            msg=new_alert(db)
            if msg and not self.stop_event.is_set() and self.owner.chat_id==chat_id:
                self.telegram.enviar(chat_id,msg)
        finally:
            db.close()

'''
CANDIDATE='''    def once(self):
        chat_id=self.owner.chat_id
        def active():
            current=self.owner.chat_id
            return not self.stop_event.is_set() and type(current) is int and current==chat_id
        if type(chat_id) is not int or not active():
            return
        db=core.db_open(self.path)
        try:
            if not active():
                return
            core.scan(db,self.loader)
            if not active():
                return
            msg=new_alert(db)
            if msg and active():
                self.telegram.enviar(chat_id,msg)
        finally:
            db.close()

'''

def compose(base):
    a=base[NAMES[1]]
    if a.count(ORIGINAL)!=1: raise ValueError('Worker donor changed: reconcile manually')
    return {**base,NAMES[1]:a.replace(ORIGINAL,CANDIDATE,1)}

def load(files,label):
    c=types.ModuleType('luna_ingresos'); a=types.ModuleType('luna_ingresos_integracion')
    with patch.dict(sys.modules,{'luna_ingresos':c,'luna_ingresos_integracion':a}):
        exec(compile(files[NAMES[0]],label+'-core','exec'),c.__dict__)
        exec(compile(files[NAMES[1]],label+'-adapter','exec'),a.__dict__)
    return c,a

class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.path=Path(t.name)/'synthetic.sqlite3'
        self.db=C.db_open(self.path); self.addCleanup(self.db.close)
        C.record(self.db,'web',100,0,10,'synthetic','42:1')
        self.owner=types.SimpleNamespace(chat_id=42); self.sent=[]; self.calls=0
        self.transport=types.SimpleNamespace(enviar=lambda *args:self.sent.append(args))
        self.job=dict(id=1,title='Translator',company_name='Synthetic',url='https://remotive.com/remote-jobs/writing/test-1',candidate_required_location='Worldwide')
    def loader(self):
        self.calls+=1; return [self.job]
    def worker(self,adapter=None,loader=None):
        return (adapter or A).IncomeWorker(self.transport,self.owner,self.path,loader or self.loader)
    def notified(self): return self.db.execute('SELECT id FROM notified').fetchall()
    def history(self):
        self.assertEqual(self.db.execute('SELECT received FROM results').fetchall(),[(100,)])
        self.assertEqual(self.db.execute('SELECT id FROM receipts').fetchall(),[('42:1',)])
    def test_original_loses_alert_when_stopped_during_fetch(self):
        def loader(): w.stop(); return self.loader()
        w=self.worker(OLD_A,loader); w.once()
        self.assertEqual(self.calls,1); self.assertEqual(self.sent,[]); self.assertEqual(self.notified(),[('1',)]); self.history()
    def test_stopped_before_once_does_not_open(self):
        w=self.worker(); w.stop()
        with patch.object(C,'db_open',side_effect=AssertionError('unexpected db open')): w.once()
        self.assertEqual(self.calls,0); self.assertEqual(self.notified(),[]); self.history()
    def test_stopped_during_open_closes_without_scan(self):
        w=self.worker(); real_open=C.db_open; opened=[]
        def opening(path):
            db=real_open(path); opened.append(db); w.stop(); return db
        with patch.object(C,'db_open',side_effect=opening): w.once()
        self.assertEqual(self.calls,0); self.assertEqual(self.notified(),[])
        with self.assertRaises(sqlite3.ProgrammingError): opened[0].execute('SELECT 1')
        self.history()
    def test_owner_changed_during_open(self):
        w=self.worker(); real_open=C.db_open
        def opening(path):
            db=real_open(path); self.owner.chat_id=43; return db
        with patch.object(C,'db_open',side_effect=opening): w.once()
        self.assertEqual(self.calls,0); self.assertEqual(self.notified(),[]); self.history()
    def test_stop_during_fetch_keeps_job_for_next_worker(self):
        def loader(): w.stop(); return self.loader()
        w=self.worker(loader=loader); w.once()
        self.assertEqual(self.calls,1); self.assertEqual(self.sent,[]); self.assertEqual(self.notified(),[])
        self.assertEqual(self.db.execute('SELECT id FROM jobs').fetchall(),[('1',)])
        self.worker().once(); self.assertEqual(self.calls,1); self.assertEqual(len(self.sent),1); self.assertEqual(self.notified(),[('1',)]); self.history()
    def test_owner_change_during_fetch_does_not_consume(self):
        def loader(): self.owner.chat_id=43; return self.loader()
        self.worker(loader=loader).once(); self.assertEqual(self.calls,1); self.assertEqual(self.sent,[]); self.assertEqual(self.notified(),[]); self.history()
    def test_bool_owner_rejected(self):
        self.owner.chat_id=True
        with patch.object(C,'db_open',side_effect=AssertionError('unexpected db open')): self.worker().once()
        self.assertEqual(self.calls,0)
    def test_normal_flow_dedup_and_interval(self):
        self.worker().once(); self.worker().once()
        self.assertEqual(self.calls,1); self.assertEqual(len(self.sent),1); self.assertEqual(self.sent[0][0],42); self.assertIn('Remotive',self.sent[0][1]); self.history()
    def test_thread_shutdown_during_fetch(self):
        entered=threading.Event(); release=threading.Event()
        def loader():
            entered.set(); release.wait(5); return self.loader()
        w=self.worker(loader=loader); w.start()
        try:
            self.assertTrue(entered.wait(5))
            stopper=threading.Thread(target=w.stop); stopper.start()
            self.assertTrue(w.stop_event.wait(5)); release.set(); stopper.join(5); w.thread.join(5)
            self.assertFalse(stopper.is_alive()); self.assertFalse(w.thread.is_alive())
            self.assertEqual(self.calls,1); self.assertEqual(self.sent,[]); self.assertEqual(self.notified(),[]); self.history()
        finally:
            release.set(); w.stop()

if __name__=='__main__':
    base=sources(Path(sys.argv.pop(1)))
    OLD_C,OLD_A=load(base,'original'); candidate=compose(base); C,A=load(candidate,'shutdown')
    print('candidate',[(n,sha(candidate[n])) for n in NAMES],flush=True)
    with patch('socket.socket',side_effect=AssertionError('network prohibited')):
        unittest.main(verbosity=2)
