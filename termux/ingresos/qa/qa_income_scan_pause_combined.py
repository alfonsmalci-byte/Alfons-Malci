"""Offline QA only: compose clock/storage checks with persistent pause generations.
No deployment, network, real records, or Telegram. Synthetic loader/classifier.
Optionally pass the fixed .44 delta to check donor scan/pause before running tests.
"""
import ast
import hashlib
import sqlite3
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

INTERVAL = 28800
DELTA_SHA = 'b9c16751246732ae6fd0f1e51978b60dfdd464c77e7cf7f892429163b70f8e44'

def check_donor(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==DELTA_SHA
    tree=ast.parse(raw.decode()); assert len(tree.body)==1 and isinstance(tree.body[0],ast.Assign)
    bases=ast.literal_eval(tree.body[0].value)
    for module, name, size, fnv in [('luna_ingresos.py','scan',1487,0x878126b6),('luna_ingresos_integracion.py','pause',None,None)]:
        source=next(d[module]['nuevo'] for d in bases.values() if module in d)
        node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name==name)
        lines=source.splitlines(keepends=True)
        fragment=''.join(lines[node.lineno-1:node.end_lineno])
        if size:
            data=(fragment+'\n').encode(); h=2166136261
            for b in data: h=((h^b)*16777619)&0xffffffff
            assert len(data)==size and h==fnv
        else:
            assert 'INSERT OR REPLACE INTO meta' in fragment and 'paused' in fragment

def get(db,key,default=None):
    row=db.execute('SELECT v FROM meta WHERE k=?',(key,)).fetchone()
    return row[0] if row else default

def put(db,key,value):
    if get(db,key)!=value:
        db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(key,value))

def epoch(raw):
    if not isinstance(raw,str) or not raw.isascii() or not raw.isdecimal() or len(raw)>12:
        return None
    n=int(raw)
    return n if raw==str(n) and 0<n<=253402300799 else None

def pause(db,value):
    if db.in_transaction: raise RuntimeError('transaccion externa')
    with db:
        db.execute('BEGIN IMMEDIATE')
        target='1' if value else '0'
        if get(db,'paused','0')!=target:
            put(db,'paused',target); put(db,'pause_generation',uuid.uuid4().hex)
            if value and get(db,'status')=='Consulta en curso':
                put(db,'status','Consulta descartada por pausa')

def ownership(db,now,token,generation):
    if get(db,'attempt')!=str(now) or get(db,'attempt_token')!=token:
        return 'superada'
    if get(db,'paused','0')!='0' or get(db,'pause_generation','')!=generation:
        return 'descartada'
    return 'vigente'

def finalize(db,now,token,generation,rows=None,error=None):
    if db.in_transaction: return 'transaccion externa'
    with db:
        db.execute('BEGIN IMMEDIATE')
        state=ownership(db,now,token,generation)
        if state=='superada': return state
        if state=='descartada':
            # Never overwrite a more recent diagnostic (e.g. corrupt clock).
            if get(db,'status')=='Consulta en curso': put(db,'status','Consulta descartada por pausa')
            return state
        if error:
            put(db,'status',error); return 'diagnostico guardado'
        db.executemany('INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',[(*r,now) for r in rows])
        put(db,'success',str(now)); put(db,'status','Lectura correcta')
        return 'correcta'

def failure(db,now,token,generation,error):
    try: return finalize(db,now,token,generation,error=error)
    except sqlite3.Error: return 'diagnostico no guardado'

def scan(db,loader,now):
    if db.in_transaction: return 'transaccion externa'
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            meta=dict(db.execute('SELECT k,v FROM meta'))
            if meta.get('paused','0')=='1': return 'pausada'
            attempt=epoch(meta.get('attempt')); success=epoch(meta.get('success'))
            reason=None
            if type(now) is not int or not 0<now<=253402300799: reason='reloj no valido'
            elif ('attempt' in meta and attempt is None) or ('success' in meta and success is None): reason='marca danada'
            elif success is not None and (attempt is None or success>attempt): reason='historial incoherente'
            elif attempt is not None and attempt>now: reason='reloj anterior'
            elif meta.get('paused','0') not in ('0','1'): reason='pausa danada'
            if reason:
                put(db,'status','Consulta bloqueada: '+reason); return reason
            if attempt is not None and now-attempt<INTERVAL: return 'omitida'
            generation=meta.get('pause_generation',''); token=uuid.uuid4().hex
            put(db,'attempt',str(now)); put(db,'attempt_token',token); put(db,'status','Consulta en curso')
    except sqlite3.Error: return 'reserva no confirmada'
    # Recheck committed pause/ownership immediately before loader. This cannot
    # cancel in-flight HTTP or make SQLite and external I/O one atomic operation.
    try:
        if ownership(db,now,token,generation)!='vigente': return 'descartada antes de red'
    except sqlite3.Error: return 'reserva no verificable'
    try: rows=list({r[0]:r for r in loader()}.values())
    except Exception as exc:
        return failure(db,now,token,generation,'Error de fuente: '+type(exc).__name__)
    try: return finalize(db,now,token,generation,rows=rows)
    except (sqlite3.Error,UnicodeError) as exc:
        return failure(db,now,token,generation,'Error de almacenamiento: '+type(exc).__name__)

