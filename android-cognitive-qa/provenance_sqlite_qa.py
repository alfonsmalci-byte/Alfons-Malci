"""SQL design-only test for existing Android LocalStore schema 1.
Host SQLite engine, no Android build, no personal data, no production changes.
The proposed table stores provenance only, never copies a prompt/reply.
"""
import sqlite3,tempfile,unittest,hashlib,subprocess,sys
from pathlib import Path
import re
src=Path(sys.argv.pop(1)) if len(sys.argv)>1 and not sys.argv[1].startswith("-") else Path(__file__).with_name("LocalStore.java")
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="8f1c7487b3bd612ec7d9b48cad8922521592f06cef9a82d6e98aa05b8871280b","Source pin mismatch"
SRC=raw.decode("utf-8")
m=re.search(r'db\.execSQL\("CREATE TABLE turns \(id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, "\s*\+ "prompt TEXT NOT NULL, reply TEXT NOT NULL\)"\);',SRC)
assert m,"Original schema changed: inspect before retrying"
ORIGINAL="CREATE TABLE turns (id INTEGER PRIMARY KEY, uid TEXT NOT NULL UNIQUE, prompt TEXT NOT NULL, reply TEXT NOT NULL)"
META="CREATE TABLE IF NOT EXISTS turn_source (uid TEXT PRIMARY KEY NOT NULL, prompt_sha256 TEXT NOT NULL CHECK(length(prompt_sha256)=64), origin TEXT NOT NULL CHECK(origin='direct_submission')) WITHOUT ROWID"
COLS=["uid","prompt_sha256","origin"]
def digest(t):return hashlib.sha256(t.encode("utf-8",errors="strict")).hexdigest()
def append_old(db,uid,prompt,reply):
    db.execute("INSERT INTO turns(uid,prompt,reply) VALUES (?,?,?)",(uid,prompt,reply))
def table_ok(db):
    cols=[r[1] for r in db.execute("PRAGMA table_info(turn_source)")]
    row=db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='turn_source'").fetchone()
    return cols==COLS and row is not None and row[0]==META.replace(" IF NOT EXISTS","")
def append_new(db,uid,prompt,reply,direct=False,cut=False):
    with db:
        append_old(db,uid,prompt,reply)
        if direct:
            db.execute(META)
            if not table_ok(db):raise ValueError("unknown metadata")
            db.execute("INSERT INTO turn_source VALUES (?,?,?)",(uid,digest(prompt),"direct_submission"))
        if cut:raise RuntimeError("interruption before commit")
def evidence(db):
    if not table_ok(db):return []
    rows=db.execute("SELECT turns.uid,turns.prompt,turn_source.prompt_sha256 FROM turns INNER JOIN turn_source ON turns.uid=turn_source.uid AND turn_source.origin='direct_submission' ORDER BY turns.id DESC LIMIT 200").fetchall()
    return [(u,p) for u,p,h in rows if h==digest(p)]
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)/"luna-local.db"
        self.db=sqlite3.connect(self.p);self.addCleanup(self.db.close)
        self.db.execute(ORIGINAL);self.db.execute("PRAGMA user_version=1")
    def test_existing_rows_untouched_and_version_same(self):
        with self.db:append_old(self.db,"old","legacy","reply")
        append_new(self.db,"new","direct","reply",True)
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT uid,prompt,reply FROM turns ORDER BY id").fetchall(),[("old","legacy","reply"),("new","direct","reply")])
        self.assertEqual(evidence(self.db),[("new","direct")])
    def test_rollback_old_writer_ignores_metadata(self):
        append_new(self.db,"new","direct","reply",True)
        with sqlite3.connect(self.p) as old:
            self.assertEqual(old.execute("PRAGMA user_version").fetchone()[0],1)
            self.assertEqual(old.execute("SELECT uid,prompt,reply FROM turns").fetchall(),[("new","direct","reply")])
            append_old(old,"old","legacy version","reply")
        self.assertEqual(evidence(self.db),[("new","direct")])
    def test_attachment_not_tagged(self):
        append_new(self.db,"attached","text from document","reply")
        self.assertEqual(evidence(self.db),[])
    def test_exception_rolls_back_both(self):
        with self.assertRaises(RuntimeError):append_new(self.db,"new","direct","reply",True,True)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM turns").fetchone()[0],0)
        self.assertEqual(evidence(self.db),[])
    def test_actual_process_death_before_commit(self):
        append_new(self.db,"prior","direct","reply",True)
        child=r"""
import os,sqlite3,sys,hashlib
db=sqlite3.connect(sys.argv[1])
db.execute("BEGIN")
db.execute("INSERT INTO turns(uid,prompt,reply) VALUES (?,?,?)",("lost","pending","reply"))
db.execute("INSERT INTO turn_source VALUES (?,?,?)",("lost",hashlib.sha256(b"pending").hexdigest(),"direct_submission"))
os._exit(79)
"""
        result=subprocess.run([sys.executable,"-c",child,str(self.p)],timeout=10)
        self.assertEqual(result.returncode,79)
        self.db.close();self.db=sqlite3.connect(self.p);self.addCleanup(self.db.close)
        self.assertEqual(self.db.execute("SELECT uid FROM turns").fetchall(),[("prior",)])
        self.assertEqual(evidence(self.db),[("prior","direct")])
    def test_conflicting_uid_preserves_original_tag(self):
        append_new(self.db,"new","direct","reply",True)
        with self.assertRaises(sqlite3.IntegrityError):append_new(self.db,"new","contradiction","reply",True)
        self.assertEqual(evidence(self.db),[("new","direct")])
    def test_exact_hash_prevents_stale_metadata_reassignment(self):
        append_new(self.db,"new","direct","reply",True)
        with self.db:
            self.db.execute("DELETE FROM turns WHERE uid='new'")
            append_old(self.db,"new","different imported text","reply")
        self.assertEqual(evidence(self.db),[])
    def test_import_existing_v1_rows_unknown(self):
        # Actual v1 backup doesn't include tag; mimic its merge insertion,
        # not actual AES-GCM/Android import implementation.
        append_new(self.db,"new","direct","reply",True)
        with self.db:self.db.execute("INSERT INTO turns(id,uid,prompt,reply) VALUES (?,?,?,?)",(-1,"archive","imported","reply"))
        self.assertEqual(evidence(self.db),[("new","direct")])
    def test_unknown_table_refuses_new_tag_preserving_legacy(self):
        with self.db:append_old(self.db,"old","legacy","reply")
        self.db.execute("CREATE TABLE turn_source(unrelated TEXT)")
        with self.assertRaises(ValueError):append_new(self.db,"new","direct","reply",True)
        self.assertEqual(self.db.execute("SELECT uid,prompt FROM turns").fetchall(),[("old","legacy")])
        self.assertEqual(evidence(self.db),[])
    def test_metadata_only_no_text(self):
        append_new(self.db,"new","direct","reply",True)
        self.assertEqual(self.db.execute("SELECT * FROM turn_source").fetchall(),[("new",digest("direct"),"direct_submission")])
if __name__=="__main__":unittest.main(verbosity=2)
