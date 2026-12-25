import os,json,tempfile,unittest,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from memoria_avanzada_luna import Recuerdos
from failed_ingress_encrypted_qa import UnansweredQa,ReceiptError,FIELD,KEY,_b64,_un64
import failed_ingress_encrypted_qa as proto
class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"recuerdos_luna.json";self.r=Recuerdos(self.path)
        self.v=UnansweredQa(self.r)
    def msg(self,t,i=5,c=42,**more):
        return {"chat":{"id":c,"type":"private"},"from":{"id":c,"is_bot":False},"message_id":i,"text":t,**more}
    def save(self,t,i=5,c=42,**more):return self.v.save_failed_direct(self.msg(t,i,c,**more),c,t)
    def test_roundtrip_private_and_no_provider_visible_history(self):
        self.r.recordar("Nota de control")
        self.assertTrue(self.save("Un mensaje privado de laboratorio"))
        self.assertNotIn(b"Un mensaje privado de laboratorio",self.path.read_bytes())
        self.assertEqual(self.v.key.stat().st_mode&0o777,0o600)
        self.assertFalse((self.root/"memoria_telegram.json").exists())
        self.assertEqual(self.r.listar(),["Nota de control"])
        new=UnansweredQa(Recuerdos(self.path))
        self.assertEqual(new.read(42)[0]["text"],"Un mensaje privado de laboratorio")
        self.assertEqual(new.read(43),[])
        self.assertEqual(new.read(42)[0]["kind"],"model_failed")
        self.assertEqual(new.read(42)[0]["source"],"direct_submission")
    def test_dedup_conflict_no_write_and_fresh_nonce(self):
        self.assertTrue(self.save("Nota de laboratorio"));before=self.path.read_bytes()
        first=json.loads(before)[FIELD]["nonce"]
        self.assertFalse(self.save("Nota de laboratorio"));self.assertEqual(self.path.read_bytes(),before)
        with self.assertRaises(ReceiptError):self.save("Otra nota")
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(self.save("Otra nota",6))
        self.assertNotEqual(json.loads(self.path.read_bytes())[FIELD]["nonce"],first)
        self.assertEqual(len(self.v.read(42)),2)
    def test_key_missing_replaced_and_insecure_fail_closed(self):
        self.save("Nota de laboratorio");before=self.path.read_bytes();key=self.v.key.read_bytes()
        self.v.key.rename(self.root/"saved-key")
        with self.assertRaises(ReceiptError):self.save("Otra nota",6)
        self.assertFalse(self.v.key.exists());self.assertEqual(self.path.read_bytes(),before)
        self.v.key.write_bytes(os.urandom(32));self.v.key.chmod(0o600)
        with self.assertRaises(ReceiptError):self.v.read(42)
        self.assertEqual(self.path.read_bytes(),before)
        self.v.key.write_bytes(key);self.v.key.chmod(0o644)
        with self.assertRaises(ReceiptError):self.v.read(42)
        self.assertEqual(self.path.read_bytes(),before)
        self.v.key.chmod(0o600);self.assertEqual(self.v.read(42)[0]["text"],"Nota de laboratorio")
    def test_corruption_authentication_and_no_automatic_replacement(self):
        self.save("Nota de laboratorio");d=json.loads(self.path.read_bytes())
        ct=bytearray(_un64(d[FIELD]["ciphertext"]));ct[-1]^=1;d[FIELD]["ciphertext"]=_b64(ct)
        self.path.write_text(json.dumps(d));before=self.path.read_bytes()
        with self.assertRaises(ReceiptError):self.v.read(42)
        with self.assertRaises(ReceiptError):self.save("Otra nota",6)
        self.assertEqual(self.path.read_bytes(),before)
    def test_no_untrusted_or_secret_and_no_dependency_no_key(self):
        for t,meta in (("Nota",{"forward_origin":{"type":"user"}}),("Nota",{"from":{"id":99,"is_bot":False}}),
                       ("Nota",{"photo":[{"file_id":"f"}]}),("GROQ_API_KEY: synthetic",{}),("Nota",{"message_id":True})):
            with self.subTest(t=t,meta=meta),self.assertRaises(ReceiptError):self.save(t,**meta)
        self.assertFalse(self.path.exists());self.assertFalse(self.v.key.exists())
        with patch.object(proto,"_crypto",side_effect=ReceiptError("no crypto")):
            with self.assertRaises(ReceiptError):self.save("Nota válida")
        self.assertFalse(self.v.key.exists());self.assertFalse(self.path.exists())
    def test_cap_refusal_preserves_records(self):
        self.save("Nota de laboratorio");before=self.path.read_bytes()
        with patch.object(proto,"MAX_RECORDS",1):
            with self.assertRaises(ReceiptError):self.save("Otra nota",6)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(len(self.v.read(42)),1)
    def test_symlink_and_multi_link_key_refused(self):
        self.save("Nota de laboratorio");before=self.path.read_bytes()
        saved=self.root/"saved-key";self.v.key.rename(saved)
        self.v.key.symlink_to(saved)
        with self.assertRaises(ReceiptError):self.v.read(42)
        self.v.key.unlink();os.link(saved,self.v.key)
        with self.assertRaises(ReceiptError):self.v.read(42)
        self.assertEqual(self.path.read_bytes(),before)
    def test_new_marker_policy_on_reopen_preserves_ciphertext(self):
        self.save("Nota de laboratorio")
        d=json.loads(self.path.read_bytes());key=self.v.key.read_bytes()
        record={"chat":42,"message":6,"text":"GROQ_API_KEY: synthetic_only","kind":"model_failed","source":"direct_submission"}
        d[FIELD]=proto._encrypt([record],key)
        self.path.write_text(json.dumps(d));before=self.path.read_bytes()
        self.assertEqual(self.v.read(42),[])
        self.assertEqual(self.path.read_bytes(),before)
        self.assertNotIn(b"synthetic_only",before)
    def test_key_changed_between_encryption_and_publication(self):
        self.save("Nota de laboratorio");before=self.path.read_bytes()
        original=self.v.key.read_bytes()
        real=proto._encrypt
        def change(records,key):
            result=real(records,key)
            self.v.key.write_bytes(os.urandom(32))
            return result
        with patch.object(proto,"_encrypt",side_effect=change):
            with self.assertRaises(ReceiptError):self.save("Otra nota",6)
        self.assertEqual(self.path.read_bytes(),before)
        self.v.key.write_bytes(original);self.assertEqual(len(self.v.read(42)),1)
    def test_legacy_actual_writer_retains_envelope_and_no_retrieval(self):
        self.r.recordar("Nota nueva");self.save("Texto no contestado de laboratorio")
        old=json.loads(self.path.read_bytes())[FIELD]
        r=subprocess.run([sys.executable,"-I","-c","""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from memoria_avanzada_luna import Recuerdos
r=Recuerdos(Path(sys.argv[2]))
assert 'Texto no contestado de laboratorio' not in repr(r.listar())
assert r.recordar('Nota escritor anterior')
assert r.aprender('campo seguro','verde')=='guardado'
""",str(Path(__file__).parent/"exact43"),str(self.path)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr.decode())
        self.assertEqual(json.loads(self.path.read_bytes())[FIELD],old)
        self.assertEqual(self.v.read(42)[0]["text"],"Texto no contestado de laboratorio")
        self.assertIn("Nota escritor anterior",self.r.listar())
if __name__=="__main__":unittest.main()
