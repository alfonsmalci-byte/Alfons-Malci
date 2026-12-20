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
from unittest import mock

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
            raw = f.read(76)
        if re.fullmatch(rb'bootstrap:[0-9a-f]{64}\n', raw):
            return raw[:-1].decode('ascii')
        if not re.fullmatch(rb'[0-9a-f]{32}\n', raw):
            raise Blocked('invalid active pointer')
        return valid_id(raw[:-1].decode('ascii'))

    def initial_stage(self, path, old):
        """Recognize only private scratch for initial admission; never replay it."""
        if re.fullmatch(r'\.qa-bootstrap-[A-Za-z0-9_]+', path.name) is None:
            raise Blocked('unknown initial staging evidence')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as f:
            s = os.fstat(f.fileno())
            if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid()
                    or stat.S_IMODE(s.st_mode) != 0o600 or s.st_nlink != 1):
                raise Blocked('unsafe initial stage')
            raw = f.read(76)
        expected = ('bootstrap:' + old + '\n').encode('ascii')
        if not expected.startswith(raw):
            raise Blocked('initial stage contradicts authorized digest')

    def bootstrap(self, old):
        """Check initial state under both gate and transaction lock.
        The caller supplies the authorized digest independently of the marker.
        No restoration or replay of unselected operations is permitted.
        """
        if type(old) is not str or re.fullmatch('[0-9a-f]{64}', old) is None:
            raise Blocked('invalid bootstrap digest')
        if self.active() != 'bootstrap:' + old:
            raise Blocked('initial state not authorized')
        if manifest(measure(self.guard.live)) != old:
            raise Blocked('initial live bytes changed')
        # A terminal journal cannot coexist with an initial selector.
        # Unknown files and legacy state fail closed. Staged scratch files
        # retained after an interrupted atomic write are never used as input.
        entries = list(self.store.iterdir())
        if len(entries) > 256:
            raise Blocked('bootstrap evidence limit')
        ops = set()
        for p in entries:
            if p.name in ('repair.lock', 'active-id'):
                continue
            if p.name.startswith('.qa-bootstrap-'):
                self.initial_stage(p, old)
                continue
            if re.fullmatch(r'\.qa-stage-[A-Za-z0-9_]+', p.name):
                continue
            match = re.fullmatch(r'([0-9a-f]{32})(?:\.intent\.json|\.journal\.json)?', p.name)
            if match is None:
                raise Blocked('unknown bootstrap evidence')
            ops.add(match.group(1))
        for op in ops:
            tx = self.scoped(op)
            if not os.path.lexists(tx.intent_path()):
                raise Blocked('bootstrap evidence lacks intent')
            intent = tx.read_intent()
            if intent['id'] != op or intent['old'] != old:
                raise Blocked('bootstrap intent mismatch')
            rec = tx.read()
            if rec is not None:
                if rec['id'] != op or rec['phase'] != 'pending':
                    raise Blocked('bootstrap evidence is not preactivation')
                for side in ('old', 'new'):
                    if manifest({n: rec['files'][n][side] for n in journal.NAMES}) != intent[side]:
                        raise Blocked('bootstrap journal digest mismatch')
                    tx.archive(rec, side)
        return True

    @contextlib.contextmanager
    def initial_service(self, expected, *, consumer=True):
        if type(consumer) is not bool:
            raise Blocked('explicit boolean consumer role required')
        def verify():
            with self.guard.lock():
                return self.bootstrap(expected)
        with lease(self.root, verify=verify, consumer=consumer):
            yield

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

    def _check_empty_history(self, old):
        if type(old) is not str or re.fullmatch('[0-9a-f]{64}', old) is None:
            raise Blocked('invalid bootstrap digest')
        if manifest(measure(self.guard.live)) != old:
            raise Blocked('initial live bytes changed')
        entries = list(self.store.iterdir())
        if len(entries) > 256:
            raise Blocked('bootstrap evidence limit')
        for p in entries:
            if p.name != 'repair.lock':
                self.initial_stage(p, old)

    def initialize(self, expected):
        """Admit a verified fresh installation without forcing a repair.
        Call from an independent coordinator, never a service holding a lease.
        The expected digest must come from an independently trusted manifest.
        """
        with lease(self.root, repair=True):
            with self.guard.lock():
                current = self.active()
                if current is None:
                    self._check_empty_history(expected)
                    journal.atomic(self.pointer, ('bootstrap:' + expected + '\n').encode('ascii'),
                                   prefix='.qa-bootstrap-')
                return self.bootstrap(expected)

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
                    # Only empty history or scratch specifically created before
                    # the first selector publication may bootstrap. Any intent,
                    # journal, snapshot or generic stage still fails closed.
                    self._check_empty_history(old)
                elif current.startswith('bootstrap:'):
                    if previous is not None:
                        raise Blocked('initial state has no predecessor')
                    self.bootstrap(old)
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
                if current is None:
                    # Persist initial admission state before any intent or
                    # snapshot. An unselected first attempt is then recoverable
                    # without treating an absent selector as authorization.
                    journal.atomic(self.pointer, ('bootstrap:' + old + '\n').encode('ascii'),
                                   prefix='.qa-bootstrap-')
                    hook('bootstrap')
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
    def service(self, op, expected, side='new', *, consumer=True):
        if type(consumer) is not bool:
            raise Blocked('explicit boolean consumer role required')
        tx = self.scoped(op)
        # Acquire lifetime gate BEFORE checking pointer; never check then release.
        def verify():
            with self.guard.lock():
                if self.active() != op:
                    raise Blocked('inactive operation')
                self.terminal(tx, expected, side)
            return True
        with lease(self.root, verify=verify, consumer=consumer):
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


