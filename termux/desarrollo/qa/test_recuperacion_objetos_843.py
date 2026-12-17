"""QA .43: no ocultar una copia reciente inválida con una anterior válida.
Ejecutar con directorio fuente .43: python -I este_archivo.py /ruta/fuente-843
No toca datos reales. Candidato de texto, compatible con huellas si conserva ancla.
"""
import hashlib
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

BASE_SHA = '8e2a0d9c8444c079cd4a9e19c45ce4d40ff3db8c4a01b963cdbc53f258399495'
OLD = '''                if p.is_symlink() or not p.is_file():continue
                vistos.add(nombre)
'''
NEW = '''                # Solo una copia ausente permite buscar otra más antigua.
                # Una entrada presente pero insegura debe figurar como fallo.
                if not os.path.lexists(p):continue
                vistos.add(nombre)
'''

def candidate(source):
    if source.count(OLD) != 1:
        raise ValueError('ancla de auditoría no única')
    return source.replace(OLD, NEW, 1)


def load(source):
    module = types.ModuleType('recuperacion_objetos_qa')
    exec(compile(source, '<recuperacion_objetos_qa>', 'exec'), module.__dict__)
    return module


class QA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        base = self.root / '.luna_backups' / 'automejora'
        self.old = base / 'memoria-2026-12-16'
        self.new = base / 'memoria-2026-12-17'
        self.old.mkdir(parents=True)
        self.new.mkdir()
        self.name = 'recuerdos_luna.json'
        (self.root / self.name).write_text('{"valor":23}')
        (self.old / self.name).write_text('{"valor":17}')
        self.original = load(SOURCE)
        self.fixed = load(candidate(SOURCE))

    def compare_invalid(self):
        self.assertEqual(self.original.ensayar(self.root), (1, 0, 0))
        self.assertEqual(self.fixed.ensayar(self.root), (0, 1, 0))
        self.assertEqual((self.root / self.name).read_text(), '{"valor":23}')
        self.assertEqual((self.old / self.name).read_text(), '{"valor":17}')

    def test_enlace_reciente_no_se_sigue_ni_se_oculta(self):
        target = self.root / 'no_leer.json'
        target.write_text('{"privado":99}')
        p = self.new / self.name
        p.symlink_to(target)
        self.compare_invalid()
        self.assertTrue(p.is_symlink())
        self.assertEqual(target.read_text(), '{"privado":99}')

    def test_enlace_roto_no_se_confunde_con_ausencia(self):
        p = self.new / self.name
        p.symlink_to(self.root / 'inexistente')
        self.compare_invalid()
        self.assertTrue(p.is_symlink())

    def test_directorio_reciente_no_se_oculta(self):
        p = self.new / self.name
        p.mkdir()
        self.compare_invalid()
        self.assertTrue(p.is_dir())

    def test_fifo_no_bloquea_ni_se_oculta(self):
        p = self.new / self.name
        os.mkfifo(p)
        self.compare_invalid()
        self.assertTrue(p.is_fifo())

    def test_ausencia_real_conserva_fallback(self):
        self.assertEqual(self.original.ensayar(self.root), (1, 0, 0))
        self.assertEqual(self.fixed.ensayar(self.root), (1, 0, 0))

    def test_copia_reciente_valida_prevalece(self):
        (self.new / self.name).write_text('{"valor":21}')
        self.assertEqual(self.fixed.ensayar(self.root), (1, 0, 0))
        self.assertEqual((self.new / self.name).read_text(), '{"valor":21}')

    def test_ancla_ambigua_rechazada(self):
        with self.assertRaises(ValueError):
            candidate(SOURCE + OLD)


if __name__ == '__main__':
    root = Path(sys.argv.pop(1)).resolve()
    SOURCE = (root / 'luna_recuperacion_datos.py').read_text(encoding='utf-8')
    if hashlib.sha256(SOURCE.encode()).hexdigest() != BASE_SHA:
        raise SystemExit('base .43 no coincide')
    sys.path.insert(0, str(root))
    unittest.main(verbosity=2)
