"""Inert P1 QA: test strict preliminary geographic filtering in new_alert.
No network, no Telegram, no production databases. Original extracted from
52f4fe7390299d4989aab0880ddf50e156f593e1, luna_ingresos_integracion.py.
"""
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

ORIGINAL = r'''def new_alert(db):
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
'''

# Conservative exact allowlist: regional / ambiguous records stay in the catalog.
# Even a worldwide label is NOT evidence of eligibility or a confirmed offer.
OLD = 'eligible=[r for r in rows if re.search(r"\\b(europe|emea|worldwide|italy|italia|albania|anywhere|global)\\b",r[2],re.I)]'
NEW = 'eligible=[r for r in rows if isinstance(r[2],str) and " ".join(r[2].casefold().split()) in {"worldwide","anywhere","global"}]'

def candidate(source):
    changes = [(OLD, NEW), ('ORDER BY publication DESC"', 'ORDER BY publication DESC, id ASC"'), ('[(r[0],) for r in eligible]', '[(r[0],) for r in chosen]'), ('nuevas coincidencias por región (no verificadas)', 'etiqueta mundial declarada (requisitos pendientes de verificar)')]
    for old,new in changes:
        if source.count(old)!=1:
            raise ValueError('Unexpected source; review before integration')
        source=source.replace(old,new,1)
    return source

def load(source):
    ns={'re':re}; exec(compile(source,'<isolated new_alert>','exec'),ns); return ns['new_alert']

class RegionQA(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'synthetic.sqlite';self.db=sqlite3.connect(self.path);self.addCleanup(self.db.close)
        self.db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE jobs(id TEXT PRIMARY KEY,title TEXT,region TEXT,url TEXT,observed INTEGER,publication INTEGER);CREATE TABLE notified(id TEXT PRIMARY KEY);')
        self.db.executemany('INSERT INTO meta VALUES(?,?)',[('status','Lectura correcta'),('success','1'),('paused','0')]);self.db.commit()
        self.old=load(ORIGINAL);self.new=load(candidate(ORIGINAL))
    def add(self,*regions):
        self.db.executemany('INSERT INTO jobs VALUES(?,?,?,?,?,?)',[(str(i+1),f'Test {i+1}',r,f'https://example.invalid/{i+1}',1,10) for i,r in enumerate(regions)]);self.db.commit()
    def receipts(self):return [r[0] for r in self.db.execute('SELECT id FROM notified ORDER BY id')]
    def test_original_false_positive_reproduced(self):
        self.add('Anywhere in the US','Europe — UK only','Europe excluding Italy');self.assertIn('Anywhere in the US',self.old(self.db));self.assertEqual(self.receipts(),['1','2','3'])
    def test_restricted_and_ambiguous_stay_unnotified(self):
        self.add('Anywhere in the US','Europe — UK only','Europe excluding Italy','Italy (Milan hybrid)','EMEA','Worldwide except Italy','Global — US only','',None,'Anywhere (hybrid)');self.assertEqual(self.new(self.db),'');self.assertEqual(self.receipts(),[]);self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],10)
    def test_exact_worldwide_labels_and_clear_caveat(self):
        self.add(' WORLDWIDE ','anywhere','Global','Worldwide except UK');msg=self.new(self.db);self.assertIn('requisitos pendientes de verificar',msg);self.assertEqual(self.receipts(),['1','2','3']);self.assertNotIn('except UK',msg)
    def test_lot_tie_and_next_cycle_without_duplicates(self):
        self.add(*(['Worldwide']*5));msg=self.new(self.db);self.assertIn('Test 1',msg);self.assertNotIn('Test 4',msg);self.assertEqual(self.receipts(),['1','2','3']);msg=self.new(self.db);self.assertIn('Test 4',msg);self.assertIn('Test 5',msg);self.assertEqual(self.new(self.db),'');self.assertEqual(self.receipts(),['1','2','3','4','5'])
    def test_paused_or_failed_no_receipt(self):
        self.add('Worldwide');self.db.execute("UPDATE meta SET v='1' WHERE k='paused'");self.db.commit();self.assertEqual(self.new(self.db),'');self.db.execute("UPDATE meta SET v='0' WHERE k='paused'");self.db.execute("UPDATE meta SET v='Error' WHERE k='status'");self.db.commit();self.assertEqual(self.new(self.db),'');self.assertEqual(self.receipts(),[])
    def test_no_retroactive_change_to_receipts(self):
        self.add('Worldwide','Europe');self.db.execute("INSERT INTO notified VALUES('2')");self.db.commit();self.new(self.db);self.assertEqual(self.receipts(),['1','2']);self.assertEqual(self.db.execute('SELECT count(*) FROM jobs').fetchone()[0],2)
    def test_unknown_base_rejected(self):
        with self.assertRaises(ValueError):candidate(ORIGINAL.replace(OLD,'eligible=[]'))

if __name__=='__main__':unittest.main(verbosity=2)