class BootstrapQA(unittest.TestCase):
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
        self.old = manifest(measure(self.seq.guard.live))
        baseline(self.root, 'first')

    def crash(self, boundary):
        p = subprocess.run([sys.executable, __file__, 'first-child',
                            str(self.root), boundary], timeout=15)
        self.assertEqual(p.returncode, -signal.SIGKILL)

    def tearDown(self):
        self.assertEqual((self.root/'live'/journal.CURSOR).read_bytes(), b'125\n')

    def check_retry(self, boundary):
        self.crash(boundary)
        self.assertEqual(self.seq.active(), 'bootstrap:' + self.old)
        self.assertEqual(manifest(measure(self.seq.guard.live)), self.old)
        history = {p: p.read_bytes() for p in self.seq.store.rglob('*')
                   if p.is_file() and p.name not in ('active-id', 'repair.lock')}
        with self.seq.initial_service(self.old):
            with self.assertRaises(BlockingIOError):
                with self.seq.initial_service(self.old):
                    self.fail('duplicate initial consumer')
            with self.assertRaises(BlockingIOError):
                do_start(self.seq, B)
        with self.assertRaises(Blocked):
            self.seq.resume(A)
        if boundary != 'bootstrap':
            with self.assertRaises(Blocked):
                do_start(self.seq, A)
        with self.assertRaises(Blocked):
            with self.seq.initial_service('f'*64):
                self.fail('wrong initial digest')
        self.assertEqual(do_start(self.seq, B), 'restart_required')
        self.assertEqual({p: p.read_bytes() for p in history}, history)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('initial service after activation')
        with self.seq.service(B, self.seq.scoped(B).read_intent()['new']):
            pass

    def check_stage_retry(self, boundary, expected_bytes):
        self.crash(boundary)
        self.assertIsNone(self.seq.active())
        stages = list(self.seq.store.glob('.qa-bootstrap-*'))
        self.assertEqual(len(stages), 1)
        self.assertEqual(stages[0].read_bytes(), expected_bytes)
        self.assertEqual(manifest(measure(self.seq.guard.live)), self.old)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('missing initial selector admitted before retry')
        # old is supplied independently here, not reconstructed from scratch.
        new = manifest(measure(self.seq.guard.base, False))
        self.assertEqual(self.seq.start_next(B, self.old, new, lambda: True),
                         'restart_required')
        self.assertEqual(stages[0].read_bytes(), expected_bytes)
        with self.seq.service(B, new):
            pass

    def test_initial_stage_empty_after_sigkill(self):
        self.check_stage_retry('stage-empty', b'')

    def test_initial_stage_synced_after_sigkill(self):
        self.check_stage_retry('stage-synced', ('bootstrap:' + self.old + '\n').encode())

    def test_unrelated_stage_rejected(self):
        p = self.seq.store/'.qa-stage-foreign'
        p.touch(mode=0o600)
        with self.assertRaises(Blocked):
            do_start(self.seq, B)
        self.assertTrue(p.exists())

    def test_initial_stage_wrong_digest_rejected(self):
        p = self.seq.store/'.qa-bootstrap-foreign'
        p.write_bytes(('bootstrap:' + 'f'*64 + '\n').encode())
        p.chmod(0o600)
        with self.assertRaises(Blocked):
            do_start(self.seq, B)
        self.assertIsNone(self.seq.active())

    def test_initial_stage_symlink_rejected(self):
        p = self.seq.store/'.qa-bootstrap-foreign'
        p.symlink_to(self.root/'live'/journal.NAMES[0])
        with self.assertRaises(OSError):
            do_start(self.seq, B)
        self.assertTrue(p.is_symlink())

    def test_initial_stage_changed_live_rejected_with_external_digest(self):
        self.crash('stage-empty')
        (self.seq.guard.live/journal.NAMES[0]).write_bytes(b'unexpected')
        new = manifest(measure(self.seq.guard.base, False))
        with self.assertRaises(Blocked):
            self.seq.start_next(B, self.old, new, lambda: True)
        self.assertIsNone(self.seq.active())

    def test_initial_ordinary_service_does_not_take_leadership(self):
        self.crash('bootstrap')
        with self.seq.initial_service(self.old, consumer=False):
            with self.seq.initial_service(self.old):
                with self.assertRaises(BlockingIOError):
                    with self.seq.initial_service(self.old):
                        self.fail('duplicate initial Telegram consumer')
            # After Telegram exits, the other service still owns the gate.
            with self.assertRaises(BlockingIOError):
                do_start(self.seq, B)
        self.assertEqual(do_start(self.seq, B), 'restart_required')

    def test_terminal_ordinary_service_does_not_take_leadership(self):
        self.assertEqual(do_start(self.seq, A), 'restart_required')
        digest = self.seq.scoped(A).read_intent()['new']
        previous = (A, digest, 'new')
        baseline(self.root, 'second')
        with self.seq.service(A, digest, consumer=False):
            with self.seq.service(A, digest):
                with self.assertRaises(BlockingIOError):
                    with self.seq.service(A, digest):
                        self.fail('duplicate Telegram consumer')
            with self.seq.service(A, digest):
                pass  # Telegram can restart while the other service stays alive.
            with self.assertRaises(BlockingIOError):
                do_start(self.seq, B, previous)
        self.assertEqual(do_start(self.seq, B, previous), 'restart_required')

    def test_ordinary_service_never_bypasses_integrity(self):
        self.crash('active')
        with self.assertRaises(Blocked):
            with self.seq.service(A, self.old, 'old', consumer=False):
                self.fail('pending journal admitted')
        self.assertEqual(self.seq.resume(A), 'rolled_back_blocked')
        with self.assertRaises(Blocked):
            with self.seq.service(A, 'f'*64, 'old', consumer=False):
                self.fail('wrong digest admitted')
        with self.seq.service(A, self.old, 'old', consumer=False):
            pass
        self.assertEqual(do_start(self.seq, B, (A, self.old, 'old')), 'restart_required')
        with self.assertRaises(Blocked):
            with self.seq.service(A, self.old, 'old', consumer=False):
                self.fail('obsolete operation admitted')

    def test_role_requires_boolean(self):
        self.crash('bootstrap')
        for role in (None, 0, 'false'):
            with self.assertRaises(Blocked):
                with self.seq.initial_service(self.old, consumer=role):
                    self.fail('ambiguous role admitted')
        self.assertEqual(do_start(self.seq, B), 'restart_required')
        digest = self.seq.scoped(B).read_intent()['new']
        for role in (None, 0, 'false'):
            with self.assertRaises(Blocked):
                with self.seq.service(B, digest, consumer=role):
                    self.fail('ambiguous role admitted')

    def test_clean_install_admitted_without_repair(self):
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('uninitialized service admitted')
        self.assertTrue(self.seq.initialize(self.old))
        self.assertTrue(self.seq.initialize(self.old))
        self.assertEqual(self.seq.active(), 'bootstrap:' + self.old)
        self.assertFalse(any(self.seq.store.glob('*.journal.json')))
        with self.seq.initial_service(self.old, consumer=False):
            with self.seq.initial_service(self.old):
                with self.assertRaises(BlockingIOError):
                    self.seq.initialize(self.old)
        self.assertEqual(manifest(measure(self.seq.guard.live)), self.old)
        self.assertEqual(do_start(self.seq, B), 'restart_required')

    def test_initialize_rejects_bad_authority_without_pointer(self):
        with self.assertRaises(Blocked):
            self.seq.initialize('f'*64)
        self.assertIsNone(self.seq.active())
        self.assertEqual(manifest(measure(self.seq.guard.live)), self.old)

    def test_initialize_recovers_private_staging_without_repair(self):
        self.crash('stage-synced')
        stage = next(self.seq.store.glob('.qa-bootstrap-*'))
        saved = stage.read_bytes()
        self.assertTrue(self.seq.initialize(self.old))
        self.assertEqual(stage.read_bytes(), saved)
        self.assertFalse(any(self.seq.store.glob('*.intent.json')))
        with self.seq.initial_service(self.old):
            pass

    def test_initialize_rejects_lost_selector_and_terminal_history(self):
        self.crash('intent')
        self.seq.pointer.rename(self.root/'retained-pointer')
        with self.assertRaises(Blocked):
            self.seq.initialize(self.old)
        self.assertIsNone(self.seq.active())
        self.assertTrue(self.seq.scoped(A).intent_path().exists())

    def test_initialize_cannot_replace_active_transaction(self):
        self.assertEqual(do_start(self.seq, A), 'restart_required')
        digest = self.seq.scoped(A).read_intent()['new']
        with self.assertRaises(Blocked):
            self.seq.initialize(digest)
        self.assertEqual(self.seq.active(), A)
        with self.seq.service(A, digest):
            pass

    def test_initial_marker_interruption(self):
        self.check_retry('bootstrap')

    def test_initial_intent_interruption(self):
        self.check_retry('intent')

    def test_initial_pending_before_activation(self):
        self.check_retry('before-active')

    def test_initial_active_before_write(self):
        self.crash('active')
        self.assertEqual(self.seq.active(), A)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('old marker admitted')
        self.assertEqual(self.seq.resume(A), 'rolled_back_blocked')
        with self.seq.service(A, self.old, 'old'):
            pass
        self.assertEqual(do_start(self.seq, B, (A, self.old, 'old')), 'restart_required')

    def test_missing_selector_with_evidence_fails_closed(self):
        self.crash('intent')
        self.seq.pointer.rename(self.root/'retained-pointer')
        with self.assertRaises(Blocked):
            do_start(self.seq, B)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('orphan history admitted')

    def test_changed_live_fails_closed(self):
        self.crash('intent')
        (self.seq.guard.live/journal.NAMES[0]).write_bytes(b'unexpected')
        with self.assertRaises(Blocked):
            do_start(self.seq, B)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('modified live code admitted')

    def test_terminal_history_cannot_be_bootstrap(self):
        self.crash('active')
        self.assertEqual(self.seq.resume(A), 'rolled_back_blocked')
        # Even with matching initial bytes, terminal history proves activation.
        self.seq.pointer.rename(self.root/'retained-pointer')
        journal.atomic(self.seq.pointer, ('bootstrap:' + self.old + '\n').encode('ascii'))
        with self.assertRaises(Blocked):
            do_start(self.seq, B)
        with self.assertRaises(Blocked):
            with self.seq.initial_service(self.old):
                self.fail('terminal history admitted as initial')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'first-child':
        seq = Sequential(Path(sys.argv[2]))
        boundary = sys.argv[3]
        if boundary == 'stage-empty':
            chmod = os.fchmod
            def stop_after_chmod(fd, mode):
                chmod(fd, mode)
                os.kill(os.getpid(), signal.SIGKILL)
            with mock.patch.object(journal.os, 'fchmod', side_effect=stop_after_chmod):
                do_start(seq, A)
        elif boundary == 'stage-synced':
            replace = os.replace
            def stop_before_replace(src, dst):
                if Path(dst) == seq.pointer:
                    os.kill(os.getpid(), signal.SIGKILL)
                return replace(src, dst)
            with mock.patch.object(journal.os, 'replace', side_effect=stop_before_replace):
                do_start(seq, A)
        else:
            do_start(seq, A, boundary=boundary)
    elif len(sys.argv) == 5 and sys.argv[1] == 'child':
        do_start(Sequential(Path(sys.argv[2])), B,
                 (A, sys.argv[3], 'new'), sys.argv[4])
    else:
        unittest.main(verbosity=2)
