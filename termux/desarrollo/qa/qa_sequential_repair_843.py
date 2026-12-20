"""P1 QA: sequential repair operations using the existing BoundDisk engine.

One authoritative active ID, immutable historical intent/journal pairs and
snapshots, shared repair gate and transaction lock. Synthetic private root
only; no migration of legacy records, no production service changes.
"""
import contextlib
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
import unittest

import qa_repair_journal_843 as journal
from qa_bound_disk_843 import BoundDisk, measure
from qa_operation_binding_843 import Blocked, manifest, reconcile
from qa_service_gate_843 import lease


def valid_id(op):
    if type(op) is not str or re.fullmatch('[0-9a-f]{32}', op) is None:
        raise Blocked('invalid operation ID')
    return op


class ScopedDisk(BoundDisk):
    def __init__(self, root, op):
        super().__init__(root)
        self.op = valid_id(op)
        self.journal = self.store / (self.op + '.journal.json')

    def intent_path(self):
        return self.store / (self.op + '.intent.json')


class Sequential:
    def __init__(self, root):
        self.root = Path(root)
        self.store = self.root / 'copias'
        self.pointer = self.store / 'active-id'
        self.guard = BoundDisk(self.root)

    def active(self):
        try:
            fd = os.open(self.pointer, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, 'rb') as f:
            s = os.fstat(f.fileno())
            if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid()
                    or stat.S_IMODE(s.st_mode) != 0o600 or s.st_nlink != 1):
                raise Blocked('unsafe active pointer')
            raw = f.read(34)
        if len(raw) != 33 or raw[-1:] != b'\n':
            raise Blocked('invalid active pointer')
        return valid_id(raw[:-1].decode('ascii'))

    def scoped(self, op):
        return ScopedDisk(self.root, op)

    def terminal(self, tx, expected, side):
        if side not in ('old', 'new'):
            raise Blocked('explicit terminal side required')
        intent = tx.read_intent()
        if intent[side] != expected:
            raise Blocked('previous digest not authorized')

        def no_repair():
            raise Blocked('previous operation pending')
        result = reconcile(intent, tx.op, tx.read, no_repair,
                           lambda: measure(tx.live), lambda: False)
        if result != ('restart_required' if side == 'new' else 'rolled_back_blocked'):
            raise Blocked('previous terminal side not authorized')
        # Preserve and verify both historical snapshots, not only live bytes.
        tx.archive(tx.read(), 'old')
        tx.archive(tx.read(), 'new')

    def start_next(self, op, old, new, verify, *, previous=None, hook=lambda _: None):
        tx = self.scoped(op)
        with lease(self.root, repair=True):
            with self.guard.lock():
                current = self.active()
                if any(os.path.lexists(p) for p in (self.guard.journal,
                                                    self.guard.intent_path())):
                    raise Blocked('legacy records require explicit migration')
                if current is None:
                    if previous is not None:
                        raise Blocked('missing predecessor')
                    # Only a genuinely empty synthetic history can bootstrap.
                    if any(p.name != 'repair.lock' for p in self.store.iterdir()):
                        raise Blocked('orphan history, no bootstrap')
                else:
                    if (type(previous) is not tuple or len(previous) != 3
                            or previous[0] != current or previous[1] != old):
                        raise Blocked('stale predecessor')
                    self.terminal(self.scoped(current), previous[1], previous[2])
                if any(os.path.lexists(p) for p in
                       (tx.journal, tx.intent_path(), self.store / op)):
                    raise Blocked('operation ID already used')
                if manifest(measure(tx.live)) != old or manifest(measure(tx.base, False)) != new:
                    raise Blocked('new repair baseline changed')
            # BoundDisk saves the pending journal and snapshots before
            # invoking this hook, under its transaction lock. Publish the
            # pointer here, not before intent creation. The exclusive gate
            # remains held; no live writes occur until the hook returns.
            def prepared(point):
                if point == 'pending':
                    hook('before-active')
                    journal.atomic(self.pointer, (op + '\n').encode('ascii'))
                    hook('active')
                hook(point)
            return tx.start(op, old, new, verify, prepared)

    def resume(self, op):
        with lease(self.root, repair=True):
            if self.active() != valid_id(op):
                raise Blocked('inactive operation')
            return self.scoped(op).resume(op)

    @contextlib.contextmanager
    def service(self, op, expected, side='new'):
        tx = self.scoped(op)
        # Acquire lifetime gate BEFORE checking pointer; never check then release.
        def verify():
            with self.guard.lock():
                if self.active() != op:
                    raise Blocked('inactive operation')
                self.terminal(tx, expected, side)
            return True
        with lease(self.root, verify=verify, consumer=True):
            yield


