"""Synthetic P1 only: shared admission cases under direct processes or real runit.
The direct mode does not test runit. No Telegram API, real data or production paths.
"""
import pathlib, os, shlex, signal, subprocess, sys, tempfile, time
from qa_bound_disk_843 import BoundDisk, measure, exercise
from qa_operation_binding_843 import Blocked, manifest
from qa_service_gate_843 import lease
import qa_repair_journal_843 as journal
P = pathlib.Path
SELF = P(__file__).resolve()
OP = 'a' * 32


def consumer(root, operation, expected, side, hold=False):
    sys.addaudithook(lambda event, args: (_ for _ in ()).throw(RuntimeError('network disabled')) if event.startswith('socket.') else None)
    root = P(root)
    tx = BoundDisk(root)
    def mark(name, value):
        with (root / name).open('a') as out:
            out.write(value + '\n')
    try:
        with tx.service_lease(operation, expected, side=side, consumer=True):
            # Admission is read-only for repair metadata. Never recover here.
            mark('health', side)
            if hold:
                mark('held', 'yes')
                wait_for(lambda: (root / 'release').exists())
            path = tx.live / journal.CURSOR
            cursor = int(path.read_text())
            for event in (124, 125):
                if event > cursor:
                    mark('events', str(event))
                    journal.atomic(path, f'{event}\n'.encode())
                    cursor = event
            mark('done', 'ok')
    except (OSError, ValueError, Blocked):
        mark('blocked', 'no start')


def wait_for(predicate):
    until = time.monotonic() + 8
    while time.monotonic() < until:
        if predicate():
            return
        time.sleep(0.05)
    raise AssertionError('condition timed out')


def lines(root, name):
    path = root / name
    return path.read_text().splitlines() if path.exists() else []


def fixture(root, boundary):
    for directory in ('live', 'base', 'copias', 'service'):
        (root / directory).mkdir()
    (root / 'gate.lock').touch(mode=0o600)
    (root / 'consumer.lock').touch(mode=0o600)
    (root / 'state').write_bytes(b'verified\n')  # stale legacy marker
    tx = BoundDisk(root)
    for n, x, y in zip(journal.NAMES, journal.OLD, journal.NEW):
        journal.atomic(tx.live / n, x)
        journal.atomic(tx.base / n, y)
    journal.atomic(tx.live / journal.CURSOR, b'124\n')
    old, new = manifest(measure(tx.live)), manifest(measure(tx.base))
    killed = subprocess.run([sys.executable, str(SELF), '--crash', str(root), boundary], timeout=8)
    assert killed.returncode == -signal.SIGKILL
    return tx, old, new


class Direct:
    def __init__(self, root):
        self.root, self.process = root, None
    def __enter__(self):
        return self
    def start(self, args):
        assert self.process is None
        self.process = subprocess.Popen(args)
    def finish(self):
        assert self.process.wait(timeout=10) == 0
        self.process = None
    def __exit__(self, *exc):
        if self.process is not None:
            self.process.kill()
            self.process.wait(timeout=5)


class Runit:
    def __init__(self, root, bins):
        self.root, self.bins = root, bins
        self.service = root / 'service'
    def sv(self, command, check=True):
        return subprocess.run([str(self.bins / 'sv'), '-w', '4', command, str(self.service)], text=True, capture_output=True, timeout=6, check=check)
    def down(self):
        return self.sv('status', False).stdout.startswith('down:')
    def __enter__(self):
        (self.service / 'down').touch()
        self.log = (self.root / 'supervisor.log').open('w')
        try:
            self.supervisor = subprocess.Popen([str(self.bins / 'runsv'), str(self.service)], stdout=self.log, stderr=self.log)
        except BaseException:
            self.log.close()
            raise
        try:
            wait_for(self.down)
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self
    def start(self, args):
        assert self.down() and (self.service / 'down').is_file()
        run = self.service / 'run'
        journal.atomic(run, ('#!/bin/sh\nexec ' + shlex.join(args) + '\n').encode(), 0o700)
        self.sv('once')
    def finish(self):
        wait_for(self.down)
        assert (self.service / 'down').is_file()
    def __exit__(self, *exc):
        try:
            self.sv('exit', False)
        finally:
            try:
                self.supervisor.wait(timeout=6)
            except subprocess.TimeoutExpired:
                self.supervisor.terminate()
                try:
                    self.supervisor.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    self.supervisor.kill()
                    self.supervisor.wait(timeout=4)
                raise
            finally:
                self.log.close()


