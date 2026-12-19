"""Laboratory P1: a shared service-lifetime gate, exclusive repair lease.
Synthetic only. No Telegram, production paths, network or service changes.
This tests OS flock semantics, not the existing Termux startup integration.
"""
import contextlib
import fcntl
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import unittest


@contextlib.contextmanager
def _inode_lease(path, exclusive):
    # Provision once in a private directory; never unlink or replace while used.
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            raise ValueError('unsafe gate inode')
        fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        yield fd
    finally:
        os.close(fd)


@contextlib.contextmanager
def lease(root, *, repair=False, verify=None, consumer=False):
    if repair and (verify is not None or consumer):
        raise ValueError('verification and consumer admission are for service startup only')
    root = Path(root)
    # All actors take the repair gate first. Only the local Telegram consumer
    # also takes the separate exclusive inode; ordinary services may coexist.
    # The final consumer must retain both descriptors for its whole lifetime.
    with contextlib.ExitStack() as stack:
        fd = stack.enter_context(_inode_lease(root / 'gate.lock', repair))
        if consumer:
            stack.enter_context(_inode_lease(root / 'consumer.lock', True))
        if not repair:
            if verify is None:
                # Legacy marker for the original flock-only tests, not production.
                ready = (root / 'state').read_bytes() == b'verified\n'
            else:
                ready = verify()
            if ready is not True:
                raise ValueError('unreconciled fixture')
        yield fd

def child(root, mode):
    if mode == 'probe':
        with lease(root):
            pass  # Deliberately reproduce check-then-release before using code.
        print('CHECKED', flush=True)
        sys.stdin.readline()
        print((Path(root) / 'state').read_text().strip(), flush=True)
        return
    try:
        with lease(root, repair=mode == 'repair', consumer=mode == 'consumer'):
            print('HELD', flush=True)
            if sys.stdin.readline() == 'check\n':
                print((Path(root) / 'state').read_text().strip(), flush=True)
    except (OSError, ValueError):
        print('BLOCKED', flush=True)


