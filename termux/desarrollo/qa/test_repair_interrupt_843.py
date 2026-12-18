"""QA P1: SIGKILL en copia sintética de la reparación .43 + candidato 04bebf0.
Pruebas diagnósticas: PASS significa reproducción del defecto, no aceptación.
Uso: python test_repair_interrupt_843.py /ruta/aislada/luna_reparacion_segura.py
Sin red, servicios, datos reales ni cambios en el actualizador.
"""
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

EXPECTED = '245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1'
ANCHOR = '                shutil.copy2(destino,guardado)\n'
REPLACEMENT = '''                esperado=destino.read_bytes()
                shutil.copy2(destino,guardado)
                if guardado.read_bytes()!=esperado or destino.read_bytes()!=esperado:
                    raise OSError("copia previa no verificada")
                with guardado.open("rb") as f:os.fsync(f.fileno())
'''
NAMES = ('a.py', 'b.py')
OLD = (b'old-a', b'old-b')
NEW = (b'new-a', b'new-b')
CURSOR = 'memoria_telegram_offset.json'


def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError('fuente .43 incorrecta')
    src = raw.decode('utf-8')
    if src.count(ANCHOR) != 1:
        raise ValueError('ancla de candidato incorrecta')
    m = types.ModuleType('qa_reparacion')
    exec(compile(src.replace(ANCHOR, REPLACEMENT, 1), '<candidato-04bebf0>', 'exec'), m.__dict__)
    return m


def child(path, root, phase):
    m = load(path)
    root = Path(root)
    live, base, backups = (root/n for n in ('live', 'base', 'copias'))
    real_sync, real_replace = os.fsync, os.replace
    syncs = replacements = 0
    def stop():
        # Simula cursor más reciente de un consumidor ajeno a la reparación.
        (live/CURSOR).write_bytes(b'124\n')
        print('FRONTERA', phase, flush=True)
        os.kill(os.getpid(), signal.SIGKILL)
    def fsync(fd):
        nonlocal syncs
        real_sync(fd)
        syncs += 1
        if phase == 'snapshot' and syncs == 2:
            stop()
    def replace(src, dst):
        nonlocal replacements
        real_replace(src, dst)
        if Path(dst).parent == live and Path(dst).name in NAMES:
            replacements += 1
            if (phase, replacements) in (('apply', 1), ('rollback', 3)):
                stop()
    with patch.object(m.os, 'fsync', side_effect=fsync), patch.object(m.os, 'replace', side_effect=replace):
        ok, detail = m.aplicar_restauracion(live, base, NAMES, backups, lambda: (phase == 'normal', 'QA'))
    print(ok, detail, flush=True)


class CrashQA(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.live, self.base, self.backups = (self.root/n for n in ('live', 'base', 'copias'))
        for p in (self.live, self.base):
            p.mkdir()
        for n, a, b in zip(NAMES, OLD, NEW):
            (self.live/n).write_bytes(a)
            (self.base/n).write_bytes(b)
        (self.live/CURSOR).write_bytes(b'123\n')

    def state(self):
        return tuple((self.live/n).read_bytes() for n in NAMES)

    def launch(self, phase):
        p = subprocess.run([sys.executable, __file__, SOURCE, '--child', str(self.root), phase], capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, -signal.SIGKILL, p.stderr)
        self.assertIn('FRONTERA '+phase, p.stdout)
        self.assertEqual((self.live/CURSOR).read_bytes(), b'124\n')
        for n, a in zip(NAMES, OLD):
            self.assertEqual(next(self.backups.glob('*/original/'+n)).read_bytes(), a)

    def retry_failed(self):
        # Nueva carga en proceso distinto: no se comparte estado Python.
        for _ in range(2):
            p = subprocess.run([sys.executable, __file__, SOURCE, '--child', str(self.root), 'retry'], capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('reparación revertida', p.stdout)
            self.assertEqual((self.live/CURSOR).read_bytes(), b'124\n')

    def test_snapshot_boundary_old_and_repeatable(self):
        self.launch('snapshot')
        self.assertEqual(self.state(), OLD)
        self.retry_failed()
        self.assertEqual(self.state(), OLD)

    def test_apply_boundary_reproduces_mixed_state(self):
        self.launch('apply')
        self.assertEqual(self.state(), (NEW[0], OLD[1]))
        self.retry_failed()
        self.assertEqual(self.state(), (NEW[0], OLD[1]))
        # El reintento afirma revertir, pero conserva estado mixto.

    def test_rollback_boundary_reproduces_mixed_state(self):
        self.launch('rollback')
        self.assertEqual(self.state(), (NEW[0], OLD[1]))
        self.retry_failed()
        self.assertEqual(self.state(), (NEW[0], OLD[1]))

    def test_success_control(self):
        p = subprocess.run([sys.executable, __file__, SOURCE, '--child', str(self.root), 'normal'], capture_output=True, text=True, timeout=10)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(p.stdout.startswith('True '))
        self.assertEqual(self.state(), NEW)
        self.assertEqual((self.live/CURSOR).read_bytes(), b'123\n')


if __name__ == '__main__':
    SOURCE = str(Path(sys.argv[1]).resolve())
    if len(sys.argv) == 5 and sys.argv[2] == '--child':
        child(SOURCE, sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 2:
        del sys.argv[1]
        unittest.main(verbosity=2)
    else:
        raise SystemExit('uso: script fuente .43 aislada')
