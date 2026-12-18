"""P1 isolated QA: flock ownership across exec and child lifetimes.
No production paths, network, real Telegram, or service supervisor.
"""
import fcntl
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import unittest


def acquire(path, exclusive=False):
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        return fd
    except BaseException:
        os.close(fd)
        raise


def worker(path, fd, mode):
    try:
        info = os.fstat(fd)
        expected = os.stat(path)
        held = (info.st_dev, info.st_ino) == (expected.st_dev, expected.st_ino)
    except OSError:
        held = False
    if mode == 'probe':
        print('FD_OK' if held else 'FD_LOST', flush=True)
    elif mode in ('dependent', 'independent'):
        if not held:
            raise RuntimeError('service lost lease')
        # Only a child that uses repairable code inherits the lease.
        subprocess.Popen([sys.executable, __file__, 'worker', path, str(fd), 'probe'],
                         pass_fds=(fd,) if mode == 'dependent' else ())
        return  # the helper remains alive after the service exits
    else:
        raise ValueError(mode)
    sys.stdin.readline()


class QA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='p1-gate-exec-')
        self.addCleanup(tmp.cleanup)
        self.lock = Path(tmp.name) / 'gate.lock'
        self.lock.touch(mode=0o600)

    def start(self, mode, inherit=True):
        fd = acquire(self.lock)
        try:
            p = subprocess.Popen([sys.executable, __file__, 'worker', str(self.lock), str(fd), mode],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, start_new_session=True,
                                 pass_fds=(fd,) if inherit else ())
        finally:
            # Close our duplicate; LOCK_UN would release the child's lease too.
            os.close(fd)
        def cleanup():
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.communicate(timeout=5)
        self.addCleanup(cleanup)
        self.assertTrue(select.select([p.stdout], [], [], 5)[0], 'handshake timeout')
        return p, p.stdout.readline().strip()

    def free(self):
        fd = acquire(self.lock, exclusive=True)
        os.close(fd)

    def finish(self, p):
        p.communicate('quit\n', timeout=5)
        self.assertEqual(p.returncode, 0)

    def test_default_exec_loses_lock_diagnostic(self):
        p, msg = self.start('probe', inherit=False)
        self.assertEqual(msg, 'FD_LOST')
        self.free()  # reproduces exposure while child is alive
        self.finish(p)

    def test_final_process_holds_lock(self):
        p, msg = self.start('probe')
        self.assertEqual(msg, 'FD_OK')
        with self.assertRaises(BlockingIOError):
            self.free()
        self.finish(p)
        self.free()

    def test_two_services_hold_until_both_exit(self):
        a, am = self.start('probe')
        b, bm = self.start('probe')
        self.assertEqual((am, bm), ('FD_OK', 'FD_OK'))
        self.finish(a)
        with self.assertRaises(BlockingIOError):
            self.free()
        self.finish(b)
        self.free()

    def test_dependent_child_retains_after_parent_exit(self):
        p, msg = self.start('dependent')
        self.assertEqual(msg, 'FD_OK')
        self.assertEqual(p.wait(timeout=5), 0)
        with self.assertRaises(BlockingIOError):
            self.free()
        self.finish(p)
        self.free()

    def test_unrelated_child_does_not_retain_lock(self):
        p, msg = self.start('independent')
        self.assertEqual(msg, 'FD_LOST')
        self.assertEqual(p.wait(timeout=5), 0)
        self.free()  # unrelated helper still waiting on stdin
        self.finish(p)

    def test_sigkill_final_process_releases_lock(self):
        p, msg = self.start('probe')
        self.assertEqual(msg, 'FD_OK')
        p.kill()
        self.assertEqual(p.wait(timeout=5), -signal.SIGKILL)
        self.free()


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'worker':
        worker(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else:
        unittest.main(verbosity=2)
