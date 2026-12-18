"""P1 laboratory only: integrate strict parser into synthetic transaction.
Run from the QA directory with the two original QA modules. No production
paths, network, real Telegram, or service supervisor. Not a release.
"""
import json
import os
import stat
import sys
import unittest
from unittest.mock import patch

import qa_repair_journal_843 as journal
import qa_journal_schema_843 as schema

MAX_JOURNAL = 16384


class StrictTransaction(journal.Transaction):
    def read(self):
        try:
            fd = os.open(self.journal, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, 'rb') as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode) != 0o600 or st.st_uid != os.getuid():
                raise ValueError('unsafe journal file')
            if st.st_size > MAX_JOURNAL:
                raise ValueError('journal too large')
            return schema.parse(f.read(MAX_JOURNAL + 1))

    def save(self, j):
        data = json.dumps(j, sort_keys=True).encode()
        schema.parse(data)
        journal.atomic(self.journal, data)


# Reuse original process-kill tests unchanged, but dispatch their children
# through this QA file so every recovery and apply uses the strict reader.
journal.Transaction = StrictTransaction
journal.__file__ = __file__


class IntegratedQA(journal.QA):
    def pending(self):
        self.kill('apply-1')
        return self.tx.journal.read_bytes()

    def reject_without_changes(self, raw):
        self.tx.journal.write_bytes(raw)
        before = self.state()
        with self.assertRaises((ValueError, OSError)):
            self.tx.recover()
        self.assertEqual(self.state(), before)
        self.assertEqual(self.tx.journal.read_bytes(), raw)
        self.assertEqual((self.tx.live / journal.CURSOR).read_bytes(), b'124\n')

    def test_duplicate_phase_cannot_claim_commit(self):
        raw = self.pending().replace(b'"phase": "pending"', b'"phase": "pending", "phase": "committed"')
        self.assertEqual(schema.legacy_parse(raw)['phase'], 'committed')
        self.reject_without_changes(raw)

    def test_malformed_snapshot_blocks_recovery(self):
        j = json.loads(self.pending())
        j['files']['b.py']['old']['mode'] = True
        self.reject_without_changes(json.dumps(j).encode())

    def test_truncated_oversize_and_invalid_utf8(self):
        raw = self.pending()
        for bad in (raw[:-1], b' ' * (MAX_JOURNAL + 1), b'\xff'):
            self.reject_without_changes(bad)

    def test_bounded_read_even_if_size_changes(self):
        self.pending()
        real_fstat = os.fstat
        class Reader:
            def __init__(self, fd):
                self.fd = fd
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                os.close(self.fd)
            def fileno(self):
                return self.fd
            def read(self, n):
                self_test.assertEqual(n, MAX_JOURNAL + 1)
                return b' ' * n
        self_test = self
        with patch.object(os, 'fdopen', side_effect=lambda fd, _: Reader(fd)), patch.object(os, 'fstat', wraps=real_fstat):
            with self.assertRaises(ValueError):
                self.tx.read()
        self.assertEqual(self.state(), journal.NEW)

    def test_bad_file_mode(self):
        raw = self.pending()
        self.tx.journal.chmod(0o644)
        self.reject_without_changes(raw)

    def test_nonregular_journal(self):
        self.tx.journal.symlink_to(self.tx.live / journal.CURSOR)
        with self.assertRaises(OSError):
            self.tx.recover()
        self.tx.journal.unlink()  # only synthetic link in temp directory
        os.mkfifo(self.tx.journal, 0o600)
        with self.assertRaises(ValueError):
            self.tx.recover()
        self.assertEqual(self.state(), journal.OLD)

    def test_invalid_save_preserves_previous_journal(self):
        raw = self.pending()
        j = json.loads(raw)
        j['phase'] = 'unknown'
        with self.assertRaises(ValueError):
            self.tx.save(j)
        self.assertEqual(self.tx.journal.read_bytes(), raw)
        self.assertEqual(self.state(), journal.NEW)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        journal.child(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == '--recover':
        print(StrictTransaction(sys.argv[2]).recover())
    else:
        suite = unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromTestCase(IntegratedQA), unittest.defaultTestLoader.loadTestsFromTestCase(schema.QA)))
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