class QA(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/'synthetic.sqlite'; self.db=sqlite3.connect(path); self.other=sqlite3.connect(path)
        self.addCleanup(self.db.close); self.addCleanup(self.other.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT,company TEXT,url TEXT,region TEXT,salary TEXT,publication TEXT,track TEXT,observed INTEGER);
        CREATE TABLE receipts(id TEXT PRIMARY KEY); CREATE TABLE notified(id TEXT PRIMARY KEY);
        CREATE TABLE results(id INTEGER PRIMARY KEY, track TEXT NOT NULL, received INTEGER NOT NULL, cost INTEGER NOT NULL, minutes INTEGER NOT NULL, note TEXT, created INTEGER NOT NULL);
        INSERT INTO results VALUES(1,'web',100,0,10,'synthetic',1); INSERT INTO receipts VALUES('42:1');
        INSERT INTO meta VALUES('attempt','1'),('success','1'),('status','Lectura correcta');
        INSERT INTO jobs VALUES('old','old','test','https://remotive.com/remote-jobs/old','worldwide','','','web',1);''')
        self.now=INTERVAL+1; self.later=self.now+INTERVAL
        self.good=('good','good','test','https://remotive.com/remote-jobs/good','worldwide','','','web'); self.new=('good','new',*self.good[2:])
    def no_request(self): self.fail('unexpected loader call')
    def history(self):
        self.assertEqual(self.db.execute('SELECT received FROM results').fetchall(),[(100,)])
        self.assertEqual(self.db.execute('SELECT id FROM receipts').fetchall(),[('42:1',)])
        self.assertEqual(self.db.execute("SELECT title FROM jobs WHERE id='old'").fetchone(),('old',))
    def test_pause_resume_and_corrupt_clock(self):
        pause(self.other,True)
        with self.other: put(self.other,'attempt','bad')
        self.assertEqual(scan(self.db,self.no_request,self.now),'pausada')
        pause(self.other,False)
        self.assertEqual(scan(self.db,self.no_request,self.now),'marca danada')
        self.assertEqual(get(self.db,'attempt'),'bad'); self.history()
    def test_pause_then_late_failure_preserves_clock_diagnostic(self):
        def loader():
            pause(self.other,True); pause(self.other,False)
            self.assertEqual(scan(self.other,self.no_request,self.now-1),'reloj anterior')
            raise TimeoutError('synthetic')
        self.assertEqual(scan(self.db,loader,self.now),'descartada')
        self.assertEqual(get(self.db,'status'),'Consulta bloqueada: reloj anterior'); self.history()
    def test_storage_rollback_then_pause_during_recovery(self):
        self.db.executescript("CREATE TRIGGER reject_success BEFORE INSERT ON meta WHEN NEW.k='success' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        self.assertEqual(scan(self.db,lambda:[self.good],self.now),'diagnostico guardado')
        self.assertEqual(get(self.db,'success'),'1'); self.assertEqual(get(self.db,'attempt'),str(self.now))
        self.assertIsNone(self.db.execute("SELECT title FROM jobs WHERE id='good'").fetchone())
        pause(self.other,True); pause(self.other,False)
        self.assertEqual(scan(self.db,self.no_request,self.now+1),'omitida')
        self.db.execute('DROP TRIGGER reject_success')
        self.assertEqual(scan(self.db,lambda:[self.new],self.later),'correcta'); self.history()
    def test_old_generation_cannot_erase_new_success(self):
        def loader():
            pause(self.other,True); pause(self.other,False)
            self.assertEqual(scan(self.other,lambda:[self.new],self.later),'correcta'); return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'superada')
        self.assertEqual(get(self.db,'success'),str(self.later))
        self.assertEqual(self.db.execute("SELECT title FROM jobs WHERE id='good'").fetchone(),('new',)); self.history()
    def test_same_timestamp_different_token_cannot_finalize(self):
        def loader():
            with self.other: put(self.other,'attempt_token','replacement')
            return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'superada'); self.assertEqual(get(self.db,'success'),'1'); self.history()
    def test_failed_reservation_never_loads(self):
        self.db.executescript("CREATE TRIGGER reject_token BEFORE INSERT ON meta WHEN NEW.k='attempt_token' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        self.assertEqual(scan(self.db,self.no_request,self.now),'reserva no confirmada')
        self.assertEqual(get(self.db,'attempt'),'1'); self.history()
    def test_failed_pause_keeps_generation_and_prior_reservation(self):
        self.db.executescript("CREATE TRIGGER reject_generation BEFORE INSERT ON meta WHEN NEW.k='pause_generation' BEGIN SELECT RAISE(ABORT,'synthetic'); END;")
        def loader():
            with self.assertRaises(sqlite3.Error): pause(self.other,True)
            return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'correcta')
        self.assertIsNone(get(self.db,'paused')); self.assertIsNone(get(self.db,'pause_generation')); self.history()
    def test_corrupt_pause_fails_closed(self):
        with self.other: put(self.other,'paused','unknown')
        self.assertEqual(scan(self.db,self.no_request,self.now),'pausa danada'); self.history()
    def test_corrupt_pause_during_request_discards_result(self):
        def loader():
            with self.other: put(self.other,'paused','unknown')
            return [self.good]
        self.assertEqual(scan(self.db,loader,self.now),'descartada')
        self.assertEqual(get(self.db,'success'),'1'); self.history()
    def test_external_transaction_preserved(self):
        self.db.execute("INSERT INTO receipts VALUES('42:2')")
        self.assertEqual(scan(self.db,self.no_request,self.now),'transaccion externa')
        with self.assertRaises(RuntimeError): pause(self.db,True)
        self.assertTrue(self.db.in_transaction); self.db.rollback(); self.history()

if __name__=='__main__':
    if len(sys.argv)>1: check_donor(sys.argv.pop(1))
    unittest.main(verbosity=2)