class QA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='p1-gate-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lock = self.root / 'gate.lock'
        self.lock.touch(mode=0o600)
        (self.root / 'consumer.lock').touch(mode=0o600)
        self.state = self.root / 'state'
        self.state.write_bytes(b'verified\n')

    def start(self, mode, expected):
        p = subprocess.Popen([sys.executable, __file__, '--child', str(self.root), mode],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        def cleanup():
            if p.poll() is None:
                p.kill()
            p.communicate(timeout=5)
        self.addCleanup(cleanup)
        import select
        self.assertTrue(select.select([p.stdout], [], [], 5)[0], 'child handshake timeout')
        self.assertEqual(p.stdout.readline().strip(), expected)
        return p

    def finish(self, p, command='quit\n'):
        out, err = p.communicate(command, timeout=5)
        self.assertEqual(p.returncode, 0, err)
        return out.strip()

    def test_check_then_release_race_reproduced(self):
        p = self.start('probe', 'CHECKED')
        with lease(self.root, repair=True):
            self.state.write_bytes(b'mixed\n')
            self.assertEqual(self.finish(p, 'check\n'), 'mixed')

    def test_two_services_hold_lease_until_exit(self):
        a = self.start('service', 'HELD')
        b = self.start('service', 'HELD')
        with self.assertRaises(BlockingIOError):
            with lease(self.root, repair=True):
                self.fail('repair entered during services')
        self.finish(a)
        with self.assertRaises(BlockingIOError):
            with lease(self.root, repair=True):
                self.fail('repair entered during second service')
        self.assertEqual(self.finish(b, 'check\n'), 'verified')
        with lease(self.root, repair=True):
            self.state.write_bytes(b'verified\n')

    def test_exclusive_repair_prevents_both_startups(self):
        p = self.start('repair', 'HELD')
        for _ in range(2):
            blocked = self.start('service', 'BLOCKED')
            blocked.wait(timeout=5)
        self.finish(p)
        self.finish(self.start('service', 'HELD'))

    def test_sigkill_releases_service_lease(self):
        p = self.start('service', 'HELD')
        p.send_signal(signal.SIGKILL)
        self.assertEqual(p.wait(timeout=5), -signal.SIGKILL)
        with lease(self.root, repair=True):
            self.assertEqual(self.state.read_bytes(), b'verified\n')

    def test_dead_repair_with_pending_state_blocks_start(self):
        p = self.start('repair', 'HELD')
        self.state.write_bytes(b'pending\n')
        p.kill()
        p.wait(timeout=5)
        self.start('service', 'BLOCKED').wait(timeout=5)
        self.assertEqual(self.state.read_bytes(), b'pending\n')
        with lease(self.root, repair=True):
            self.state.write_bytes(b'verified\n')
        self.finish(self.start('service', 'HELD'))

    def test_lock_mode_and_link_rejected(self):
        self.lock.chmod(0o644)
        with self.assertRaises(ValueError):
            with lease(self.root):
                self.fail('insecure lock mode')
        self.lock.chmod(0o600)
        os.link(self.lock, self.root / 'alias')
        with self.assertRaises(ValueError):
            with lease(self.root, repair=True):
                self.fail('hardlinked lock')

    def test_missing_and_symlink_lock_fail_closed(self):
        self.lock.rename(self.root / 'old-lock')
        with self.assertRaises(FileNotFoundError):
            with lease(self.root):
                self.fail('missing lock')
        self.lock.symlink_to(self.root / 'old-lock')
        with self.assertRaises(OSError):
            with lease(self.root, repair=True):
                self.fail('symlink lock')


    def test_only_one_consumer_ordinary_services_allowed(self):
        a = self.start('consumer', 'HELD')
        b = self.start('service', 'HELD')
        self.finish(self.start('consumer', 'BLOCKED'))
        self.finish(a)
        self.finish(self.start('consumer', 'HELD'))
        self.finish(b)

    def test_consumer_kill_releases_leadership_not_other_services(self):
        a = self.start('consumer', 'HELD')
        b = self.start('service', 'HELD')
        self.finish(self.start('consumer', 'BLOCKED'))
        a.kill()
        self.assertEqual(a.wait(timeout=5), -signal.SIGKILL)
        self.finish(self.start('consumer', 'HELD'))
        with self.assertRaises(BlockingIOError):
            with lease(self.root, repair=True):
                self.fail('repair entered during ordinary service')
        self.finish(b)
        self.finish(self.start('repair', 'HELD'))

    def test_consumer_lock_missing_or_unsafe_fails_closed(self):
        lock = self.root / 'consumer.lock'
        lock.rename(self.root / 'retained-consumer-lock')
        self.finish(self.start('consumer', 'BLOCKED'))
        lock.symlink_to(self.root / 'retained-consumer-lock')
        self.finish(self.start('consumer', 'BLOCKED'))
        lock.unlink()  # synthetic link only
        (self.root / 'retained-consumer-lock').rename(lock)
        lock.chmod(0o644)
        self.finish(self.start('consumer', 'BLOCKED'))
        lock.chmod(0o600)
        os.link(lock, self.root / 'consumer-alias')
        self.finish(self.start('consumer', 'BLOCKED'))
        (self.root / 'consumer-alias').unlink()  # synthetic link only
        self.finish(self.start('consumer', 'HELD'))

    def test_repair_excludes_consumer_and_releases_gate_on_rejection(self):
        a = self.start('repair', 'HELD')
        self.finish(self.start('consumer', 'BLOCKED'))
        self.finish(a)
        self.finish(self.start('consumer', 'HELD'))
        self.finish(self.start('repair', 'HELD'))


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--child':
        child(sys.argv[2], sys.argv[3])
    else:
        unittest.main(verbosity=2)
