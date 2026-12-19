"""P1 lab: persistent service intent, not a production or runit adapter.
All files and services in tests are synthetic. Trusted private directory required.
"""
import contextlib
import fcntl
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from qa_service_gate_843 import lease


class Blocked(RuntimeError):
    pass


def atomic(path, value):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.intent-')
    with os.fdopen(fd, 'w') as stream:
        json.dump(value, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(name, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise Blocked('duplicate key')
        out[key] = value
    return out


def private_file(path, label):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise Blocked('unsafe ' + label) from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            raise Blocked('unsafe ' + label)
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def read_intent(path, services):
    with private_file(path, 'intent') as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise Blocked('oversized intent')
    try:
        doc = json.loads(raw, object_pairs_hook=pairs)
    except (ValueError, UnicodeError) as exc:
        raise Blocked('invalid intent') from exc
    if (type(doc) is not dict or set(doc) not in ({'phase', 'desired'}, {'phase', 'desired', 'attempts'})
            or type(doc.get('attempts', 0)) is not int
            or not 0 <= doc.get('attempts', 0) <= 3
            or doc['phase'] not in ('stopping', 'repairing', 'verified', 'done')
            or type(doc['desired']) is not dict or set(doc['desired']) != set(services)
            or any(type(v) is not bool for v in doc['desired'].values())):
        raise Blocked('invalid intent schema')
    return doc


def coordinate(root, services, repair, verify, stopped, hook=lambda _: None):
    """One operation per journal. External, bounded adapters are preconditions.
    Services must use the shared gate; repair callbacks must not reacquire it.
    Ambiguous writes require the separate strict recovery journal; no automatic replay.
    """
    path = root / 'intent.json'
    with private_file(root / 'coordinator.lock', 'coordinator lock') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Blocked('coordinator busy') from exc
        if os.path.lexists(path):
            doc = read_intent(path, services)
        else:
            desired = {key: svc.desired() for key, svc in services.items()}
            if any(type(v) is not bool for v in desired.values()):
                raise Blocked('unknown desired state')
            doc = {'phase': 'stopping', 'desired': desired}
            atomic(path, doc)
        if doc['phase'] == 'done':
            if verify() is not True:
                raise Blocked('completed baseline changed')
            for key, svc in services.items():
                wanted = doc['desired'][key]
                if svc.desired() is not wanted or svc.healthy(wanted) is not True:
                    raise Blocked('completed service changed: ' + key)
            return
        if doc['phase'] == 'repairing':
            raise Blocked('ambiguous repair; strict recovery required')
        # Reserve a pass before any service action, including across crashes.
        if doc.get('attempts', 0) >= 3:
            raise Blocked('retry budget exhausted; inspect journal')
        doc['attempts'] = doc.get('attempts', 0) + 1
        atomic(path, doc)
        if doc['phase'] == 'stopping':
            for key, svc in services.items():
                svc.down()
                hook('down:' + key)
            with contextlib.ExitStack() as stack:
                try:
                    stack.enter_context(lease(root, repair=True))
                except (OSError, ValueError) as exc:
                    raise Blocked('repair gate unavailable') from exc
                if stopped() is not True:
                    raise Blocked('stop not verified')
                doc['phase'] = 'repairing'
                atomic(path, doc)
                repair()
                if verify() is not True:
                    raise Blocked('repair not verified')
                doc['phase'] = 'verified'
                atomic(path, doc)
                hook('verified')
        if verify() is not True:
            raise Blocked('baseline no longer verified')
        for key, svc in services.items():
            wanted = doc['desired'][key]
            if svc.desired() is wanted and svc.healthy(wanted) is True:
                continue
            if wanted:
                svc.up()
            else:
                svc.down()
            hook('restart:' + key)
            if svc.desired() is not doc['desired'][key] or svc.healthy(doc['desired'][key]) is not True:
                raise Blocked('restart not verified: ' + key)
        # Recheck the whole group after the last restart, not just each service in turn.
        for key, svc in services.items():
            if svc.desired() is not doc['desired'][key] or svc.healthy(doc['desired'][key]) is not True:
                raise Blocked('final health not verified: ' + key)
        doc['phase'] = 'done'
        atomic(path, doc)


class Synthetic:
    def __init__(self, path):
        self.path = path

    def state(self):
        return json.loads(self.path.read_text())

    def desired(self):
        return self.state()['desired']

    def healthy(self, wanted):
        return self.state()['running'] is wanted

    def down(self):
        data = self.state()
        data.update(desired=False, running=False)
        atomic(self.path, data)

    def up(self):
        data = self.state()
        data.update(desired=True, running=not data['fail'])
        atomic(self.path, data)


def exercise(root, crash=None):
    services = {key: Synthetic(root / (key + '.json')) for key in ('a', 'b')}
    def repair():
        path = root / 'writes'
        atomic(path, json.loads(path.read_text()) + 1)
    def hook(point):
        if point == crash:
            os.kill(os.getpid(), signal.SIGKILL)
    coordinate(root, services, repair, lambda: (root / 'valid').exists(),
               lambda: all(s.healthy(False) for s in services.values()), hook)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'coordinator.lock').touch(mode=0o600)
        (self.root / 'gate.lock').touch(mode=0o600)
        (self.root / 'state').write_bytes(b'verified\n')
        (self.root / 'valid').touch()
        atomic(self.root / 'writes', 0)
        self.state('a', True, False)  # enabled, temporarily between processes
        self.state('b', False, False)  # explicitly disabled

    def state(self, name, desired, running, fail=False):
        atomic(self.root / (name + '.json'), dict(desired=desired, running=running, fail=fail))

    def run_crash(self, point):
        proc = subprocess.run([sys.executable, __file__, 'crash', str(self.root), point], timeout=5)
        self.assertEqual(proc.returncode, -signal.SIGKILL)

    def writes(self):
        return json.loads((self.root / 'writes').read_text())

    def test_between_processes_not_disabled(self):
        exercise(self.root)
        self.assertTrue(Synthetic(self.root / 'a.json').healthy(True))
        self.assertFalse(Synthetic(self.root / 'b.json').desired())
        self.assertEqual(self.writes(), 1)

    def test_kill_after_first_down(self):
        self.run_crash('down:a')
        self.assertEqual(self.writes(), 0)
        exercise(self.root)
        self.assertTrue(Synthetic(self.root / 'a.json').healthy(True))
        self.assertFalse(Synthetic(self.root / 'b.json').desired())
        self.assertEqual(self.writes(), 1)

    def test_kill_after_verified(self):
        self.run_crash('verified')
        exercise(self.root)
        self.assertEqual(self.writes(), 1)

    def test_failed_second_restart_does_not_repeat_repair(self):
        self.state('b', True, True, True)
        with self.assertRaisesRegex(Blocked, 'restart not verified: b'):
            exercise(self.root)
        self.assertEqual(self.writes(), 1)
        self.state('b', True, False)
        exercise(self.root)
        self.assertEqual(self.writes(), 1)
        self.assertTrue(Synthetic(self.root / 'b.json').healthy(True))

    def test_unknown_policy_no_writes(self):
        self.state('a', None, False)
        with self.assertRaisesRegex(Blocked, 'unknown desired state'):
            exercise(self.root)
        self.assertEqual(self.writes(), 0)
        self.assertFalse((self.root / 'intent.json').exists())

    def test_ambiguous_repair_not_replayed(self):
        (self.root / 'valid').unlink()
        with self.assertRaisesRegex(Blocked, 'repair not verified'):
            exercise(self.root)
        with self.assertRaisesRegex(Blocked, 'ambiguous repair'):
            exercise(self.root)
        self.assertEqual(self.writes(), 1)
        self.assertFalse(Synthetic(self.root / 'a.json').desired())

    def test_exclusive_coordinator(self):
        with (self.root / 'coordinator.lock').open('rb') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaisesRegex(Blocked, 'coordinator busy'):
                exercise(self.root)
        self.assertEqual(self.writes(), 0)

    def custom(self, verify=lambda: True, stopped=None, configure=lambda _: None):
        services = {key: Synthetic(self.root / (key + '.json')) for key in ('a', 'b')}
        configure(services)
        def repair():
            atomic(self.root / 'writes', self.writes() + 1)
        coordinate(self.root, services, repair, verify,
                   stopped if stopped is not None else
                   lambda: all(s.healthy(False) is True for s in services.values()))

    def phase(self):
        return json.loads((self.root / 'intent.json').read_text())['phase']

    def test_truthy_stop_failure_does_not_authorize_write(self):
        with self.assertRaisesRegex(Blocked, 'stop not verified'):
            self.custom(stopped=lambda: {'ok': False})
        self.assertEqual(self.writes(), 0)
        self.assertEqual(self.phase(), 'stopping')

    def test_truthy_repair_failure_does_not_authorize_restart(self):
        with self.assertRaisesRegex(Blocked, 'repair not verified'):
            self.custom(verify=lambda: (False, 'invalid baseline'))
        self.assertEqual(self.writes(), 1)
        self.assertEqual(self.phase(), 'repairing')
        self.assertFalse(Synthetic(self.root / 'a.json').desired())

    def test_truthy_health_failure_is_not_done(self):
        def configure(services):
            original = services['a'].healthy
            services['a'].healthy = lambda wanted: {'ok': False} if wanted else original(wanted)
        with self.assertRaisesRegex(Blocked, 'restart not verified: a'):
            self.custom(configure=configure)
        self.assertEqual(self.phase(), 'verified')
        self.assertEqual(self.writes(), 1)

    def test_first_service_fails_during_second_restart(self):
        self.state('b', True, True)
        def configure(services):
            original = services['b'].up
            def second_up():
                original()
                self.state('a', True, False)
            services['b'].up = second_up
        with self.assertRaisesRegex(Blocked, 'final health not verified: a'):
            self.custom(configure=configure)
        self.assertEqual(self.phase(), 'verified')
        self.assertEqual(self.writes(), 1)
        self.custom()
        self.assertEqual(self.phase(), 'done')
        self.assertEqual(self.writes(), 1)

    def test_done_is_not_permanent_health_evidence(self):
        self.custom()
        self.state('a', True, False)
        with self.assertRaisesRegex(Blocked, 'completed service changed'):
            self.custom()
        self.assertFalse(Synthetic(self.root / 'a.json').healthy(True))
        self.assertEqual(self.writes(), 1)

    def test_completed_baseline_rechecked(self):
        self.custom()
        with self.assertRaisesRegex(Blocked, 'completed baseline changed'):
            self.custom(verify=lambda: False)
        self.assertEqual(self.writes(), 1)

    def test_retry_skips_healthy_service(self):
        self.state('b', True, True, True)
        with self.assertRaisesRegex(Blocked, 'restart not verified: b'):
            self.custom()
        self.state('b', True, False)
        def configure(services):
            services['a'].up = lambda: self.fail('duplicate service start')
        self.custom(configure=configure)
        self.assertEqual(self.phase(), 'done')
        self.assertEqual(self.writes(), 1)

    def test_stop_budget(self):
        for _ in range(3):
            with self.assertRaisesRegex(Blocked, 'stop not verified'):
                self.custom(stopped=lambda: False)
        with self.assertRaisesRegex(Blocked, 'budget exhausted'):
            self.custom()
        self.assertEqual(self.writes(), 0)

    def test_restart_budget(self):
        self.state('a', True, False, fail=True)
        for _ in range(3):
            with self.assertRaises(Blocked):
                self.custom()
        with self.assertRaisesRegex(Blocked, 'budget exhausted'):
            self.custom()
        self.assertEqual(self.writes(), 1)

    def test_intent_symlink_is_not_trusted(self):
        target = self.root / 'other.json'
        atomic(target, {'phase': 'stopping', 'desired': {'a': True, 'b': True}})
        link = self.root / 'intent.json'
        link.symlink_to(target)
        with self.assertRaisesRegex(Blocked, 'unsafe intent'):
            self.custom()
        self.assertTrue(link.is_symlink())
        self.assertEqual(self.writes(), 0)

    def test_dangling_intent_is_not_replaced(self):
        link = self.root / 'intent.json'
        link.symlink_to(self.root / 'absent')
        with self.assertRaisesRegex(Blocked, 'unsafe intent'):
            self.custom()
        self.assertTrue(link.is_symlink())
        self.assertEqual(self.writes(), 0)

    def test_intent_metadata_rejected(self):
        path = self.root / 'intent.json'
        atomic(path, {'phase': 'stopping', 'desired': {'a': True, 'b': True}})
        path.chmod(0o644)
        with self.assertRaisesRegex(Blocked, 'unsafe intent'):
            self.custom()
        path.chmod(0o600)
        os.link(path, self.root / 'alias')
        with self.assertRaisesRegex(Blocked, 'unsafe intent'):
            self.custom()
        self.assertEqual(self.writes(), 0)

    def test_intent_fifo_fails_without_waiting(self):
        os.mkfifo(self.root / 'intent.json', 0o600)
        proc = subprocess.run([sys.executable, __file__, 'crash', str(self.root), 'never'],
                              capture_output=True, timeout=2)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(b'unsafe intent', proc.stderr)
        self.assertEqual(self.writes(), 0)

    def test_unsafe_coordinator_lock_rejected(self):
        path = self.root / 'coordinator.lock'
        path.chmod(0o644)
        with self.assertRaisesRegex(Blocked, 'unsafe coordinator lock'):
            self.custom()
        path.chmod(0o600)
        target = self.root / 'other.lock'
        path.rename(target)
        path.symlink_to(target)
        with self.assertRaisesRegex(Blocked, 'unsafe coordinator lock'):
            self.custom()
        self.assertEqual(self.writes(), 0)

    def test_corrupt_intent_no_writes(self):
        (self.root / 'intent.json').write_text('{"phase":"verified","phase":"done"}')
        (self.root / 'intent.json').chmod(0o600)
        with self.assertRaisesRegex(Blocked, 'duplicate key'):
            exercise(self.root)
        self.assertEqual(self.writes(), 0)


    def gate_probe(self):
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name('qa_service_gate_843.py')),
                               '--child', str(self.root), 'service'], input='quit\n',
                              capture_output=True, text=True, timeout=5, check=True)
        return proc.stdout.strip()

    def test_live_consumer_blocks_repair_even_if_stop_claims_success(self):
        import select
        proc = subprocess.Popen([sys.executable, str(Path(__file__).with_name('qa_service_gate_843.py')),
                                 '--child', str(self.root), 'service'], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertTrue(select.select([proc.stdout], [], [], 5)[0])
            self.assertEqual(proc.stdout.readline().strip(), 'HELD')
            with self.assertRaisesRegex(Blocked, 'repair gate unavailable'):
                self.custom(stopped=lambda: True)
            self.assertEqual(self.writes(), 0)
            self.assertEqual(self.phase(), 'stopping')
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.communicate(timeout=5)
        self.custom()
        self.assertEqual(self.writes(), 1)

    def test_gate_spans_stop_check_write_verification_and_durable_phase(self):
        services = {key: Synthetic(self.root / (key + '.json')) for key in ('a', 'b')}
        def stopped():
            self.assertEqual(self.gate_probe(), 'BLOCKED')
            return True
        def repair():
            self.assertEqual(self.gate_probe(), 'BLOCKED')
            atomic(self.root / 'writes', self.writes() + 1)
        def verify():
            if self.phase() == 'repairing':
                self.assertEqual(self.gate_probe(), 'BLOCKED')
            return True
        def hook(point):
            if point == 'verified':
                self.assertEqual(self.phase(), 'verified')
                self.assertEqual(self.gate_probe(), 'BLOCKED')
            if point == 'restart:a':
                self.assertEqual(self.gate_probe(), 'HELD')
        coordinate(self.root, services, repair, verify, stopped, hook)
        self.assertEqual(self.phase(), 'done')
        self.assertEqual(self.writes(), 1)

    def test_missing_gate_fails_closed(self):
        (self.root / 'gate.lock').rename(self.root / 'old-gate.lock')
        with self.assertRaisesRegex(Blocked, 'repair gate unavailable'):
            self.custom()
        self.assertEqual(self.writes(), 0)
        self.assertEqual(self.phase(), 'stopping')

    def test_verified_crash_releases_gate_without_replay(self):
        self.run_crash('verified')
        self.assertEqual(self.phase(), 'verified')
        self.assertEqual(self.gate_probe(), 'HELD')
        self.custom()
        self.assertEqual(self.writes(), 1)
        self.assertEqual(self.phase(), 'done')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'crash':
        exercise(Path(sys.argv[2]), sys.argv[3])
    else:
        unittest.main()
