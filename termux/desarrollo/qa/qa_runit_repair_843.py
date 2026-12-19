"""P1 QA: real Linux runsv/sv, synthetic consumer with actual candidate lock.
No Termux services, Telegram network, or production data. Uses the previously
pinned coordinator fixture and actual candidate restoration methods.
"""
import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import time
import unittest

LAB = Path(sys.argv[1]).resolve()
assert (LAB / "source.b64").is_file() and (LAB / "candidate").is_dir()
sys.path.insert(0, str(LAB / "candidate"))
import automejora_luna

spec = importlib.util.spec_from_file_location("coordinator_qa", LAB / "qa" / "qa_integrate_repair_843.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.MODULE = automejora_luna

CONSUMER = """import os, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import telegram_luna
telegram_luna.LOCK_FILE = Path(sys.argv[2])
with telegram_luna.adquirir_bloqueo():
    while True:
        time.sleep(0.1)
"""

class RunitQA(base.CoordinatorQA):
    def setUp(self):
        super().setUp()
        self.runsv = shutil.which("runsv")
        self.sv = shutil.which("sv")
        self.assertIsNotNone(self.runsv, "real runsv required")
        self.assertIsNotNone(self.sv, "real sv required")
        self.service = self.root.parent / "service"
        self.service.mkdir(mode=0o700)
        (self.service / "down").touch()
        script = self.service / "run"
        cmd = [sys.executable, "-c", CONSUMER, str(LAB / "candidate"), str(self.lock)]
        script.write_text("#!/bin/sh\nexec " + shlex.join(cmd) + "\n")
        script.chmod(0o700)
        self.supervisor = subprocess.Popen([self.runsv, str(self.service)],
                                           start_new_session=True,
                                           stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL)
        self.addCleanup(self.stop_supervisor)
        self.wait_for(lambda: (self.service / "supervise" / "ok").exists(), "supervise fifo")
        self.sv_cmd("up")
        self.first = self.wait_for(self.consumer_pid, "consumer lock")
        self.inode = self.lock.stat().st_ino

    def wait_for(self, condition, label):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self.supervisor.poll() is not None:
                self.fail("runsv exited unexpectedly")
            result = condition()
            if result:
                return result
            time.sleep(0.05)
        self.fail("timeout: " + label)

    def sv_cmd(self, action):
        result = subprocess.run([self.sv, "-w", "5", action, str(self.service)],
                                timeout=8, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def consumer_pid(self):
        if not self.lock.exists() or self.probe() != 3:
            return 0
        try:
            return int(self.lock.read_text())
        except (ValueError, FileNotFoundError):
            return 0

    def stop_supervisor(self):
        # Only the test-specific process group; never a system service.
        try:
            if self.supervisor.poll() is None:
                subprocess.run([self.sv, "-w", "3", "shutdown", str(self.service)],
                               timeout=5, capture_output=True)
                self.supervisor.wait(timeout=5)
        except (subprocess.TimeoutExpired, OSError):
            pass
        finally:
            if self.supervisor.poll() is None:
                os.killpg(self.supervisor.pid, signal.SIGKILL)
                self.supervisor.wait(timeout=5)

    def test_running_then_explicit_down_and_up(self):
        self.assertFalse(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.file.read_text(), "x=1\n")
        self.assertFalse(self.obj.backups.exists())
        self.sv_cmd("stop")
        self.wait_for(lambda: self.probe() == 0, "lock released after stop")
        self.assertTrue(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.file.read_text(), "x=2\n")
        self.assertEqual(self.live_checks, [3])
        self.sv_cmd("up")
        self.wait_for(lambda: self.consumer_pid() not in (0, self.first), "new consumer")
        self.assertEqual(self.lock.stat().st_ino, self.inode)
        self.assertEqual(self.probe(), 3)
        self.assertFalse(self.obj._cuarentenar_codigo("luna.py")[0])
        print("QA_RUNIT_DOWN_RESTORE_UP_PASS", flush=True)

    def test_supervisor_restarts_after_sigkill(self):
        self.sv_cmd("kill")
        self.wait_for(lambda: self.consumer_pid() not in (0, self.first), "runit restart")
        self.assertEqual(self.lock.stat().st_ino, self.inode)
        self.assertFalse(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.file.read_text(), "x=1\n")
        self.assertFalse(self.obj.backups.exists())
        print("QA_RUNIT_CRASH_RESTART_PASS", flush=True)

    def test_start_while_repair_verifies_cannot_acquire(self):
        self.sv_cmd("stop")
        self.wait_for(lambda: self.probe() == 0, "lock released")
        checks = []
        def verify(path, con_pruebas=True):
            if path == self.root:
                self.assertEqual(self.probe(), 3)
                # 'up' requests a start, not an assurance of a healthy child.
                self.sv_cmd("up")
                # Allow at least one actual runsv start/retry cycle.
                end = time.monotonic() + 2.2
                while time.monotonic() < end:
                    self.assertEqual(self.probe(), 3)
                    self.assertEqual(self.lock.read_text(), str(self.first))
                    checks.append(True)
                    time.sleep(0.1)
            return True, "synthetic verification"
        self.obj.verificar_directorio = verify
        self.assertTrue(self.obj.restaurar_codigo()[0])
        self.assertTrue(checks)
        self.wait_for(lambda: self.consumer_pid() not in (0, self.first), "consumer after repair")
        self.assertEqual(self.lock.stat().st_ino, self.inode)
        self.assertEqual(self.file.read_text(), "x=2\n")
        print("QA_RUNIT_START_DURING_REPAIR_PASS", flush=True)

if __name__ == "__main__":
    names = ("test_running_then_explicit_down_and_up",
             "test_supervisor_restarts_after_sigkill",
             "test_start_while_repair_verifies_cannot_acquire")
    suite = unittest.TestSuite(RunitQA(n) for n in names)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
