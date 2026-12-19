"""P1 8.0.43 QA only: hold the existing Telegram inode through code restore.
Run against the complete, SHA-pinned repair module staged by the prior QA.
This does not install, stop services, or connect to Telegram. It does not
replace the pending journal/runit coordination or prove crash recovery.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager

REPAIR_SHA = 'e2e77d22744005df8ae111952da67fe1fb877385e1ea69cdca74b5b0b064b5ce'
# Existing automejora call; replace only when integrating the coordinated gate.
ORIGINAL_CALL = '''ok,detalle=aplicar_restauracion(self.root,self.baseline,nombres,self.backups,
                lambda:self.verificar_directorio(self.root,con_pruebas=True))'''
CANDIDATE_CALL = ORIGINAL_CALL.replace('aplicar_restauracion(', 'aplicar_restauracion_exclusiva(', 1)
CANDIDATE_HELPER = '''def aplicar_restauracion_exclusiva(raiz, baseline, nombres, backups, verificar):
    """Aplazar si el consumidor local sigue activo; no detenerlo aquí.
    Reutiliza el mismo inode y mantiene el descriptor hasta verificar o revertir.
    No sustituye la coordinación de otros servicios ni el diario de recuperación.
    """
    try:
        lease = abrir_lock_telegram(Path(raiz) / '.luna_telegram.lock', crear=True)
    except (OSError, ValueError):
        return False, 'restauración aplazada: bloqueo Telegram ocupado o inseguro'
    with lease:
        return aplicar_restauracion(raiz, baseline, nombres, backups, verificar)
'''

# Linux processes use the real kernel flock, no mocked locks or network.
HOLD = '''import fcntl, os, sys
fd=os.open(sys.argv[1], os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW, 0o600)
fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
print('locked', flush=True)
sys.stdin.read(1)
os.close(fd)
'''
PROBE = '''import fcntl, os, sys
fd=os.open(sys.argv[1], os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW, 0o600)
try:
    fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(3)
finally:
    os.close(fd)
'''

NS = {}
BASELINE = False

class QA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='luna-p1-guard-qa-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.live = self.root / 'live'; self.live.mkdir()
        self.base = self.root / 'base'; self.base.mkdir()
        self.backups = self.root / 'backups'
        self.lock = self.live / '.luna_telegram.lock'
        self.a = self.live / 'a.py'; self.a.write_text('old')
        (self.base / 'a.py').write_text('new')
        self.memory = self.live / 'memory.json'; self.memory.write_text('synthetic')
    def restore(self, verifier):
        fn = NS['aplicar_restauracion' if BASELINE else 'aplicar_restauracion_exclusiva']
        return fn(self.live, self.base, ['a.py'], self.backups, verifier)
    def probe(self):
        return subprocess.run([sys.executable, '-c', PROBE, str(self.lock)], timeout=3).returncode
    @contextmanager
    def holding(self):
        p = subprocess.Popen([sys.executable, '-c', HOLD, str(self.lock)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            # subprocess has a bounded lifetime even when its handshake fails
            import select
            self.assertTrue(select.select([p.stdout], [], [], 3)[0])
            self.assertEqual(p.stdout.readline().strip(), 'locked')
            yield
        finally:
            if p.poll() is None:
                p.stdin.close()
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired: p.kill(); p.wait(timeout=3)
            else: p.stdin.close()
            p.stdout.close()
    def test_active_consumer_no_write_no_verification(self):
        called = []
        with self.holding():
            ok, _ = self.restore(lambda: (called.append(True) or True, 'ok'))
            self.assertFalse(ok); self.assertEqual(self.a.read_text(), 'old')
            self.assertEqual(called, []); self.assertFalse(self.backups.exists())
    def test_hold_until_verification_finishes(self):
        self.lock.write_text('123'); self.lock.chmod(0o600)
        inode = self.lock.stat().st_ino
        seen = []
        def verify():
            seen.append(self.probe()); return True, 'ok'
        ok, _ = self.restore(verify)
        self.assertTrue(ok); self.assertEqual(seen, [3]); self.assertEqual(self.probe(), 0)
        self.assertEqual(self.lock.stat().st_ino, inode)
        self.assertEqual(self.lock.read_text(), '123')
        self.assertEqual(self.memory.read_text(), 'synthetic')
    def test_hold_during_failed_verification_then_release(self):
        seen = []
        def verify():
            seen.append(self.probe()); return False, 'deliberate failure'
        ok, _ = self.restore(verify)
        self.assertFalse(ok); self.assertEqual(self.a.read_text(), 'old')
        self.assertEqual(seen, [3]); self.assertEqual(self.probe(), 0)
        self.assertEqual(self.memory.read_text(), 'synthetic')
    def test_symlink_blocks_without_writes(self):
        target = self.root / 'target'; target.write_text('keep')
        self.lock.symlink_to(target)
        ok, _ = self.restore(lambda: (True, 'ok'))
        self.assertFalse(ok); self.assertEqual(self.a.read_text(), 'old')
        self.assertEqual(target.read_text(), 'keep'); self.assertTrue(self.lock.is_symlink())
        self.assertFalse(self.backups.exists())
    def test_hardlink_blocks_without_writes(self):
        target = self.root / 'target'; target.write_text('keep')
        os.link(target, self.lock)
        ok, _ = self.restore(lambda: (True, 'ok'))
        self.assertFalse(ok); self.assertEqual(self.a.read_text(), 'old')
        self.assertEqual(target.read_text(), 'keep'); self.assertFalse(self.backups.exists())
    def test_free_consumer_allows_restore_preserves_original(self):
        ok, _ = self.restore(lambda: (True, 'ok'))
        self.assertTrue(ok); self.assertEqual(self.a.read_text(), 'new')
        self.assertEqual(next(self.backups.glob('*/original/a.py')).read_text(), 'old')
        self.assertEqual(self.memory.read_text(), 'synthetic')
        self.assertEqual(self.probe(), 0)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repair', type=Path, required=True)
    p.add_argument('--baseline', action='store_true')
    a = p.parse_args(); BASELINE = a.baseline
    data = a.repair.read_bytes()
    if hashlib.sha256(data).hexdigest() != REPAIR_SHA:
        p.error('Expected exact full patched repair module SHA256')
    exec(compile(data, str(a.repair), 'exec'), NS)
    exec(compile(CANDIDATE_HELPER, '<qa candidate>', 'exec'), NS)
    unittest.main(argv=[__file__], verbosity=2)
