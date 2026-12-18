"""QA aislada .43: verificar la copia ANTES de reparar. No modifica producción.
Uso: python test_snapshot_repair_843.py /ruta/aislada/luna_reparacion_segura.py
Sólo acepta los bytes fijados de la fuente reproducible .43.
"""
import hashlib
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

EXPECTED = '245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1'
ANCHOR = '                shutil.copy2(destino,guardado)\n'
REPLACEMENT = '''                esperado=destino.read_bytes()
                shutil.copy2(destino,guardado)
                if guardado.read_bytes()!=esperado or destino.read_bytes()!=esperado:
                    raise OSError("copia previa no verificada")
                with guardado.open("rb") as f:os.fsync(f.fileno())
'''


def candidato(source):
    if source.count(ANCHOR) != 1:
        raise ValueError('ancla de reparacion distinta o duplicada')
    return source.replace(ANCHOR, REPLACEMENT, 1)


def module(source):
    m = types.ModuleType('reparacion_qa')
    exec(compile(source, '<fuente-843-aislada>', 'exec'), m.__dict__)
    return m


class SnapshotQA(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.live, self.base, self.backups = [self.root / n for n in ('live', 'base', 'copias')]
        for p in (self.live, self.base):
            p.mkdir()
        for n in ('a.py', 'b.py'):
            (self.live/n).write_bytes(b'original-'+n.encode())
            (self.base/n).write_bytes(b'baseline-'+n.encode())
        self.orig = module(SOURCE)
        self.fixed = module(candidato(SOURCE))
        self.copy = self.orig.shutil.copy2

    def corrupt(self, name):
        def copy(src, dst, *a, **k):
            result = self.copy(src, dst, *a, **k)
            if Path(dst).parent.name == 'original' and Path(dst).name == name:
                Path(dst).write_bytes(b'copia danada')
            return result
        return copy

    def run_repair(self, m, verify, names=('a.py', 'b.py')):
        return m.aplicar_restauracion(self.live, self.base, names, self.backups, verify)

    def test_original_false_rollback(self):
        with patch.object(self.orig.shutil, 'copy2', side_effect=self.corrupt('a.py')):
            ok, detail = self.run_repair(self.orig, lambda: (False, 'fallo'))
        self.assertFalse(ok)
        self.assertIn('revertida', detail)
        self.assertEqual((self.live/'a.py').read_bytes(), b'copia danada')

    def test_candidate_bad_first_snapshot(self):
        check = Mock(return_value=(True, 'ok'))
        with patch.object(self.fixed.shutil, 'copy2', side_effect=self.corrupt('a.py')):
            ok, _ = self.run_repair(self.fixed, check)
        self.assertFalse(ok)
        check.assert_not_called()
        self.assertEqual((self.live/'a.py').read_bytes(), b'original-a.py')
        self.assertEqual((self.live/'b.py').read_bytes(), b'original-b.py')

    def test_candidate_bad_second_snapshot(self):
        check = Mock(return_value=(True, 'ok'))
        with patch.object(self.fixed.shutil, 'copy2', side_effect=self.corrupt('b.py')):
            ok, _ = self.run_repair(self.fixed, check)
        self.assertFalse(ok)
        check.assert_not_called()
        self.assertEqual((self.live/'a.py').read_bytes(), b'original-a.py')
        self.assertEqual((self.live/'b.py').read_bytes(), b'original-b.py')

    def test_candidate_success_preserves_snapshots(self):
        ok, _ = self.run_repair(self.fixed, lambda: (True, 'ok'))
        self.assertTrue(ok)
        for n in ('a.py', 'b.py'):
            self.assertEqual((self.live/n).read_bytes(), (self.base/n).read_bytes())
            self.assertEqual(next(self.backups.glob('*/original/'+n)).read_bytes(), b'original-'+n.encode())

    def test_candidate_verifier_failure_restores_original(self):
        ok, _ = self.run_repair(self.fixed, lambda: (False, 'fallo'))
        self.assertFalse(ok)
        for n in ('a.py', 'b.py'):
            self.assertEqual((self.live/n).read_bytes(), b'original-'+n.encode())

    def test_fsync_failure_blocks_repair(self):
        check = Mock(return_value=(True, 'ok'))
        with patch.object(self.fixed.os, 'fsync', side_effect=OSError('fallo fsync')):
            ok, _ = self.run_repair(self.fixed, check)
        self.assertFalse(ok)
        check.assert_not_called()
        self.assertEqual((self.live/'a.py').read_bytes(), b'original-a.py')

    def test_anchor_rejects_mismatch(self):
        for bad in (SOURCE.replace(ANCHOR, ''), SOURCE+ANCHOR):
            with self.assertRaises(ValueError):
                candidato(bad)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Indicar solamente la fuente .43 aislada y verificada')
    raw = Path(sys.argv.pop()).read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise SystemExit('SHA256 de modulo no coincide')
    SOURCE = raw.decode('utf-8')
    unittest.main(verbosity=2)
