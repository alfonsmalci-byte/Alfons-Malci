"""P1 QA: join the strict disk journal and operation binding under one lock.
One operation per synthetic sandbox; caller must quiesce all services.
No production paths, service changes, network or automatic replay.
"""
import contextlib
import json
import os
import re
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import qa_repair_journal_843 as journal
from qa_journal_integrated_843 import StrictTransaction
from qa_journal_schema_843 import unique
from qa_operation_binding_843 import Blocked, manifest, reconcile
from qa_service_gate_843 import lease


def measure(folder):
    out = {}
    for name in journal.NAMES:
        data, mode = journal.regular(folder / name)
        out[name] = dict(sha=journal.digest(data), mode=mode)
    return out


class BoundDisk(StrictTransaction):
    def intent_path(self):
        return self.store / 'bound-intent.json'

    def read_intent(self):
        fd = os.open(self.intent_path(), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o600 or st.st_nlink != 1:
                raise Blocked('unsafe intent')
            raw = f.read(4097)
        if len(raw) > 4096:
            raise Blocked('oversized intent')
        doc = json.loads(raw, object_pairs_hook=unique)
        if (type(doc) is not dict or set(doc) != {'id', 'phase', 'old', 'new'}
                or doc['phase'] != 'repairing'
                or any(type(doc[k]) is not str or not re.fullmatch('[0-9a-f]{'+str(n)+'}', doc[k])
                       for k, n in [('id', 32), ('old', 64), ('new', 64)])):
            raise Blocked('invalid intent')
        return doc

    def start(self, requested, old, new, verify, hook=lambda _: None):
        if type(requested) is not str or not re.fullmatch('[0-9a-f]{32}', requested):
            raise Blocked('invalid operation ID')
        with self.lock():
            if os.path.lexists(self.intent_path()) or self.read() is not None:
                raise Blocked('existing operation; reconcile, never replay')
            if manifest(measure(self.live)) != old or manifest(measure(self.base)) != new:
                raise Blocked('baseline changed before preparation')
            intent = dict(id=requested, phase='repairing', old=old, new=new)
            journal.atomic(self.intent_path(), json.dumps(intent, sort_keys=True).encode())
            hook('intent')
            j = dict(id=requested, phase='pending', files={n: {} for n in journal.NAMES})
            folder = self.store / requested
            folder.mkdir(mode=0o700)
            journal.syncdir(self.store)
            for side, source in [('old', self.live), ('new', self.base)]:
                target = folder / side
                target.mkdir(mode=0o700)
                journal.syncdir(folder)
                for name in journal.NAMES:
                    data, mode = journal.regular(source / name)
                    journal.atomic(target / name, data, mode)
                    j['files'][name][side] = dict(sha=journal.digest(data), mode=mode)
                if manifest({n: j['files'][n][side] for n in journal.NAMES}) != intent[side]:
                    raise Blocked('snapshot baseline changed')
            self.archive(j, 'old')
            payload = self.archive(j, 'new')
            if manifest(measure(self.live)) != old:
                raise Blocked('live changed before journal')
            self.save(j)
            hook('pending')
            try:
                for i, name in enumerate(journal.NAMES):
                    journal.atomic(self.live / name, *payload[name])
                    hook('replace-' + str(i))
                if verify() is not True or manifest(measure(self.live)) != new:
                    raise Blocked('verification failed')
            except Exception:
                self.recover_locked()
                return 'rolled_back_blocked'
            j['phase'] = 'committed'
            self.save(j)
            hook('committed')
            return 'restart_required'

    def resume(self, requested):
        with self.lock():
            return reconcile(self.read_intent(), requested, self.read, self.recover_locked,
                             lambda: measure(self.live), lambda: False)


    @contextlib.contextmanager
    def service_lease(self, requested, expected, *, side='new', consumer=False):
        """Fixture admission only. Caller supplies independently approved ID,
        manifest and side; old-side admission is an explicit rollback policy.
        The shared gate stays held for the caller's entire service lifetime.
        A local Telegram consumer also holds its separate exclusive lease.
        Never repair, write the journal, or trust the legacy marker here.
        """
        if side not in ('old', 'new') or type(expected) is not str or not re.fullmatch('[0-9a-f]{64}', expected):
            raise Blocked('invalid startup authorization')

        def no_recovery():
            raise Blocked('pending repair requires exclusive coordinator')

        def verify():
            with self.lock():
                intent = self.read_intent()
                if intent[side] != expected:
                    raise Blocked('startup baseline not authorized')
                result = reconcile(intent, requested, self.read, no_recovery,
                                   lambda: measure(self.live), lambda: False)
                allowed = 'restart_required' if side == 'new' else 'rolled_back_blocked'
                if result != allowed:
                    raise Blocked('terminal phase not authorized')
                self.archive(self.read(), side)
                return True

        with lease(self.root, verify=verify, consumer=consumer) as fd:
            yield fd


def exercise(root, boundary):
    tx = BoundDisk(root)
    def hook(point):
        if point == boundary:
            os.kill(os.getpid(), signal.SIGKILL)
    return tx.start('a'*32, manifest(measure(tx.live)), manifest(measure(tx.base)), lambda: True, hook)


class QA(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for name in ('live', 'base', 'copias'):
            (self.root / name).mkdir()
        self.tx = BoundDisk(self.root)
        for name, old, new in zip(journal.NAMES, journal.OLD, journal.NEW):
            (self.tx.live / name).write_bytes(old)
            (self.tx.base / name).write_bytes(new)
        (self.tx.live / journal.CURSOR).write_bytes(b'125\n')

    def state(self):
        self.assertEqual((self.tx.live / journal.CURSOR).read_bytes(), b'125\n')
        return tuple((self.tx.live / n).read_bytes() for n in journal.NAMES)

    def crash(self, boundary):
        p = subprocess.run([sys.executable, __file__, 'child', str(self.root), boundary], timeout=10)
        self.assertEqual(p.returncode, -signal.SIGKILL)

    def test_intent_without_journal_blocks(self):
        self.crash('intent')
        with self.assertRaisesRegex(Blocked, 'missing or stale'):
            self.tx.resume('a'*32)
        with self.assertRaisesRegex(Blocked, 'never replay'):
            exercise(self.root, '')
        self.assertEqual(self.state(), journal.OLD)

    def test_pending_before_write(self):
        self.crash('pending')
        self.assertEqual(self.tx.read()['id'], self.tx.read_intent()['id'])
        self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        self.assertEqual(self.state(), journal.OLD)

    def test_partial_write_recovered_once(self):
        self.crash('replace-0')
        self.assertEqual(self.state(), (journal.NEW[0], journal.OLD[1]))
        for _ in range(2):
            self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
            self.assertEqual(self.state(), journal.OLD)

    def test_commit_not_replayed(self):
        self.crash('committed')
        self.assertEqual(self.tx.resume('a'*32), 'restart_required')
        with self.assertRaises(Blocked):
            exercise(self.root, '')
        self.assertEqual(self.state(), journal.NEW)

    def test_wrong_operation_does_not_restore(self):
        self.crash('replace-0')
        before = self.state()
        with self.assertRaisesRegex(Blocked, 'stale intent'):
            self.tx.resume('b'*32)
        self.assertEqual(self.state(), before)

    def test_corrupted_snapshot_blocks(self):
        self.crash('replace-0')
        (self.tx.store / ('a'*32) / 'old' / 'b.py').write_bytes(b'bad')
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'snapshot not verified'):
            self.tx.resume('a'*32)
        self.assertEqual(self.state(), before)

    def test_changed_authorized_base_blocks_before_intent(self):
        old, new = manifest(measure(self.tx.live)), manifest(measure(self.tx.base))
        (self.tx.base / 'a.py').write_bytes(b'changed')
        with self.assertRaisesRegex(Blocked, 'baseline changed'):
            self.tx.start('a'*32, old, new, lambda: True)
        self.assertFalse(self.tx.intent_path().exists())
        self.assertEqual(self.state(), journal.OLD)

    def test_non_boolean_verifier_cannot_commit(self):
        for result in (1, "failed", (False, "offline"), {"ok": False}):
            with self.subTest(result=result), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                for name in ('live', 'base', 'copias'):
                    (root / name).mkdir()
                tx = BoundDisk(root)
                for name, old, new in zip(journal.NAMES, journal.OLD, journal.NEW):
                    (tx.live / name).write_bytes(old)
                    (tx.base / name).write_bytes(new)
                self.assertEqual(tx.start('a'*32, manifest(measure(tx.live)),
                                          manifest(measure(tx.base)), lambda: result),
                                 'rolled_back_blocked')
                self.assertEqual(tx.resume('a'*32), 'rolled_back_blocked')
                self.assertEqual(tuple((tx.live / n).read_bytes() for n in journal.NAMES), journal.OLD)

    def setup_gate(self):
        (self.root / 'gate.lock').touch(mode=0o600)
        # A stale positive marker must not authorize service startup.
        (self.root / 'state').write_bytes(b'verified\n')
        return manifest(measure(self.tx.live)), manifest(measure(self.tx.base))

    def test_pending_never_admits_or_repairs_from_service(self):
        old, new = self.setup_gate()
        self.crash('replace-0')
        before, raw = self.state(), self.tx.journal.read_bytes()
        for side, expected in (('old', old), ('new', new)):
            with self.assertRaisesRegex(Blocked, 'exclusive coordinator'):
                with self.tx.service_lease('a'*32, expected, side=side):
                    self.fail('mixed code admitted')
        self.assertEqual(self.state(), before)
        self.assertEqual(self.tx.journal.read_bytes(), raw)

    def test_committed_admission_keeps_writer_gate_for_use(self):
        old, new = self.setup_gate()
        self.crash('committed')
        raw = self.tx.journal.read_bytes()
        with self.tx.service_lease('a'*32, new):
            with self.tx.service_lease('a'*32, new):
                with self.assertRaises(BlockingIOError):
                    with lease(self.root, repair=True):
                        self.fail('writer admitted')
            with self.assertRaises(BlockingIOError):
                with lease(self.root, repair=True):
                    self.fail('writer admitted after one exit')
            self.assertEqual(self.state(), journal.NEW)
        with lease(self.root, repair=True):
            self.assertEqual(self.tx.journal.read_bytes(), raw)

    def test_startup_rejects_stale_id_wrong_baseline_and_wrong_side(self):
        old, new = self.setup_gate()
        self.crash('committed')
        for op, digest, side in (('b'*32, new, 'new'), ('a'*32, 'f'*64, 'new'), ('a'*32, old, 'old')):
            with self.assertRaises(Blocked):
                with self.tx.service_lease(op, digest, side=side):
                    self.fail('unauthorized startup')
        self.assertEqual(self.state(), journal.NEW)

    def test_rollback_requires_explicit_old_policy(self):
        old, new = self.setup_gate()
        self.crash('replace-0')
        with lease(self.root, repair=True):
            self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        raw = self.tx.journal.read_bytes()
        with self.assertRaises(Blocked):
            with self.tx.service_lease('a'*32, new):
                self.fail('rollback implicitly admitted')
        with self.tx.service_lease('a'*32, old, side='old'):
            self.assertEqual(self.state(), journal.OLD)
        self.assertEqual(self.tx.journal.read_bytes(), raw)

    def test_committed_startup_rejects_live_and_snapshot_tampering(self):
        old, new = self.setup_gate()
        self.crash('committed')
        raw = self.tx.journal.read_bytes()
        (self.tx.live / 'b.py').write_bytes(b'tampered')
        with self.assertRaises(Blocked):
            with self.tx.service_lease('a'*32, new):
                self.fail('tampered live admitted')
        (self.tx.live / 'b.py').write_bytes(journal.NEW[1])
        (self.tx.store / ('a'*32) / 'new' / 'b.py').write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            with self.tx.service_lease('a'*32, new):
                self.fail('tampered snapshot admitted')
        self.assertEqual(self.state(), journal.NEW)
        self.assertEqual(self.tx.journal.read_bytes(), raw)

    def test_missing_journal_and_busy_locks_block(self):
        old, new = self.setup_gate()
        self.crash('intent')
        with self.assertRaises(Blocked):
            with self.tx.service_lease('a'*32, new):
                self.fail('missing journal admitted')
        with lease(self.root, repair=True):
            with self.assertRaises(BlockingIOError):
                with self.tx.service_lease('a'*32, new):
                    self.fail('exclusive writer active')
        with self.tx.lock():
            with self.assertRaises(BlockingIOError):
                with self.tx.service_lease('a'*32, new):
                    self.fail('transaction active')
        self.assertFalse(self.tx.journal.exists())
        self.assertEqual(self.state(), journal.OLD)

    def test_failed_verifier_not_success(self):
        self.assertEqual(self.tx.start('a'*32, manifest(measure(self.tx.live)), manifest(measure(self.tx.base)), lambda: False), 'rolled_back_blocked')
        self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        self.assertEqual(self.state(), journal.OLD)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'child':
        exercise(Path(sys.argv[2]), sys.argv[3])
    else:
        unittest.main(verbosity=2)
