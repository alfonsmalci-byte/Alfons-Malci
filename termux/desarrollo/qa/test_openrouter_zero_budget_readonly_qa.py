import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import openrouter_zero_budget_readonly_qa as q
KEY="sk-or-v1-"+"x"*48
GOOD={"data":{"is_management_key":False,"limit":0,"limit_remaining":0,
    "limit_reset":None,"include_byok_in_limit":True,
    "budgets":[{"scope":"key_limit","limit_usd":0,"remaining_usd":0,"reset_interval":None,"resets_at":None,"include_byok":True}],
    "effective_budget":{"scope":"key_limit","remaining_usd":0},
    "free_model_daily_requests":{"used":2,"limit":50,"remaining":48},
    "label":"SYNTHETIC_PRIVATE_LABEL","is_free_tier":True}}
class Probe(unittest.TestCase):
    def test_strict_metadata(self):
        r=q.classify(GOOD)
        self.assertEqual(r["LIMITE_CERO_PERMANENTE"],"COMPROBADO")
        self.assertEqual(r["AUTORIZACION_COSTE"],"NO_COMPROBADA")
        self.assertNotIn("SYNTHETIC",json.dumps(r))
        self.assertEqual(r["CUPO_MODELOS_GRATIS"],"DISPONIBLE")
        for field,value in (("limit",False),("limit",0.00001),("limit",10**1000),("limit",None),("limit_reset","daily"),
            ("limit_remaining","0"),("include_byok_in_limit",False),("budgets",[]),("effective_budget",None)):
            d={"data":dict(GOOD["data"],**{field:value})}
            with self.subTest(field=field,value=value):
                self.assertEqual(q.classify(d)["LIMITE_CERO_PERMANENTE"],"NO_COMPROBADO")
        with self.assertRaises(ValueError):q.classify({"data":{"is_management_key":True}})
        self.assertEqual(q.classify({"data":{"is_management_key":False}})["LIMITE_CERO_PERMANENTE"],"NO_COMPROBADO")
    def test_file_only_and_private(self):
        with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,{},clear=True):
            p=Path(td)/".env"
            p.write_text("OTHER=SYNTHETIC\nOPENROUTER_API_KEY="+KEY+"\n");p.chmod(0o600)
            self.assertEqual(q.read_luna_key(p),KEY)
            p.write_text("OPENROUTER_API_KEY="+KEY+"\nOPENROUTER_API_KEY="+KEY+"\n")
            with self.assertRaises(ValueError):q.read_luna_key(p)
            p.write_text("OPENROUTER_API_KEY="+KEY+"\n");p.chmod(0o644)
            with self.assertRaises(ValueError):q.read_luna_key(p)
            p.chmod(0o600)
            l=p.with_name("link");l.symlink_to(p)
            with self.assertRaises(OSError):q.read_luna_key(l)
            with patch.dict(os.environ,{"OPENROUTER_API_KEY":"different"}):
                with self.assertRaises(ValueError):q.read_luna_key(p)
    def test_endpoint_and_no_post(self):
        class Response:
            status=200
            def geturl(self):return q.ENDPOINT
            def read(self,n):return json.dumps(GOOD).encode()
            def __enter__(self):return self
            def __exit__(self,*_):return False
        class Opener:
            def open(self,req,timeout):
                self.req=req
                assert req.full_url==q.ENDPOINT and req.get_method()=="GET" and req.data is None
                assert req.get_header("Authorization")=="Bearer "+KEY
                return Response()
        o=Opener()
        with patch.object(q.request,"build_opener",return_value=o) as build:
            self.assertEqual(q.metadata(KEY),GOOD)
            self.assertIsInstance(build.call_args.args[1],q.NoRedirect)
            self.assertIsNone(build.call_args.args[1].redirect_request())
        with self.assertRaises(ValueError):q.reject_duplicates([("data",{}),("data",{})])
if __name__=="__main__":unittest.main()
