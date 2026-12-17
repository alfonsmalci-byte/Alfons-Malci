#!/usr/bin/env python3
"""Offline packaging tests; synthetic bytes are not an APK or a signature test."""
import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().with_name("pack-luna-direct-zip.py")
MODULE = importlib.util.spec_from_file_location("pack_luna", SCRIPT)
PACK = importlib.util.module_from_spec(MODULE)
MODULE.loader.exec_module(PACK)

def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

class DirectZip(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.TemporaryDirectory()
        self.addCleanup(self.base.cleanup)
        self.folder = Path(self.base.name)
        self.apk = self.folder / "synthetic.bin"
        self.apk.write_bytes(b"synthetic test; not an APK")
        self.output = self.folder / "Luna-App.zip"

    def test_exact_single_entry_at_reviewed_fixture_size(self):
        if not os.environ.get("LUNA_FULL_SIZE_QA"):
            self.skipTest("Use LUNA_FULL_SIZE_QA=1 to cover the 513,470,254-byte size")
        with self.apk.open("r+b") as fake:
            fake.truncate(513_470_254)
            fake.seek(-4, 2)
            fake.write(b"TAIL")
        expected = sha(self.apk)
        self.assertEqual(PACK.write_verified_zip(self.apk, expected, self.folder), self.output)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        with zipfile.ZipFile(self.output) as archive:
            self.assertEqual(archive.namelist(), ["Luna.apk"])
            with archive.open("Luna.apk") as entry:
                self.assertEqual(hashlib.file_digest(entry, "sha256").hexdigest(), expected)
        self.assertEqual(list(self.folder.glob(".luna-zip-*")), [])
        print(f"LUNA_DIRECT_ZIP_SIZE_PASS input={self.apk.stat().st_size} zip={self.output.stat().st_size}")

    def test_hash_rejection_removes_only_work_files(self):
        with self.assertRaisesRegex(ValueError, "cambió"):
            PACK.write_verified_zip(self.apk, "0" * 64, self.folder)
        self.assertFalse(self.output.exists())
        self.assertTrue(self.apk.is_file())
        self.assertEqual(list(self.folder.glob(".luna-zip-*")), [])

    def test_preserves_prior_zip_and_symlink(self):
        self.output.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            PACK.write_verified_zip(self.apk, sha(self.apk), self.folder)
        self.assertEqual(self.output.read_bytes(), b"original")
        self.output.unlink()
        self.output.symlink_to(self.folder / "missing")
        with self.assertRaises(FileExistsError):
            PACK.write_verified_zip(self.apk, sha(self.apk), self.folder)
        self.assertTrue(self.output.is_symlink())

    def test_real_verifier_failure_prevents_cli_output(self):
        baseline = self.folder / "baseline"
        baseline.write_bytes(b"synthetic historical APK stand-in")
        command = [sys.executable, str(SCRIPT), "--tools", str(self.folder),
                   "--candidate", str(self.apk), "--candidate-sha256", "0" * 64,
                   "--baseline", str(baseline), "--reviewed-unsigned", str(baseline),
                   "--reviewed-unsigned-sha256", sha(baseline), "--candidate-version", "6",
                   "--output-dir", str(self.folder)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Candidate SHA-256 mismatch", result.stderr)
        self.assertFalse(self.output.exists())

if __name__ == "__main__":
    unittest.main(verbosity=2)
