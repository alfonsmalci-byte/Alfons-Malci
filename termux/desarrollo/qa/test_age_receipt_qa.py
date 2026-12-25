"""Real native age PQ test under authorized disposable Termux UID (not phone)."""
import tempfile,unittest,json,os,pathlib,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from memoria_avanzada_luna import Recuerdos
import age_receipt_qa as ar
class NativeTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.path=self.root/"recuerdos_luna.json";self.r=Recuerdos(self.path)
        self.age=ar.NativeAge(Path(os.environ["PREFIX"]),self.root);self.v=ar.Proof(self.r,self.age)
    def save(self,t,i=5,c=42,**more):
        m={"chat":{"id":c,"type":"private"},"from":{"id":c,"is_bot":False},"message_id":i,"text":t,**more}
        return self.v.save_failed(m,c,t)
    def test_pq_roundtrip_and_private_key(self):
        self.r.recordar("Nota de control")
        self.assertTrue(self.save("Entrada de prueba sin contestar"))
        self.assertNotIn(b"Entrada de prueba sin contestar",self.path.read_bytes())
        key=self.v.key.read_bytes()
        identity,pub,_,_=ar.bundle_parts(self.age,key)
        self.assertIn(b"AGE-SECRET-KEY-PQ-1",identity);self.assertTrue(pub.startswith("age1pq1"))
        self.assertEqual(self.v.key.stat().st_mode&0o777,0o600)
        self.assertEqual(self.v.read(42)[0]["text"],"Entrada de prueba sin contestar")
        self.assertEqual(self.v.read(43),[])
        self.assertEqual(self.r.listar(),["Nota de control"])
        self.assertFalse((self.root/"memoria_telegram.json").exists())
    def test_duplicate_conflict_fresh_encryption_and_capacity(self):
        self.save("Nota de control");before=self.path.read_bytes()
        self.assertFalse(self.save("Nota de control"));self.assertEqual(self.path.read_bytes(),before)
        with self.assertRaises(ar.AgeError):self.save("Otro texto")
        self.assertEqual(self.path.read_bytes(),before)
        with patch.object(ar,"MAX_RECORDS",1):
            with self.assertRaises(ar.AgeError):self.save("Otra nota",6)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(self.save("Otra nota",6))
        self.assertNotEqual(json.loads(before)[ar.FIELD]["cipher"],json.loads(self.path.read_bytes())[ar.FIELD]["cipher"])
    def test_public_recipient_cannot_forge_authenticated_writer(self):
        self.save("Nota de control");d=json.loads(self.path.read_bytes())
        _,pub,_,_=ar.bundle_parts(self.age,self.v.key.read_bytes())
        forged=[{"chat":42,"message":5,"text":"Texto sustituto","kind":"model_failed","source":"direct_submission"}]
        d[ar.FIELD]["cipher"]=ar.b64(self.age.encrypt(pub,json.dumps(forged).encode()))
        self.path.write_text(json.dumps(d));before=self.path.read_bytes()
        with self.assertRaises(ar.AgeError):self.v.read(42)
        with self.assertRaises(ar.AgeError):self.save("Otra nota",6)
        self.assertEqual(self.path.read_bytes(),before)
    def test_cipher_corruption_and_missing_key_fail_closed(self):
        self.save("Nota de control");key=self.v.key.read_bytes();before=self.path.read_bytes()
        self.v.key.unlink()
        with self.assertRaises(ar.AgeError):self.v.save_failed({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"message_id":6,"text":"Otra nota"},42,"Otra nota")
        self.assertEqual(self.path.read_bytes(),before);self.assertFalse(self.v.key.exists())
        self.v.key.write_bytes(key);self.v.key.chmod(0o600)
        d=json.loads(before);ct=bytearray(ar.un64(d[ar.FIELD]["cipher"]));ct[-1]^=1;d[ar.FIELD]["cipher"]=ar.b64(ct)
        self.path.write_text(json.dumps(d));broken=self.path.read_bytes()
        with self.assertRaises(ar.AgeError):self.v.read(42)
        self.assertEqual(self.path.read_bytes(),broken)
    def test_recovery_distinct_and_no_overwrite(self):
        self.save("Nota de control");before=self.path.read_bytes();key=self.v.key.read_bytes()
        _,pub,_,_=ar.bundle_parts(self.age,key)
        with self.assertRaises(ar.AgeError):self.v.capsule(pub)
        recovery,recovery_pub=self.age.identity()
        wrong,_=self.age.identity()
        cap=self.v.capsule(recovery_pub)
        self.assertNotIn(key,cap);self.assertFalse(self.v.restore(cap,recovery))
        self.v.key.unlink()
        with self.assertRaises(ar.AgeError):self.v.restore(cap,wrong)
        self.assertFalse(self.v.key.exists());self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(self.v.restore(cap,recovery));self.assertEqual(self.v.key.read_bytes(),key)
        self.assertEqual(self.v.read(42)[0]["text"],"Nota de control")
        self.assertEqual(self.path.read_bytes(),before)
        self.v.key.write_bytes(b"synthetic wrong")
        with self.assertRaises(ar.AgeError):self.v.restore(cap,recovery)
        self.assertEqual(self.v.key.read_bytes(),b"synthetic wrong")
    def test_forward_secret_no_new_key(self):
        for t,meta in (("Nota",{"forward_origin":{"type":"user"}}),("Nota",{"from":{"id":43,"is_bot":False}}),
                       ("GROQ_API_KEY: synthetic",{}),("Nota",{"photo":[{"file_id":"f"}]})):
            with self.assertRaises(ar.AgeError):self.save(t,**meta)
        self.assertFalse(self.path.exists());self.assertFalse(self.v.key.exists())
    def test_legacy_actual_writer_retains_envelope(self):
        self.r.recordar("Nota visible");self.save("Entrada de laboratorio")
        before=json.loads(self.path.read_bytes())[ar.FIELD]
        r=subprocess.run([sys.executable,"-I","-c","""
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from memoria_avanzada_luna import Recuerdos
r=Recuerdos(Path(sys.argv[2]));assert r.recordar('Nota escritor anterior');assert r.aprender('campo seguro','verde')=='guardado'
assert 'Entrada de laboratorio' not in repr(r.listar())
""",str(Path(__file__).parent/"exact43"),str(self.path)],capture_output=True,timeout=15)
        self.assertEqual(r.returncode,0,r.stderr.decode())
        self.assertEqual(json.loads(self.path.read_bytes())[ar.FIELD],before)
        self.assertEqual(self.v.read(42)[0]["text"],"Entrada de laboratorio")
        self.assertIn("Nota escritor anterior",self.r.listar())
if __name__=="__main__":unittest.main()