A, B, C = ('a'*32, 'b'*32, 'c'*32)


def baseline(root, label):
    for name in journal.NAMES:
        (root/'base'/name).write_bytes((label+name).encode())


def do_start(seq, op, previous=None, boundary=None):
    tx = seq.scoped(op)
    def hook(point):
        if point == boundary:
            os.kill(os.getpid(), signal.SIGKILL)
    return seq.start_next(op, manifest(measure(tx.live)),
                          manifest(measure(tx.base, False)), lambda: True,
                          previous=previous, hook=hook)


class QA(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for n in ('live', 'base', 'copias'):
            (self.root/n).mkdir(mode=0o700)
        for n in journal.NAMES:
            (self.root/'live'/n).write_bytes(('initial'+n).encode())
        for n in ('gate.lock', 'consumer.lock'):
            (self.root/n).touch(mode=0o600)
        (self.root/'live'/journal.CURSOR).write_bytes(b'125\n')
        self.seq = Sequential(self.root)
        baseline(self.root, 'first')
        self.assertEqual(do_start(self.seq, A), 'restart_required')
        self.first = self.seq.scoped(A)
        self.digest = self.first.read_intent()['new']
        self.previous = (A, self.digest, 'new')
        self.saved = self.history()
        baseline(self.root, 'second')

    def history(self):
        tx = self.first
        paths = [tx.journal, tx.intent_path()]
        paths += sorted(p for p in (tx.store/A).rglob('*') if p.is_file())
        return {str(p): p.read_bytes() for p in paths}

    def tearDown(self):
        self.assertEqual(self.history(), self.saved)
        self.assertEqual((self.root/'live'/journal.CURSOR).read_bytes(), b'125\n')

    def crash(self, boundary):
        p = subprocess.run([sys.executable, __file__, 'child', str(self.root),
                            self.digest, boundary], timeout=15)
        self.assertEqual(p.returncode, -signal.SIGKILL)

    def test_second_commit_and_stale_startup(self):
        self.assertEqual(do_start(self.seq, B, self.previous), 'restart_required')
        tx = self.seq.scoped(B)
        with self.seq.service(B, tx.read_intent()['new']):
            with self.assertRaises(BlockingIOError):
                with self.seq.service(B, tx.read_intent()['new']):
                    self.fail('duplicate consumer')
        with self.assertRaises(Blocked):
            with self.seq.service(A, self.digest):
                self.fail('old operation admitted')
        with self.assertRaises(Blocked):
            self.seq.resume(A)
        with self.assertRaises(Blocked):
            do_start(self.seq, A, (B, tx.read_intent()['new'], 'new'))

    def test_pending_second_rollback_and_third(self):
        self.crash('replace-0')
        tx = self.seq.scoped(B)
        with self.assertRaises(Blocked):
            with self.seq.service(B, tx.read_intent()['new']):
                self.fail('pending admitted')
        with self.assertRaises(Blocked):
            do_start(self.seq, C, (B, manifest(measure(tx.live)), 'old'))
        self.assertEqual(self.seq.resume(B), 'rolled_back_blocked')
        self.assertEqual(self.seq.resume(B), 'rolled_back_blocked')
        with self.seq.service(B, self.digest, 'old'):
            self.assertEqual(manifest(measure(tx.live)), self.digest)
        baseline(self.root, 'third')
        self.assertEqual(do_start(self.seq, C, (B, self.digest, 'old')), 'restart_required')
        self.assertEqual(self.seq.scoped(B).read()['phase'], 'rolled_back')

    def test_pointer_interruption_recovers(self):
        self.crash('active')
        self.assertEqual(self.seq.active(), B)
        tx = self.seq.scoped(B)
        self.assertEqual(tx.read()['phase'], 'pending')
        self.assertEqual(tx.read_intent()['id'], B)
        for op, digest in ((A, self.digest), (B, tx.read_intent()['new'])):
            with self.assertRaises(Blocked):
                with self.seq.service(op, digest):
                    self.fail('pending or stale startup')
        self.assertEqual(self.seq.resume(B), 'rolled_back_blocked')
        self.assertEqual(self.seq.resume(B), 'rolled_back_blocked')
        with self.seq.service(B, self.digest, 'old'):
            self.assertEqual(manifest(measure(self.first.live)), self.digest)
        self.assertEqual(do_start(self.seq, C, (B, self.digest, 'old')), 'restart_required')

    def check_unselected_preparation(self, boundary):
        self.crash(boundary)
        self.assertEqual(self.seq.active(), A)
        tx = self.seq.scoped(B)
        self.assertEqual(tx.read_intent()['id'], B)
        self.assertEqual(manifest(measure(tx.live)), self.digest)
        saved = {str(p): p.read_bytes() for p in [tx.intent_path(), tx.journal]
                 + sorted((tx.store/B).rglob('*')) if p.is_file()}
        with self.seq.service(A, self.digest):
            self.assertEqual(manifest(measure(tx.live)), self.digest)
        with self.assertRaises(Blocked):
            with self.seq.service(B, self.digest):
                self.fail('unselected preparation admitted')
        with self.assertRaises(Blocked):
            self.seq.resume(B)
        with self.assertRaises(Blocked):
            do_start(self.seq, B, self.previous)
        self.assertEqual(do_start(self.seq, C, self.previous), 'restart_required')
        self.assertEqual({p: Path(p).read_bytes() for p in saved}, saved)

    def test_interruption_after_intent_keeps_predecessor(self):
        self.check_unselected_preparation('intent')

    def test_interruption_after_pending_before_pointer_keeps_predecessor(self):
        self.check_unselected_preparation('before-active')

    def test_stale_predecessor_and_held_service(self):
        with self.assertRaises(Blocked):
            do_start(self.seq, B, (C, self.digest, 'new'))
        with self.seq.service(A, self.digest):
            with self.assertRaises(BlockingIOError):
                do_start(self.seq, B, self.previous)
        self.assertEqual(self.seq.active(), A)

    def test_old_side_not_implicitly_authorized(self):
        with self.assertRaises(Blocked):
            do_start(self.seq, B, (A, self.digest, 'old'))
        self.assertEqual(self.seq.active(), A)

    def test_reused_id_rejected_before_switch(self):
        with self.assertRaises(Blocked):
            do_start(self.seq, A, self.previous)
        self.assertEqual(self.seq.active(), A)

    def test_malformed_pointer_blocks(self):
        self.seq.pointer.write_bytes(b'../bad\n')
        with self.assertRaises(Blocked):
            do_start(self.seq, B, self.previous)
        with self.assertRaises(Blocked):
            with self.seq.service(A, self.digest):
                self.fail('invalid pointer admitted')
        self.assertEqual(manifest(measure(self.first.live)), self.digest)


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'child':
        do_start(Sequential(Path(sys.argv[2])), B,
                 (A, sys.argv[3], 'new'), sys.argv[4])
    else:
        unittest.main(verbosity=2)
