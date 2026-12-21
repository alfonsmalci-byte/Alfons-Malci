import tempfile, unittest
from pathlib import Path
import luna_ingresos as m

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=m.db_open(Path(self.temp.name)/"db")
        self.job=dict(id=1,title="Multilingual Translator",company_name="Synthetic",url="https://remotive.com/remote-jobs/writing/test-1",salary="",candidate_required_location="Europe")
    def tearDown(self):
        self.db.close(); self.temp.cleanup()
    def test_scan_dedup(self):
        self.assertIn("1 coincidencias",m.scan(self.db,lambda:[self.job,self.job],now=100))
        self.assertIn("Remotive:",m.report(self.db))
    def test_rate_limit(self):
        m.scan(self.db,lambda:[self.job],now=100)
        self.assertIn("omitida",m.scan(self.db,lambda:self.fail("duplicate"),now=101))
    def test_reject_url(self):
        for url in ["http://remotive.com/remote-jobs/x","https://remotive.com.evil.example/remote-jobs/x","https://user@remotive.com/remote-jobs/x",None]:
            self.assertIsNone(m.classify(dict(self.job,url=url)))
    def test_failure_retains(self):
        m.scan(self.db,lambda:[self.job],now=100)
        def fail(): raise OSError()
        self.assertIn("fallida",m.scan(self.db,fail,now=100+m.INTERVAL))
        self.assertIn("Translator",m.report(self.db))
    def test_new_empty_not_stale(self):
        m.scan(self.db,lambda:[self.job],now=100)
        m.scan(self.db,lambda:[],now=100+m.INTERVAL)
        self.assertNotIn("Translator",m.report(self.db))
    def test_income(self):
        m.record(self.db,"traduccion",2000,500,60,"synthetic")
        self.assertIn("15.00 EUR/h",m.report(self.db))
    def test_amount_validation(self):
        for value in ["-1","NaN","Inf","0.001"]:
            with self.assertRaises(Exception): m.cents(value)
    def test_no_fake_income(self):
        self.assertIn("Sin ingresos comprobados",m.report(self.db))
    def test_reopen(self):
        m.record(self.db,"web",100,0,10,"synthetic")
        with m.db_open(Path(self.temp.name)/"db") as db:
            self.assertIn("1.00 EUR",m.report(db))

if __name__=="__main__": unittest.main()
