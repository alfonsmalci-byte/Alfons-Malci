import os,json,tempfile,unittest
from unittest.mock import patch
import receipt_key_recovery_qa as proto
from pathlib import Path
from memoria_avanzada_luna import Recuerdos
from failed_ingress_encrypted_qa import UnansweredQa,ReceiptError
from receipt_key_recovery_qa import make_capsule,restore_missing_key
PASSPHRASE=b"synthetic high entropy fixture only 123456"
class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"recuerdos_luna.json";self.v=UnansweredQa(Recuerdos(self.path))
        t="Texto de laboratorio no contestado"
        self.v.save_failed_direct({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"message_id":1,"text":t},42,t)
    def test_roundtrip_recovery_no_raw_key_and_preserves_envelope(self):
        before=self.path.read_bytes();key=self.v.key.read_bytes()
        caps=make_capsule(self.v,PASSPHRASE)
        self.assertNotIn(key,caps);self.assertNotIn(b"Texto de laboratorio",caps);self.assertNotIn(PASSPHRASE,caps)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse(restore_missing_key(self.v,caps,PASSPHRASE))
        self.v.key.unlink()
        self.assertTrue(restore_missing_key(self.v,caps,PASSPHRASE))
        self.assertEqual(self.v.key.read_bytes(),key);self.assertEqual(self.v.key.stat().st_mode&0o777,0o600)
        self.assertEqual(self.path.read_bytes(),before);self.assertEqual(self.v.read(42)[0]["text"],"Texto de laboratorio no contestado")
    def test_wrong_phrase_capsule_and_unknown_format_no_new_key(self):
        before=self.path.read_bytes();caps=make_capsule(self.v,PASSPHRASE)
        self.v.key.unlink()
        with self.assertRaises(ReceiptError):restore_missing_key(self.v,caps,b"incorrect phrase fixture 12345")
        d=json.loads(caps);d["ciphertext"]="AAAA"
        with self.assertRaises(ReceiptError):restore_missing_key(self.v,json.dumps(d).encode(),PASSPHRASE)
        d=json.loads(caps);d["kdf"]="scrypt-999999999-8-1"
        with self.assertRaises(ReceiptError):restore_missing_key(self.v,json.dumps(d).encode(),PASSPHRASE)
        self.assertFalse(self.v.key.exists());self.assertEqual(self.path.read_bytes(),before)
    def test_other_capsule_existing_wrong_key_never_overwrite(self):
        before=self.path.read_bytes();caps=make_capsule(self.v,PASSPHRASE)
        self.v.key.write_bytes(os.urandom(32));wrong=self.v.key.read_bytes()
        with self.assertRaises(ReceiptError):restore_missing_key(self.v,caps,PASSPHRASE)
        self.assertEqual(self.v.key.read_bytes(),wrong);self.assertEqual(self.path.read_bytes(),before)
        with tempfile.TemporaryDirectory() as d:
            other=UnansweredQa(Recuerdos(Path(d)/"recuerdos_luna.json"))
            msg={"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"message_id":1,"text":"Otro registro de prueba"}
            other.save_failed_direct(msg,42,msg["text"]);other_caps=make_capsule(other,PASSPHRASE)
            self.v.key.unlink()
            with self.assertRaises(ReceiptError):restore_missing_key(self.v,other_caps,PASSPHRASE)
            self.assertFalse(self.v.key.exists());self.assertEqual(self.path.read_bytes(),before)
    def test_race_creates_destination_before_publish(self):
        before=self.path.read_bytes();caps=make_capsule(self.v,PASSPHRASE)
        self.v.key.unlink();other=os.urandom(32);rename=proto._rename_noreplace
        def race(src,dest):
            dest.write_bytes(other);dest.chmod(0o600)
            return rename(src,dest)
        with patch.object(proto,"_rename_noreplace",side_effect=race):
            with self.assertRaises(ReceiptError):restore_missing_key(self.v,caps,PASSPHRASE)
        self.assertEqual(self.v.key.read_bytes(),other)
        self.assertEqual(self.path.read_bytes(),before)
    def test_insecure_key_path_refusal_and_no_passphrase_short(self):
        with self.assertRaises(ReceiptError):make_capsule(self.v,b"short")
        caps=make_capsule(self.v,PASSPHRASE)
        key=self.v.key.read_bytes();self.v.key.unlink()
        unrelated=self.root/"unrelated";unrelated.write_bytes(b"fixture")
        self.v.key.symlink_to(unrelated)
        with self.assertRaises(ReceiptError):restore_missing_key(self.v,caps,PASSPHRASE)
        self.assertTrue(self.v.key.is_symlink());self.assertEqual(unrelated.read_bytes(),b"fixture")
if __name__=="__main__":unittest.main()
