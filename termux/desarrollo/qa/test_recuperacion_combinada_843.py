"""QA conjunta de los dos candidatos previos, sin despliegue.
Uso: python -I test_recuperacion_combinada_843.py /ruta/luna_recuperacion_datos.py
Los archivos test_recuperacion_huella_843.py y test_recuperacion_objetos_843.py
son los candidatos publicados previamente y deben estar junto a este archivo.
Se utiliza el resolvedor aislado de la primera QA, no el de producción.
"""
import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


def modulo(nombre):
    p = Path(__file__).with_name(nombre + '.py')
    spec = importlib.util.spec_from_file_location(nombre, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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
        self.active = self.root / self.name
        self.active.write_text('{"valor":17}')
        self.fixed = H.load(O.candidate(H.candidate(SOURCE)))
        self.fixed.guardar_diario(self.root, self.old)
        self.active.write_text('{"valor":23}')
        self.assertEqual(self.fixed.ensayar(self.root), (1, 0, 0))

    def test_reciente_invalida_no_se_oculta_con_anterior_sellada(self):
        (self.new / self.name).symlink_to(self.active)
        self.assertEqual(self.fixed.ensayar(self.root), (0, 1, 0))
        self.assertTrue((self.new / self.name).is_symlink())
        self.assertEqual(self.active.read_text(), '{"valor":23}')

    def test_reciente_sin_sello_no_se_certifica_por_anterior(self):
        (self.new / self.name).write_text('{"valor":21}')
        self.assertEqual(self.fixed.ensayar(self.root), (0, 0, 1))
        self.fixed.guardar_diario(self.root, self.new)
        self.assertFalse((self.new / (self.name + '.sha256')).exists())
        self.assertEqual(self.fixed.ensayar(self.root), (0, 0, 1))

    def test_reciente_sellada_alterada_no_se_oculta(self):
        self.fixed.guardar_diario(self.root, self.new)
        self.assertEqual(self.fixed.ensayar(self.root), (1, 0, 0))
        (self.new / self.name).write_text('{"valor":99}')
        self.assertEqual(self.fixed.ensayar(self.root), (0, 1, 0))
        self.assertEqual((self.old / self.name).read_text(), '{"valor":17}')

    def test_fifo_reciente_no_bloquea(self):
        os.mkfifo(self.new / self.name)
        self.assertEqual(self.fixed.ensayar(self.root), (0, 1, 0))
        self.assertTrue((self.new / self.name).is_fifo())

    def test_sqlite_real_mutacion_y_fallback_independiente_por_archivo(self):
        db = self.root / 'sintetica.db'
        with closing(sqlite3.connect(db)) as c:
            c.execute('create table datos(valor integer)')
            c.execute('insert into datos values(23)'); c.commit()
            self.fixed.guardar_diario(self.root, self.new)
        self.assertEqual(self.fixed.ensayar(self.root), (2, 0, 0))
        with closing(sqlite3.connect(self.new / db.name)) as c:
            c.execute('update datos set valor=99'); c.commit()
            self.assertEqual(c.execute('pragma quick_check').fetchone(), ('ok',))
        self.assertEqual(self.fixed.ensayar(self.root), (1, 1, 0))
        with closing(sqlite3.connect(db)) as c:
            self.assertEqual(c.execute('select valor from datos').fetchone(), (23,))


if __name__ == '__main__':
    SOURCE = Path(sys.argv.pop(1)).read_text(encoding='utf-8')
    H = modulo('test_recuperacion_huella_843')
    O = modulo('test_recuperacion_objetos_843')
    unittest.main(verbosity=2)
