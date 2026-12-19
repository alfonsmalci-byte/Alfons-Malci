#!/usr/bin/env python3
"""Exercise the local bridge fixture, not an APK install or production catalogue."""
import hashlib
import http.client
import json
import pathlib
import ssl
import subprocess
import sys
import tempfile
import unittest

import catalogue as cat


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        for name in ("LUNA-Installer.apk", "recovery.apk"):
            (self.root / name).write_bytes(b"synthetic bridge".ljust(4096, b"x"))
        subprocess.run(["openssl", "genpkey", "-quiet", "-algorithm", "RSA", "-pkeyopt",
                        "rsa_keygen_bits:2048", "-out", self.root / "catalog-key.pem"], check=True)
        subprocess.run(["openssl", "pkey", "-in", self.root / "catalog-key.pem", "-pubout",
                        "-out", self.root / "test-pub.pem"], check=True)

    def sparse(self, size):
        with (self.root / "Luna.apk").open("wb") as stream:
            stream.write(b"synthetic start")
            stream.seek(size-3)
            stream.write(b"end")

    def signed(self, name):
        subprocess.run(["openssl", "dgst", "-sha256", "-verify", self.root / "test-pub.pem",
                        "-signature", self.root / (name+".sig"), self.root / (name+".json")],
                       check=True, stdout=subprocess.DEVNULL)
        return json.loads((self.root / (name+".json")).read_bytes())["entries"]

    def test_metadata_mode_unchanged(self):
        cat.prepare(self.root)
        self.assertEqual(self.signed("v4")[-1]["versionCode"], 6)
        self.assertFalse((self.root / "actual-core").exists())

    def test_reject_outside_v4_only_size_band(self):
        for size in (cat.LEGACY_LIMIT, cat.CORE_LIMIT+1):
            self.sparse(size)
            with self.assertRaises(ValueError):
                cat.core_offer(self.root)
        self.assertTrue((self.root / "catalog-key.pem").is_file())
        self.assertFalse((self.root / "actual-core").exists())

    def test_signed_metadata_and_lossless_tls_resume(self):
        self.sparse(cat.LEGACY_LIMIT+113)
        cat.prepare(self.root, actual=True)
        v3, v4 = self.signed("v3"), self.signed("v4")
        self.assertEqual([r["id"] for r in v3], ["installer", "files", "control"])
        self.assertEqual(v4[:-1], v3)
        row = v4[-1]
        self.assertEqual((row["id"], row["versionCode"], row["versionName"]), ("luna", 8, "1.3.2"))
        self.assertFalse((self.root / "catalog-key.pem").exists())
        subprocess.run(["openssl", "req", "-quiet", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", self.root / "tls.key", "-out", self.root / "tls.pem"], check=True)
        server = subprocess.Popen([sys.executable, cat.__file__, "serve", self.root],
                                  stdout=subprocess.PIPE, text=True)
        def stop():
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
            server.stdout.close()
        self.addCleanup(stop)
        self.assertEqual(server.stdout.readline().strip(), "luna_bridge_tls_ready")
        context = ssl.create_default_context(cafile=self.root / "tls.pem")
        def get(headers=None):
            conn = http.client.HTTPSConnection("127.0.0.1", 8443, context=context, timeout=15)
            self.addCleanup(conn.close)
            conn.request("GET", cat.CORE_URL, headers=headers or {})
            return conn.getresponse()
        total = row["apkSize"]
        for range_header in ("bytes=0-", "bytes=9-10", f"bytes={total}-", "bytes=99999999999-"):
            with get({"Range":range_header}) as invalid:
                self.assertEqual(invalid.status, 416)
                self.assertEqual(invalid.getheader("Content-Range"), f"bytes */{total}")
                self.assertEqual(invalid.read(), b"")
        with get() as first:
            self.assertEqual(first.status, 200)
            self.assertEqual(first.getheader("Content-Length"), str(total))
            with self.assertRaises(http.client.IncompleteRead) as truncated:
                first.read()
            prefix=truncated.exception.partial
            self.assertEqual(len(prefix), cat.CUT)
        actual = hashlib.sha256(prefix)
        with get({"Range": f"bytes={cat.CUT}-"}) as tail:
            self.assertEqual(tail.status, 206)
            self.assertEqual(tail.getheader("Content-Range"), f"bytes {cat.CUT}-{total-1}/{total}")
            self.assertEqual(tail.getheader("Content-Length"), str(total-cat.CUT))
            while chunk := tail.read(65536):
                actual.update(chunk)
        self.assertEqual(actual.hexdigest(), row["apkSha256"])
        (self.root / "mode").write_text("v4-invalid")
        with get() as denied:
            self.assertEqual(denied.status, 404)


if __name__ == "__main__":
    unittest.main()
