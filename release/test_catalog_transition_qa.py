"""RSA-authenticated transition fixtures; never sign APKs or use an owner key."""
import base64
import copy
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parent
spec = spec_from_file_location("guard", ROOT / "verify-catalog-transition.py")
guard = module_from_spec(spec)
spec.loader.exec_module(guard)
OLD = tuple((Path(sys.argv[1]) / name).read_bytes() for name in ("live.json", "live.sig"))
sys.argv.pop(1)
NOW = int(time.time())
IM = (19197500, "a" * 64)
LM = (513470254, "b" * 64)


def row(identity, measurement, tag):
    i, title, package, code, version, asset = identity
    return dict(id=i, title=title, packageName=package, versionCode=code, versionName=version,
                apkSize=measurement[0], apkSha256=measurement[1], tag=tag, asset=asset)


class Transition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.key = cls.folder / "throwaway.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                        "-out", str(cls.key)], check=True, capture_output=True)
        cls.pub = subprocess.check_output(["openssl", "pkey", "-in", str(cls.key), "-pubout", "-outform", "DER"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.old = json.loads(OLD[0])
        self.bridge = copy.deepcopy(self.old)
        self.bridge.update(issuedAt=NOW, expiresAt=NOW+guard.WINDOW)
        self.bridge["entries"] = [x for x in self.bridge["entries"] if x["id"] != "installer"]
        self.bridge["entries"].append(row(guard.BRIDGE, IM, "luna-installer-v1.1.3"))
        self.v4 = copy.deepcopy(self.bridge)
        self.v4["schema"] = 4
        self.v4["entries"].append(row(guard.LUNA, LM, "luna-cognitive-review"))

    def sign(self, value):
        data = value if isinstance(value, bytes) else json.dumps(value).encode("utf-8")
        sig = subprocess.check_output(["openssl", "dgst", "-sha256", "-sign", str(self.key)], input=data)
        return data, sig

    def assess(self, v4=True):
        guard.plan(self.sign(self.old), self.sign(self.bridge), self.sign(self.v4) if v4 else None,
                   self.pub, NOW, IM, LM)

    def test_exact_published_v3_and_key(self):
        self.assertEqual(tuple(hashlib.sha256(blob).hexdigest() for blob in OLD),
                         (guard.OLD_INDEX, guard.OLD_SIGNATURE))
        self.assertEqual(set(guard.decode(OLD, base64.b64decode(guard.PUBLIC), 3, guard.IDS,
                                          NOW, require_live=False)[0]), guard.IDS)
        with self.assertRaisesRegex(ValueError, "signature"):
            guard.authenticate(OLD, self.pub)
        with self.assertRaisesRegex(ValueError, "signature"):
            guard.authenticate((OLD[0] + b" ", OLD[1]), base64.b64decode(guard.PUBLIC))

    def test_both_release_gates(self):
        self.assess(v4=False)
        self.assess()

    def test_old_client_cannot_be_offered_large_core_in_v3(self):
        self.bridge["entries"][-1] = self.v4["entries"][-1]
        with self.assertRaisesRegex(ValueError, "unexpected app"):
            self.assess(v4=False)

    def test_old_bridge_fails_before_large_feed(self):
        self.bridge["entries"][-1]["versionCode"] = 4
        with self.assertRaisesRegex(ValueError, "measured"):
            self.assess()

    def test_retains_files_and_control(self):
        for index in (0, 1):
            with self.subTest(index=index):
                saved = self.bridge["entries"][index]["apkSha256"]
                self.bridge["entries"][index]["apkSha256"] = "c" * 64
                with self.assertRaisesRegex(ValueError, "changed Files or Control"):
                    self.assess()
                self.bridge["entries"][index]["apkSha256"] = saved
        self.v4["entries"][0]["apkSha256"] = "c" * 64
        with self.assertRaisesRegex(ValueError, "changed a companion"):
            self.assess()

    def test_v4_rejects_luna_size_hash_and_asset(self):
        for key, value in (("apkSize", guard.LARGE+1), ("apkSha256", "d" * 64), ("asset", "Luna.zip")):
            with self.subTest(key=key):
                row = self.v4["entries"][-1]
                prior = row[key]
                row[key] = value
                with self.assertRaisesRegex(ValueError, "measured original-identity"):
                    self.assess()
                row[key] = prior

    def test_rejects_invalid_time(self):
        self.bridge["issuedAt"] = NOW+301
        with self.assertRaisesRegex(ValueError, "valid window"):
            self.assess()
        self.bridge["issuedAt"] = NOW
        self.v4["issuedAt"] = NOW-1
        self.v4["expiresAt"] = NOW+60
        with self.assertRaisesRegex(ValueError, "predates"):
            self.assess()

    def test_mixed_version_signature_fails_and_no_downgrade(self):
        v3 = self.sign(self.bridge)
        v4 = self.sign(self.v4)
        for data, sig in ((v4[0], v3[1]), (v3[0], v4[1])):
            with self.assertRaisesRegex(ValueError, "signature"):
                guard.authenticate((data, sig), self.pub)

    def test_signature_does_not_override_strict_json(self):
        data = json.dumps(self.v4).replace('"schema": 4', '"schema": 3, "schema": 4').encode()
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            guard.decode(self.sign(data), self.pub, 4, guard.IDS | {"luna"}, NOW)

    def test_expired_archived_baseline_is_not_current_offer(self):
        self.old["issuedAt"] -= guard.WINDOW
        self.old["expiresAt"] = self.old["issuedAt"] + guard.WINDOW
        self.assess()
        with self.assertRaisesRegex(ValueError, "valid window"):
            guard.decode(self.sign(self.old), self.pub, 3, guard.IDS, NOW)


if __name__ == "__main__":
    unittest.main(verbosity=2)
