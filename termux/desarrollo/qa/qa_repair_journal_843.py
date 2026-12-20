"""P1 QA prototype: repair transaction on synthetic directories only.
Not integrated, no service management. Caller must quiesce readers and writers.
Run this file to execute isolated acceptance tests on Linux.
"""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
import uuid

NAMES = ('a.py', 'b.py')  # strictly synthetic; not a production allowlist
OLD = (b'old-a', b'old-b')
NEW = (b'new-a', b'new-b')
CURSOR = 'memoria_telegram_offset.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def syncdir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        mode = os.fstat(f.fileno()).st_mode
        if not stat.S_ISREG(mode):
            raise ValueError('not a regular file')
        data = f.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError('file exceeds QA bound')
        return data, stat.S_IMODE(mode)


def atomic(path, data, mode=0o600, *, prefix='.qa-stage-'):
    # Same directory: rename is atomic for one entry, not for the whole set.
    fd, name = tempfile.mkstemp(prefix=prefix, dir=path.parent)
    with os.fdopen(fd, 'wb') as f:
        os.fchmod(f.fileno(), mode)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(name, path)
    syncdir(path.parent)
    # Orphaned stages from an interruption are retained; no cleanup of data.


class Transaction:
    def __init__(self, root):
        self.root = Path(root)
        self.live, self.base, self.store = (self.root / p for p in ('live', 'base', 'copias'))
        for p in (self.root, self.live, self.base, self.store):
            if not stat.S_ISDIR(p.lstat().st_mode):
                raise ValueError('QA directories must be real directories')
        self.journal = self.store / 'active.json'

    @contextlib.contextmanager
    def lock(self):
        fd = os.open(self.store / 'repair.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def save(self, j):
        atomic(self.journal, json.dumps(j, sort_keys=True).encode())

    def read(self):
        try:
            data, _ = regular(self.journal)
        except FileNotFoundError:
            return None
        j = json.loads(data)
        if j.get('phase') not in ('pending', 'committed', 'rolled_back') or set(j['files']) != set(NAMES):
            raise ValueError('invalid journal')
        if uuid.UUID(j['id']).hex != j['id']:
            raise ValueError('invalid transaction id')
        return j

    def archive(self, j, side):
        folder = self.store / j['id'] / side
        if not stat.S_ISDIR(folder.lstat().st_mode) or not stat.S_ISDIR(folder.parent.lstat().st_mode):
            raise ValueError('invalid snapshot path')
        out = {}
        for n in NAMES:
            data, mode = regular(folder / n)
            rec = j['files'][n][side]
            if digest(data) != rec['sha'] or mode != rec['mode']:
                raise ValueError('snapshot not verified: ' + n)
            out[n] = (data, mode)
        return out

    def matches(self, n, rec):
        data, mode = regular(self.live / n)
        return digest(data) == rec['sha'] and mode == rec['mode']

    def validate_live(self, j):
        for n in NAMES:
            if not any(self.matches(n, j['files'][n][side]) for side in ('old', 'new')):
                raise ValueError('unexpected live content: ' + n)

    def recover_locked(self, hook=lambda _: None):
        j = self.read()
        if j is None:
            return 'absent'
        if j['phase'] in ('committed', 'rolled_back'):
            side = 'new' if j['phase'] == 'committed' else 'old'
            if not all(self.matches(n, j['files'][n][side]) for n in NAMES):
                raise ValueError('terminal state differs from journal')
            return j['phase']
        old = self.archive(j, 'old')  # check ALL copies before any write
        self.validate_live(j)
        for i, n in enumerate(NAMES):
            if not self.matches(n, j['files'][n]['old']):
                atomic(self.live / n, *old[n])
                hook('rollback-' + str(i))
        if not all(self.matches(n, j['files'][n]['old']) for n in NAMES):
            raise ValueError('rollback not verified')
        j['phase'] = 'rolled_back'
        self.save(j)
        return 'rolled_back'

    def recover(self, hook=lambda _: None):
        with self.lock():
            return self.recover_locked(hook)

    def apply(self, verify, hook=lambda _: None):
        with self.lock():
            self.recover_locked()
            j = {'id': uuid.uuid4().hex, 'phase': 'pending', 'files': {n: {} for n in NAMES}}
            folder = self.store / j['id']
            folder.mkdir(mode=0o700)
            syncdir(self.store)
            for side, source in [('old', self.live), ('new', self.base)]:
                target = folder / side
                target.mkdir(mode=0o700)
                syncdir(folder)
                for n in NAMES:
                    data, mode = regular(source / n)
                    atomic(target / n, data, mode)
                    j['files'][n][side] = {'sha': digest(data), 'mode': mode}
            self.archive(j, 'old')
            new = self.archive(j, 'new')
            if not all(self.matches(n, j['files'][n]['old']) for n in NAMES):
                raise ValueError('live changed before journal')
            self.save(j)  # persist intent BEFORE any replacement
            hook('journal')
            try:
                for i, n in enumerate(NAMES):
                    atomic(self.live / n, *new[n])
                    hook('apply-' + str(i))
                if not verify() or not all(self.matches(n, j['files'][n]['new']) for n in NAMES):
                    raise ValueError('verification failed')
            except Exception:
                return self.recover_locked(hook)
            j['phase'] = 'committed'
            self.save(j)
            hook('commit')
            return 'committed'


def child(root, boundary):
    tx = Transaction(root)
    def hook(phase):
        if phase == boundary:
            (tx.live / CURSOR).write_bytes(b'124\n')
            os.kill(os.getpid(), signal.SIGKILL)
    if boundary.startswith('recover:'):
        print(tx.recover(lambda p: hook('recover:' + p)))
    else:
        print(tx.apply(lambda: not boundary.startswith('rollback'), hook))


class QA(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for d in ('live', 'base', 'copias'):
            (self.root / d).mkdir()
        self.tx = Transaction(self.root)
        for n, a, b in zip(NAMES, OLD, NEW):
            (self.tx.live / n).write_bytes(a)
            (self.tx.base / n).write_bytes(b)
        (self.tx.live / CURSOR).write_bytes(b'123\n')

    def state(self):
        return tuple((self.tx.live / n).read_bytes() for n in NAMES)

    def kill(self, boundary):
        p = subprocess.run([sys.executable, __file__, '--child', str(self.root), boundary], capture_output=True, timeout=10)
        self.assertEqual(p.returncode, -signal.SIGKILL, p.stderr)

    def check_recovered(self, side, expected):
        for _ in range(2):
            p = subprocess.run([sys.executable, __file__, '--recover', str(self.root)], capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), side)
            self.assertEqual(self.state(), expected)
            self.assertEqual((self.tx.live / CURSOR).read_bytes(), b'124\n')
        j = self.tx.read()
        self.assertEqual(tuple(self.tx.archive(j, 'old')[n][0] for n in NAMES), OLD)

    def test_journal_boundary(self):
        self.kill('journal')
        self.check_recovered('rolled_back', OLD)

    def test_first_replace(self):
        self.kill('apply-0')
        self.assertEqual(self.state(), (NEW[0], OLD[1]))
        self.check_recovered('rolled_back', OLD)

    def test_second_replace_before_commit(self):
        self.kill('apply-1')
        self.check_recovered('rolled_back', OLD)

    def test_first_rollback(self):
        self.kill('rollback-0')
        self.check_recovered('rolled_back', OLD)

    def test_interrupted_recovery(self):
        self.kill('apply-1')
        self.kill('recover:rollback-0')
        self.check_recovered('rolled_back', OLD)

    def test_commit_boundary(self):
        self.kill('commit')
        self.check_recovered('committed', NEW)

    def test_snapshot_corruption_blocks_all_rollback(self):
        self.kill('apply-1')
        j = self.tx.read()
        (self.tx.store / j['id'] / 'old' / NAMES[1]).write_bytes(b'bad')
        with self.assertRaises(ValueError):
            self.tx.recover()
        self.assertEqual(self.state(), NEW)
        self.assertEqual(self.tx.read()['phase'], 'pending')

    def test_unexpected_content_not_overwritten(self):
        self.kill('apply-0')
        (self.tx.live / NAMES[1]).write_bytes(b'external')
        with self.assertRaises(ValueError):
            self.tx.recover()
        self.assertEqual(self.state(), (NEW[0], b'external'))

    def test_lock(self):
        with self.tx.lock():
            with self.assertRaises(BlockingIOError):
                self.tx.recover()

    def test_normal_and_verifier_failure(self):
        self.assertEqual(self.tx.apply(lambda: False), 'rolled_back')
        self.assertEqual(self.state(), OLD)
        self.assertEqual(self.tx.apply(lambda: True), 'committed')
        self.assertEqual(self.state(), NEW)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        child(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == '--recover':
        print(Transaction(sys.argv[2]).recover())
    else:
        unittest.main(verbosity=2)
