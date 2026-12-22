"""Isolated acceptance QA; donor 9cbfbcc0f8a6fc7d9e3de87e7fcb1fc74184a6aa.
Synthetic SQLite only; no network, Telegram or production deployment.
"""
import re
import sqlite3
import unittest


def new_alert(db):
    """Conserva recibos antes de notificar: evita duplicados tras reinicio.
    Una pérdida de envío puede omitir un aviso; /ingresos conserva todos los datos.
    """
    with db:
        db.execute("BEGIN IMMEDIATE")
        meta=dict(db.execute("SELECT k,v FROM meta"))
        if meta.get("paused")=="1" or meta.get("status")!="Lectura correcta" or "success" not in meta:
            return ""
        rows=db.execute("SELECT id,title,region,url FROM jobs WHERE observed=? AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC",(int(meta["success"]),)).fetchall()
        # Filtro preliminar de región, no acredita elegibilidad o cualificación.
        eligible=[r for r in rows if re.search(r"\b(europe|emea|worldwide|italy|italia|albania|anywhere|global)\b",r[2],re.I)]
        if not eligible:
            return ""
        chosen=eligible[:3]
        db.executemany("INSERT OR IGNORE INTO notified VALUES(?)",[(r[0],) for r in eligible])
    return "Luna Ingresos: nuevas coincidencias por región (no verificadas):\n"+"\n".join(f"- {title} | {region} | Remotive: {url}" for _,title,region,url in chosen)+"\nConsulta /ingresos para ver el análisis. No se ha contactado ni gastado nada."


def confirmed_attempt(meta):
    """Gate to be applied INSIDE the existing reservation transaction."""
    try:
        attempt = int(meta['attempt'])
        success = int(meta['success'])
    except (KeyError, ValueError, TypeError):
        return False
    return (0 <= attempt == success <= 253402300799
            and meta.get('status') == 'Lectura correcta')


def freshness_label(meta):
    if confirmed_attempt(meta):
        return 'Última consulta confirmada; no acredita vigencia de las ofertas.'
    return 'Última consulta no confirmada; los datos anteriores son históricos.'


def reserve_candidate(db):
    # Demonstrate freshness gate only. Integrate with previously tested
    # regional filter and bounded batch reservation rather than replacing them.
    with db:
        db.execute('BEGIN IMMEDIATE')
        meta = dict(db.execute('SELECT k,v FROM meta'))
        if meta.get('paused') == '1' or not confirmed_attempt(meta):
            return []
        rows = db.execute("SELECT id FROM jobs WHERE observed=? AND region='worldwide' AND id NOT IN (SELECT id FROM notified) ORDER BY publication DESC,id LIMIT 3", (int(meta['success']),)).fetchall()
        db.executemany('INSERT INTO notified VALUES(?)', rows)
        return rows


class FreshnessQA(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT,region TEXT,url TEXT,publication TEXT,observed INTEGER);
        CREATE TABLE notified(id TEXT PRIMARY KEY);
        INSERT INTO meta VALUES('attempt','28801'),('success','1'),('status','Lectura correcta');
        INSERT INTO jobs VALUES('old','Synthetic','worldwide','https://remotive.com/remote-jobs/synthetic','2026',1);''')

    def set_meta(self,k,v):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(k,v))

    def receipts(self):
        return self.db.execute('SELECT id FROM notified').fetchall()

    def test_original_reserves_stale_alert(self):
        self.assertIn('Synthetic',new_alert(self.db))
        self.assertEqual(self.receipts(),[('old',)])

    def test_pending_or_unrecorded_failure_no_receipt(self):
        self.assertEqual(reserve_candidate(self.db),[])
        self.assertEqual(self.receipts(),[])
        self.assertEqual(self.db.execute('SELECT id FROM jobs').fetchall(),[('old',)])
        self.assertIn('históricos',freshness_label(dict(self.db.execute('SELECT k,v FROM meta'))))

    def test_successful_retry_can_alert_once(self):
        self.assertEqual(reserve_candidate(self.db),[])
        with self.db:
            self.db.execute("UPDATE jobs SET observed=28801")
            self.db.execute("UPDATE meta SET v='28801' WHERE k='success'")
        self.assertEqual(reserve_candidate(self.db),[('old',)])
        self.assertEqual(reserve_candidate(self.db),[])

    def test_failure_even_with_equal_times(self):
        self.set_meta('attempt','1')
        self.set_meta('status','Error de almacenamiento: OperationalError')
        self.assertEqual(reserve_candidate(self.db),[])
        self.assertEqual(self.receipts(),[])

    def test_pause_even_after_success(self):
        self.set_meta('attempt','1')
        self.set_meta('paused','1')
        self.assertEqual(reserve_candidate(self.db),[])

    def test_invalid_missing_or_inverted_timestamps(self):
        for attempt,success in [('x','1'),('0','1'),('-1','-1'),('999999999999999999999','999999999999999999999')]:
            with self.subTest(attempt=attempt,success=success):
                self.assertFalse(confirmed_attempt({'attempt':attempt,'success':success,'status':'Lectura correcta'}))
        self.assertFalse(confirmed_attempt({'success':'1','status':'Lectura correcta'}))

    def test_historical_receipts_not_removed(self):
        with self.db:
            self.db.execute("INSERT INTO notified VALUES('previous')")
        self.assertEqual(reserve_candidate(self.db),[])
        self.assertEqual(self.receipts(),[('previous',)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
