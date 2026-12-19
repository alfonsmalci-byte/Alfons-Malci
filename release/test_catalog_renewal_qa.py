"""RSA rehearsal of v3 renewal. Pass a directory containing exact live.json/live.sig."""
import base64
import copy
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

spec = spec_from_file_location("catalog_renewal", Path(__file__).with_name("verify-catalog-renewal.py"))
renewal = module_from_spec(spec)
spec.loader.exec_module(renewal)
gate = renewal.gate
files = Path(sys.argv.pop(1))
public = gate.read_pair([files / "live.json", files / "live.sig"])
public_body = json.loads(public[0])
OLD_END = public_body["expiresAt"]
PREPARE = OLD_END - 8*86400


class RenewalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        path = Path(cls.folder.name)
        cls.addClassCleanup(cls.folder.cleanup)
        cls.key = path / "disposable.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                        "-out", str(cls.key)], check=True, capture_output=True)
        cls.pub = subprocess.check_output(["openssl", "pkey", "-in", str(cls.key), "-pubout", "-outform", "DER"])

    def setUp(self):
        self.body = copy.deepcopy(public_body)
        self.body.update(issuedAt=PREPARE, expiresAt=PREPARE+gate.WINDOW)
        self.old = self.sign(public_body)

    def sign(self, value):
        raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
        sig = subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", str(self.key)], input=raw)
        return raw, sig

    def inspect(self, when=PREPARE):
        return renewal.verify(self.old, self.sign(self.body), self.pub, when)

    def test_exact_published_pair_auth_and_old_expiry_boundary(self):
        key = base64.b64decode(gate.PUBLIC)
        self.assertEqual(tuple(hashlib.sha256(x).hexdigest() for x in public), (gate.OLD_INDEX, gate.OLD_SIGNATURE))
        gate.decode(public, key, 3, gate.IDS, OLD_END - 1)
        with self.assertRaisesRegex(ValueError, "valid window"):
            gate.decode(public, key, 3, gate.IDS, OLD_END)

    def test_renewal_keeps_installable_rows_after_legacy_expiry(self):
        end = self.body["expiresAt"]
        self.assertEqual(self.inspect(OLD_END), end)
        self.assertEqual(self.inspect(end-1), end)
        with self.assertRaisesRegex(ValueError, "valid window"):
            self.inspect(end)

    def test_rejects_nonadvancing_expiry_or_issuance(self):
        self.body["expiresAt"] = OLD_END
        with self.assertRaisesRegex(ValueError, "advance"):
            self.inspect()
        self.body["issuedAt"] = public_body["issuedAt"]
        self.body["expiresAt"] = OLD_END
        with self.assertRaisesRegex(ValueError, "advance"):
            self.inspect()

    def test_limits_window_and_future_skew(self):
        self.body["expiresAt"] += 1
        with self.assertRaisesRegex(ValueError, "signed lifetime"):
            self.inspect()
        self.body.update(issuedAt=PREPARE+300, expiresAt=PREPARE+gate.WINDOW)
        self.inspect()
        self.body["issuedAt"] += 1
        with self.assertRaisesRegex(ValueError, "valid window"):
            self.inspect()

    def test_refuses_changes_to_any_row_or_order(self):
        for index in range(3):
            with self.subTest(index=index):
                saved = self.body["entries"][index]["apkSha256"]
                self.body["entries"][index]["apkSha256"] = "0"*64
                with self.assertRaisesRegex(ValueError, "preserve"):
                    self.inspect()
                self.body["entries"][index]["apkSha256"] = saved
        self.body["entries"].reverse()
        with self.assertRaisesRegex(ValueError, "preserve"):
            self.inspect()

    def test_refuses_type_confusion_and_missing_apps(self):
        row = self.body["entries"][0]
        code = row["versionCode"]
        for invalid in (float(code), True, str(code)):
            with self.subTest(invalid=invalid):
                row["versionCode"] = invalid
                with self.assertRaisesRegex(ValueError, "preserve"):
                    self.inspect()
        row["versionCode"] = code
        self.body["entries"].pop()
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.inspect()

    def test_no_safe_crossed_pair_even_with_same_three_offer_rows(self):
        new = self.sign(self.body)
        self.inspect()
        gate.decode(self.old, self.pub, 3, gate.IDS, PREPARE)
        for crossed in ((new[0], self.old[1]), (self.old[0], new[1])):
            with self.assertRaisesRegex(ValueError, "signature"):
                renewal.verify(self.old, crossed, self.pub, PREPARE)

    def test_disposable_key_never_approved_by_public_pin(self):
        with self.assertRaisesRegex(ValueError, "signature"):
            renewal.verify(public, self.sign(self.body), base64.b64decode(gate.PUBLIC), PREPARE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
