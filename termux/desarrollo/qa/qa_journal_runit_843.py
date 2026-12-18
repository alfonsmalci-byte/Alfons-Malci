"""Synthetic only: supervise the pinned strict repair prototype using real runit."""
import json, pathlib, os, shlex, signal, subprocess, sys, tempfile, time
from qa_journal_integrated_843 import StrictTransaction
import qa_repair_journal_843 as journal
P = pathlib.Path
SELF = P(__file__).resolve()

def consumer(root):
    sys.addaudithook(lambda event, args: (_ for _ in ()).throw(RuntimeError("network disabled")) if event.startswith("socket.") else None)
    root = P(root)
    tx = StrictTransaction(root)
    def mark(name, value):
        with (root / name).open("a") as out:
            out.write(value + "\n")
    try:
        # Keep the transaction lock through the startup check and this bounded fixture batch.
        with tx.lock():
            phase = tx.recover_locked()
            if phase != "rolled_back" or tx.read()["phase"] != phase:
                raise ValueError("fixture requires verified rollback")
            if tuple((tx.live / n).read_bytes() for n in journal.NAMES) != journal.OLD:
                raise ValueError("mixed fixture state")
            mark("health", "verified rollback")
            path = tx.live / journal.CURSOR
            cursor = int(path.read_text())
            for event in (124, 125):
                if event > cursor:
                    mark("events", str(event))
                    journal.atomic(path, f"{event}\n".encode())
                    cursor = event
            mark("done", "ok")
    except (OSError, ValueError):
        mark("blocked", "no start")

def wait_for(predicate):
    until = time.monotonic() + 8
    while time.monotonic() < until:
        if predicate():
            return
        time.sleep(0.07)
    raise AssertionError("supervised condition timed out")

def run_test(bins):
    with tempfile.TemporaryDirectory(prefix="luna-p1-fixture-") as d:
        r = P(d)
        for directory in ("live", "base", "copias", "service"):
            (r / directory).mkdir()
        tx = StrictTransaction(r)
        for n, x, y in zip(journal.NAMES, journal.OLD, journal.NEW):
            journal.atomic(tx.live / n, x)
            journal.atomic(tx.base / n, y)
        journal.atomic(tx.live / journal.CURSOR, b"123\n")
        killed = subprocess.run([sys.executable, str(SELF.with_name("qa_journal_integrated_843.py")), "--child", str(r), "apply-0"], timeout=8)
        assert killed.returncode == -signal.SIGKILL
        pending = tx.journal.read_bytes()
        assert tx.read()["phase"] == "pending"
        assert tuple((tx.live / n).read_bytes() for n in journal.NAMES) == (journal.NEW[0], journal.OLD[1])
        assert (tx.live / journal.CURSOR).read_bytes() == b"124\n"
        s = r / "service"
        (s / "down").touch()
        (s / "run").write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, str(SELF), "--consume", str(r)]) + "\n")
        (s / "run").chmod(0o700)
        def sv(cmd, check=True):
            return subprocess.run([str(bins / "sv"), "-w", "4", cmd, str(s)], text=True, capture_output=True, timeout=6, check=check)
        def lines(n):
            return (r / n).read_text().splitlines() if (r / n).exists() else []
        with (r / "supervisor.log").open("w") as log:
            supervisor = subprocess.Popen([str(bins / "runsv"), str(s)], stdout=log, stderr=log)
            try:
                wait_for(lambda: sv("status", False).stdout.startswith("down:"))
                assert not lines("health") and not lines("events")
                with tx.lock():
                    sv("once")
                    wait_for(lambda: lines("blocked") == ["no start"])
                    wait_for(lambda: sv("status", False).stdout.startswith("down:"))
                    assert not lines("health") and not lines("events")
                    assert tx.journal.read_bytes() == pending
                invalid = pending.replace(b'"phase": "pending"', b'"phase": "pending", "phase": "committed"')
                assert invalid != pending
                journal.atomic(tx.journal, invalid)
                sv("once")
                wait_for(lambda: len(lines("blocked")) == 2)
                wait_for(lambda: sv("status", False).stdout.startswith("down:"))
                assert not lines("health") and not lines("events")
                assert tx.journal.read_bytes() == invalid
                assert (tx.live / journal.CURSOR).read_bytes() == b"124\n"
                assert tuple((tx.live / n).read_bytes() for n in journal.NAMES) == (journal.NEW[0], journal.OLD[1])
                journal.atomic(tx.journal, pending)
                for attempt in (1, 2):
                    sv("once")
                    wait_for(lambda: len(lines("done")) == attempt)
                    wait_for(lambda: sv("status", False).stdout.startswith("down:"))
                    assert tx.read()["phase"] == "rolled_back"
                    assert tuple((tx.live / n).read_bytes() for n in journal.NAMES) == journal.OLD
                    assert lines("events") == ["125"] and (tx.live / journal.CURSOR).read_bytes() == b"125\n"
                assert lines("blocked") == ["no start", "no start"]
                assert lines("health") == ["verified rollback", "verified rollback"]
            finally:
                sv("exit", False)
                try:
                    supervisor.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    supervisor.terminate()
                    supervisor.wait(timeout=4)
                    raise
        print("PASS real runsv: lock and malformed journal block health and consume; restore verifies both files before processing; 124 skipped, 125 once across restart; shutdown clean")

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--consume":
        consumer(sys.argv[2])
    else:
        run_test(P(sys.argv[1]).resolve())