def scenarios(root, tx, old, new, driver, boundary):
    def live():
        return tuple((tx.live / n).read_bytes() for n in journal.NAMES)
    def start(expected, side, operation=OP, hold=False):
        driver.start([sys.executable, str(SELF), '--consume', str(root), operation, expected, side, 'hold' if hold else 'batch'])
    def rejected(expected, side, operation=OP):
        before = (live(), tx.journal.read_bytes(), (tx.live / journal.CURSOR).read_bytes(), lines(root, 'health'), lines(root, 'events'))
        count = len(lines(root, 'blocked'))
        start(expected, side, operation)
        wait_for(lambda: len(lines(root, 'blocked')) == count + 1)
        driver.finish()
        assert before == (live(), tx.journal.read_bytes(), (tx.live / journal.CURSOR).read_bytes(), lines(root, 'health'), lines(root, 'events'))
    assert not lines(root, 'health') and not lines(root, 'events')
    if boundary == 'replace-0':
        assert tx.read()['phase'] == 'pending' and live() == (journal.NEW[0], journal.OLD[1])
        rejected(old, 'old')
        rejected(new, 'new')
        print('PASS pending: consumer does not recover or use mixed files')
        pending = tx.journal.read_bytes()
        invalid = pending.replace(b'"phase": "pending"', b'"phase": "pending", "phase": "committed"')
        assert pending != invalid
        journal.atomic(tx.journal, invalid)
        rejected(old, 'old')
        journal.atomic(tx.journal, pending)
        print('PASS malformed: no journal, code or cursor modification by consumer')
        with lease(root, repair=True):
            rejected(old, 'old')
            assert tx.resume(OP) == 'rolled_back_blocked'
        assert tx.read()['phase'] == 'rolled_back' and live() == journal.OLD
        rejected(new, 'new')
        side, expected = 'old', old
    else:
        assert tx.read()['phase'] == 'committed' and live() == journal.NEW
        rejected(old, 'old')
        side, expected = 'new', new
    rejected(expected, side, 'b' * 32)
    rejected('f' * 64, side)
    with lease(root, repair=True):
        rejected(expected, side)
    print('PASS policy and active exclusive gate: stale operation, wrong digest and wrong side rejected')
    raw = tx.journal.read_bytes()
    start(expected, side, hold=True)
    wait_for(lambda: lines(root, 'held') == ['yes'])
    # A second launch can bypass the supervisor. Admission must still be unique.
    before = (live(), tx.journal.read_bytes(), (tx.live / journal.CURSOR).read_bytes(),
              lines(root, 'health'), lines(root, 'held'), lines(root, 'events'), lines(root, 'done'))
    count = len(lines(root, 'blocked'))
    contender = subprocess.run([sys.executable, str(SELF), '--consume', str(root),
                                OP, expected, side, 'batch'], timeout=5)
    assert contender.returncode == 0
    assert len(lines(root, 'blocked')) == count + 1, 'second consumer admitted while first holds leadership'
    assert before == (live(), tx.journal.read_bytes(), (tx.live / journal.CURSOR).read_bytes(),
                      lines(root, 'health'), lines(root, 'held'), lines(root, 'events'), lines(root, 'done'))
    print('PASS unique local consumer: second valid launch rejected without effects')
    try:
        with lease(root, repair=True):
            raise AssertionError('repair admitted while final consumer is alive')
    except BlockingIOError:
        pass
    assert not lines(root, 'events') and (tx.live / journal.CURSOR).read_bytes() == b'124\n'
    (root / 'release').touch()
    wait_for(lambda: lines(root, 'done') == ['ok'])
    driver.finish()
    with lease(root, repair=True):
        assert tx.journal.read_bytes() == raw
    print('PASS gate held by real consumer until process exits')
    start(expected, side)
    wait_for(lambda: lines(root, 'done') == ['ok', 'ok'])
    driver.finish()
    assert lines(root, 'health') == [side, side]
    assert lines(root, 'events') == ['125'] and (tx.live / journal.CURSOR).read_bytes() == b'125\n'
    assert tx.journal.read_bytes() == raw
    assert live() == (journal.OLD if side == 'old' else journal.NEW)
    print('PASS clean restart: cursor 124 skipped, 125 consumed once, journal unchanged')


def run_test(bins=None):
    for boundary in ('replace-0', 'committed'):
        with tempfile.TemporaryDirectory(prefix='luna-p1-fixture-') as d:
            root = P(d)
            tx, old, new = fixture(root, boundary)
            with (Direct(root) if bins is None else Runit(root, bins)) as driver:
                scenarios(root, tx, old, new, driver, boundary)
    print('PASS direct subprocess QA (not runit)' if bins is None else 'PASS real runsv QA; synthetic data only')


if __name__ == '__main__':
    if len(sys.argv) == 8 and sys.argv[1] == '--consume':
        raise SystemExit('unexpected consumer arguments')
    elif len(sys.argv) == 7 and sys.argv[1] == '--consume':
        consumer(*sys.argv[2:6], hold=sys.argv[6] == 'hold')
    elif len(sys.argv) == 4 and sys.argv[1] == '--crash':
        with lease(sys.argv[2], repair=True):
            exercise(P(sys.argv[2]), sys.argv[3])
    elif sys.argv[1:] == ['--direct']:
        run_test()
    elif len(sys.argv) == 2:
        run_test(P(sys.argv[1]).resolve())
    else:
        raise SystemExit('usage: qa_journal_runit_843.py --direct | /path/to/runit/bin')
