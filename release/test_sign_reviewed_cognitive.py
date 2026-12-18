"""Control-flow tests only. Never open a keystore or run apksigner."""
import hashlib
import os
import pathlib
import pty
import subprocess
import tempfile
import unittest


SCRIPT = pathlib.Path(__file__).with_name("sign-reviewed-cognitive-private.sh")
CANDIDATE = b"reviewed fixture APK"
BASELINE = b"original fixture APK"
CERT = "32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88"


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.out = self.root / "private"
        self.out.mkdir(mode=0o700)
        self.log = self.root / "attempted-sign"
        self.input = self.root / "input.apk"
        self.input.write_bytes(CANDIDATE)
        self.baseline = self.root / "baseline.apk"
        self.baseline.write_bytes(BASELINE)
        self.store = self.root / "not-a-keystore"
        self.store.touch()
        self.script = self.root / SCRIPT.name
        self.script.write_text(SCRIPT.read_text()
            .replace("readonly unsigned_bytes=513458790", f"readonly unsigned_bytes={len(CANDIDATE)}")
            .replace("96693da5bdc97a3a9cf3724affbfa0389d80e7f14cb5ee50254315d836d20c0b",
                     hashlib.sha256(CANDIDATE).hexdigest())
            .replace("9c7fc448d0672289224deb488c7802ba811b719e8505ce158c7f11be88951e8d",
                     hashlib.sha256(BASELINE).hexdigest()))
        (self.root / "verify-luna-signed-pair.py").write_text(f'''
import os
def metadata(*args): return 3, ""
def certificate(*args): return "" if os.getenv("FAIL_CRYPT_ANCHOR") else "{CERT}"
if __name__ == "__main__" and os.getenv("FAIL_PAIR"): raise SystemExit(51)
''')
        (self.root / "luna-autonoma-sign.sh").write_text(
            'set -eu\nprintf called >"$TEST_LOG"\nprintf signed >"$6"\n')
        (self.root / "check_luna_elf_pages.py").write_text('''
import os, pathlib, sys
if os.getenv("FAIL_ELF") == pathlib.Path(sys.argv[1]).name:
    raise SystemExit(52)
''')
        for tool in ("apksigner", "zipalign", "aapt"):
            p = self.root / tool
            p.write_text("#!/bin/sh\nexit 91\n")
            p.chmod(0o700)

    def invoke(self, **overrides):
        master, slave = pty.openpty()
        try:
            env = dict(os.environ, CI="", GITHUB_ACTIONS="", ANDROID_BUILD_TOOLS=str(self.root),
                       TEST_LOG=str(self.log))
            env.update(overrides)
            return subprocess.run(["bash", self.script, self.input, self.baseline, self.store, "fixture",
                                   self.out], env=env, stdin=slave, capture_output=True, timeout=10)
        finally:
            os.close(slave)
            os.close(master)

    def assert_empty(self):
        self.assertEqual(list(self.out.iterdir()), [])

    def test_commits_only_verified_result(self):
        r = self.invoke()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.out / "Luna.apk").read_bytes(), b"signed")
        self.assertEqual(len(list(self.out.iterdir())), 1)

    def test_rejects_wrong_build_before_signing(self):
        self.input.write_bytes(b"X" * len(CANDIDATE))
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertFalse(self.log.exists())
        self.assert_empty()

    def test_rejects_wrong_cert_before_signing(self):
        self.assertNotEqual(self.invoke(FAIL_CRYPT_ANCHOR="1").returncode, 0)
        self.assertFalse(self.log.exists())
        self.assert_empty()

    def test_rejects_wrong_elf_before_signing(self):
        self.assertNotEqual(self.invoke(FAIL_ELF="reviewed.apk").returncode, 0)
        self.assertFalse(self.log.exists())
        self.assert_empty()

    def test_never_leaves_signed_file_if_verification_fails(self):
        for error in ({"FAIL_PAIR": "1"}, {"FAIL_ELF": "signed.apk"}):
            with self.subTest(error=error):
                self.assertNotEqual(self.invoke(**error).returncode, 0)
                self.assertTrue(self.log.exists())
                self.assert_empty()

    def test_never_overwrites_or_runs_ci(self):
        self.assertNotEqual(self.invoke(CI="true").returncode, 0)
        self.assert_empty()
        result = self.out / "Luna.apk"
        result.write_bytes(b"preserve me")
        self.assertNotEqual(self.invoke().returncode, 0)
        self.assertFalse(self.log.exists())
        self.assertEqual(result.read_bytes(), b"preserve me")
