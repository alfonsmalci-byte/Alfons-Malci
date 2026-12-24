"""Independent QA: fixed Ingresos donor 9cbfbcc0f8a6fc7d9e3de87e7fcb1fc74184a6aa.
Synthetic SQLite and loaders only. Not a production module or deployment.
"""
import json
import re
import sqlite3
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

INTERVAL = 8 * 3600
TRACKS = {'traduccion': (r'translat|locali[sz]ation|interpreter|linguist|multilingual', '')}


def fetch():
    raise AssertionError('Network forbidden in QA')


def public_link(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.hostname == "remotive.com" and not u.username and not u.password and u.port in (None, 443) and u.path.startswith("/remote-jobs/")
    except (ValueError, TypeError):
        return False


def clean(value, size=240):
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(value or "")).strip()[:size]


def classify(job):
    if not isinstance(job, dict) or not public_link(job.get("url")):
        return None
    ident, title = clean(job.get("id"), 80), clean(job.get("title"))
    if not ident or not title:
        return None
    # Solo metadatos: no se ejecuta ni interpreta como instrucciones el texto de ofertas.
    corpus = title + " " + clean(job.get("category"))
    tracks = [key for key, (pattern, _) in TRACKS.items() if re.search(pattern, corpus, re.I)]
    if not tracks:
        return None
    return (ident, title, clean(job.get("company_name")), job["url"], clean(job.get("candidate_required_location")), clean(job.get("salary")), clean(job.get("publication_date")), tracks[0])


def scan(db, loader=fetch, now=None):
    now = int(time.time() if now is None else now)
    # Reserva persistente de la ventana incluso si la red falla: evita peticiones duplicadas.
    with db:
        db.execute("BEGIN IMMEDIATE")
        paused = db.execute("SELECT v FROM meta WHERE k='paused'").fetchone()
        if paused and paused[0]=="1":
            return "Búsqueda pausada por el propietario."
        row = db.execute("SELECT v FROM meta WHERE k='attempt'").fetchone()
        if row and now - int(row[0]) < INTERVAL:
            return "Consulta omitida: próxima ventana cada 8 horas; usa report."
        db.execute("INSERT OR REPLACE INTO meta VALUES('attempt',?)", (str(now),))
    try:
        rows = [r for job in loader() if (r := classify(job))]
        rows = list({r[0]:r for r in rows}.values())
    except Exception as exc:
        with db:
            db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Error de fuente: " + type(exc).__name__,))
        return "Consulta fallida; se conservan resultados anteriores, sin inventar datos."
    with db:
        db.executemany("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?,?,?)", [(*r, now) for r in rows])
        db.execute("INSERT OR REPLACE INTO meta VALUES('success',?)", (str(now),))
        db.execute("INSERT OR REPLACE INTO meta VALUES('status',?)", ("Lectura correcta",))
    return f"Remotive: {len(rows)} coincidencias preliminares. No equivalen a ofertas disponibles para Alfons."


# Candidate only: remove invalid Unicode scalars, C0/C1, line separators,
# and explicit directional controls, without removing ordinary RTL letters or accents.
UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069]")

def clean_candidate(value, size=240):
    return UNSAFE.sub(" ", str(value or "")).strip()[:size]


original_classify = classify


def classify_candidate(job):
    # Never normalize an unsafe identifier into an existing identity.
    if not isinstance(job, dict):
        return None
    raw = job.get('id')
    if type(raw) not in (int, str):
        return None
    ident = str(raw)
    if not ident or len(ident) > 80 or UNSAFE.search(ident) or ident != ident.strip():
        return None
    return original_classify(job)


class MetadataQA(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY, title TEXT, company TEXT, url TEXT, region TEXT, salary TEXT, publication TEXT, track TEXT, observed INTEGER);''')
        self.job = dict(id=1, title='Multilingual Translator', company_name='Synthetic', url='https://remotive.com/remote-jobs/writing/test-1', salary='', candidate_required_location='Worldwide')

    def run_candidate(self, rows, now=100):
        with patch(__name__ + '.clean', clean_candidate), patch(__name__ + '.classify', classify_candidate):
            return scan(self.db, lambda: rows, now=now)

    def test_original_lone_surrogate_aborts_batch(self):
        bad = dict(self.job, id=2, company_name=json.loads('"\\ud800"'))
        with self.assertRaises(UnicodeEncodeError):
            scan(self.db, lambda: [self.job, bad], now=100)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0], 0)
        self.assertEqual(dict(self.db.execute('SELECT k,v FROM meta')), {'attempt':'100'})

    def test_candidate_keeps_valid_jobs_and_sanitizes_fields(self):
        bad = dict(self.job, id=2, company_name=json.loads('"a\\ud800b"'), salary='100\u202eEUR', title='Translator\u2028Remote')
        self.assertIn('2 coincidencias', self.run_candidate([self.job,bad]))
        self.assertEqual(self.db.execute('SELECT company,salary,title FROM jobs WHERE id="2"').fetchone(), ('a b','100 EUR','Translator Remote'))
        self.assertEqual(dict(self.db.execute('SELECT k,v FROM meta'))['status'], 'Lectura correcta')

    def test_unsafe_id_does_not_replace_valid(self):
        valid = dict(self.job, id='a b')
        bad = dict(self.job, id='a\ud800b', title='Translator fake')
        self.assertIn('1 coincidencias', self.run_candidate([valid,bad]))
        self.assertEqual(self.db.execute('SELECT id,title FROM jobs').fetchall(), [('a b','Multilingual Translator')])

    def test_long_id_not_truncated_into_collision(self):
        base='x'*80
        self.assertIn('1 coincidencias',self.run_candidate([dict(self.job,id=base),dict(self.job,id=base+'x',title='Translator fake')]))
        self.assertEqual(self.db.execute('SELECT title FROM jobs').fetchone()[0],self.job['title'])

    def test_normal_international_text(self):
        value='Traduzione — Çështje, español, română, العربية, 日本語, 😀'
        self.assertEqual(clean_candidate(value),value)
        self.assertEqual(clean_candidate('a\x85b\u2067c\u2069'), 'a b c')

    def test_rate_limit_and_pause_preserved(self):
        self.run_candidate([self.job])
        with patch(__name__+'.clean', clean_candidate), patch(__name__+'.classify', classify_candidate):
            self.assertIn('omitida',scan(self.db, lambda: self.fail('unexpected load'), now=101))
            with self.db:
                self.db.execute("INSERT INTO meta VALUES('paused','1')")
            self.assertIn('pausada',scan(self.db, lambda: self.fail('unexpected load'), now=100+INTERVAL))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],1)

    def test_malformed_identity_types(self):
        self.assertIn('1 coincidencias', self.run_candidate([self.job]+[dict(self.job,id=x) for x in (True,{},[],None,1.2,' x')]))
        self.assertEqual(self.db.execute('SELECT id FROM jobs').fetchall(),[('1',)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
