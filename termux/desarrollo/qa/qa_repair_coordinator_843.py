"""P1 lab only: bounded service stop, exclusive repair, verified restart.
No Termux paths, runit, network, or production data. Coordinator must be external.
"""
import fcntl
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


class Blocked(RuntimeError):
    pass


def coordinate(lock, services, repair, verify, timeout=1.0):
    """Adapters must honor the deadline and inhibit automatic restarts on down.
    Caller must not hold a shared lock. Failure leaves requested services down.
    Existing lock inode and protected parent are preconditions of this lab.
    """
    deadline = time.monotonic() + timeout
    active = [s for s in services if s.running()]
    for service in services:
        service.down()
    while any(s.running() for s in services):
        if time.monotonic() >= deadline:
            raise Blocked('service exit not verified')
        time.sleep(0.01)
    with lock.open('rb') as guard:
        while True:
            try:
                fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise Blocked('dependent process still holds lock')
                time.sleep(0.01)
        if any(s.running() for s in services):
            raise Blocked('unexpected service restart')
        repair()
        if not verify():
            raise Blocked('repair not verified')
    for service in active:
        service.up()


WORKER = '''import fcntl, sys, time
with open(sys.argv[1], 'rb') as f:
    fcntl.flock(f, fcntl.LOCK_SH)
    print('ready', flush=True)
    time.sleep(60)
'''


class Service:
    def __init__(self, lock, active=True, ignores_down=False, false_status=False):
        self.lock = lock
        self.proc = None
        self.ignores_down = ignores_down
        self.false_status = false_status
        self.starts = 0
        if active:
            self.up()

    def up(self):
        if self.proc is not None:
            assert self.proc.poll() is not None
            self.proc.wait(timeout=2)
            self.proc.stdout.close()
        self.proc = subprocess.Popen([sys.executable, '-c', WORKER, str(self.lock)],
                                     stdout=subprocess.PIPE, text=True)
        assert self.proc.stdout.readline().strip() == 'ready'
        self.starts += 1

    def running(self):
        return not self.false_status and self.proc is not None and self.proc.poll() is None

    def down(self):
        if not self.ignores_down and self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.wait(timeout=2)
            self.proc.stdout.close()


class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.lock = Path(self.tmp.name) / 'gate'
        self.lock.touch(mode=0o600)
        self.writes = []

    def svc(self, **kw):
        s = Service(self.lock, **kw)
        self.addCleanup(s.close)
        return s

    def run_repair(self, services, verified=True):
        coordinate(self.lock, services, lambda: self.writes.append('repair'),
                   lambda: verified, timeout=0.25)

    def test_both_services_stopped_and_restored(self):
        a, b = self.svc(), self.svc()
        self.run_repair([a, b])
        self.assertEqual(self.writes, ['repair'])
        self.assertEqual((a.starts, b.starts), (2, 2))
        self.assertTrue(a.running() and b.running())

    def test_last_service_refuses_stop(self):
        a, b = self.svc(), self.svc(ignores_down=True)
        with self.assertRaisesRegex(Blocked, 'exit not verified'):
            self.run_repair([a, b])
        self.assertEqual(self.writes, [])
        self.assertEqual((a.starts, b.starts), (1, 1))
        self.assertTrue(b.running())

    def test_false_down_status_caught_by_lock(self):
        a = self.svc(ignores_down=True, false_status=True)
        with self.assertRaisesRegex(Blocked, 'holds lock'):
            self.run_repair([a])
        self.assertEqual(self.writes, [])
        self.assertEqual(a.starts, 1)

    def test_untracked_dependent_process_blocks_write(self):
        a, child = self.svc(), self.svc()
        with self.assertRaisesRegex(Blocked, 'holds lock'):
            self.run_repair([a])
        self.assertEqual(self.writes, [])
        self.assertTrue(child.running())

    def test_failed_verification_never_restarts(self):
        a, b = self.svc(), self.svc()
        with self.assertRaisesRegex(Blocked, 'not verified'):
            self.run_repair([a, b], False)
        self.assertEqual(self.writes, ['repair'])
        self.assertFalse(a.running() or b.running())
        self.assertEqual((a.starts, b.starts), (1, 1))

    def test_repair_exception_leaves_services_down(self):
        a, b = self.svc(), self.svc()
        def fail():
            raise OSError("synthetic write failure")
        with self.assertRaisesRegex(OSError, "synthetic write failure"):
            coordinate(self.lock, [a, b], fail, lambda: True)
        self.assertFalse(a.running() or b.running())
        self.assertEqual((a.starts, b.starts), (1, 1))

    def test_previously_down_not_started(self):
        a, b = self.svc(), self.svc(active=False)
        self.run_repair([a, b])
        self.assertEqual((a.starts, b.starts), (2, 0))
        self.assertFalse(b.running())


if __name__ == '__main__':
    unittest.main()
