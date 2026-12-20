"""QA aislada P1; no instala ni importa módulos de producción.
Uso: python ensayo_publicacion_exclusiva_843.py paquete-fijo.txt
También admite el módulo extraído si coincide su SHA256.
"""
import ast
import builtins
import ctypes
import errno
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PACKAGE_SHA = '18d512c499068c2e9930cd087adabcfa15ceed51e2f78f694b50b9e4c295cd57'
MODULE_SHA = 'a3bee42bc2943e4ea288c50eb98e50a62d16cc4661e5179208ec7133945907b8'
OLD = '    import ctypes,errno\n    try:rename=ctypes.CDLL(None,use_errno=True).renameat2\n'
NEW = '    import errno\n    try:\n        import ctypes\n        rename=ctypes.CDLL(None,use_errno=True).renameat2\n'


def load_source(path):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest == PACKAGE_SHA:
        parsed = ast.parse(raw.decode('utf-8'))
        bases = [ast.literal_eval(node.value) for node in parsed.body
                 if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'BASES' for t in node.targets)]
        if len(bases) != 1:
            raise ValueError('BASES ambiguo')
        records = [group['luna_recuperacion_datos.py'] for group in bases[0].values()
                   if 'luna_recuperacion_datos.py' in group]
        if len(records) != 1 or records[0]['final'] != MODULE_SHA:
            raise ValueError('registro ambiguo o no fijado')
        raw = records[0]['nuevo'].encode('utf-8')
    if hashlib.sha256(raw).hexdigest() != MODULE_SHA:
        raise ValueError('módulo no coincide con la fuente QA fijada')
    return raw.decode('utf-8')


def functions(source):
    # Ejecutar exclusivamente las dos funciones auditadas, no código de arranque.
    names = {'_renombrar_exclusivo', '_enlazar'}
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in names]
    if len(nodes) != 2 or {n.name for n in nodes} != names:
        raise ValueError('funciones no encontradas')
    scope = {'os': os}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<qa-publicacion>', 'exec'), scope)
    return scope['_enlazar']


real_import = builtins.__import__


def without_ctypes(name, *args, **kwargs):
    if name == 'ctypes':
        raise ImportError('QA: ctypes no disponible')
    return real_import(name, *args, **kwargs)


def run(source):
    if source.count(OLD) != 1:
        raise ValueError('parche no aplicable de forma exacta')
    original = functions(source)
    corrected_source = source.replace(OLD, NEW, 1)
    corrected = functions(corrected_source)
    # Reproducir el defecto antes de aceptar la corrección.
    with tempfile.TemporaryDirectory(prefix='luna-qa-import-') as d:
        p, q = Path(d)/'temporal', Path(d)/'destino'
        p.write_bytes(b'fixture')
        with mock.patch.object(os, 'link', None, create=True), mock.patch.object(builtins, '__import__', side_effect=without_ctypes):
            try:
                original(p, q)
            except ImportError:
                if p.read_bytes() != b'fixture' or q.exists():
                    raise AssertionError('efecto inesperado')
                print('QA_IMPORT_DEFECT_REPRODUCED', flush=True)
            else:
                raise AssertionError('defecto no reproducido')

    class Cases(unittest.TestCase):
        def setUp(self):
            self.temp = tempfile.TemporaryDirectory(prefix='luna-qa-exclusive-')
            self.addCleanup(self.temp.cleanup)
            self.p, self.q = Path(self.temp.name)/'temporal', Path(self.temp.name)/'destino'
            self.p.write_bytes(b'fixture')

        def assert_closed(self, code, call):
            with self.assertRaises(OSError) as exc:
                call()
            self.assertEqual(exc.exception.errno, code)
            self.assertEqual(self.p.read_bytes(), b'fixture')
            self.assertFalse(self.q.exists())

        def test_ctypes_absent(self):
            with mock.patch.object(os, 'link', None, create=True), mock.patch.object(builtins, '__import__', side_effect=without_ctypes):
                self.assert_closed(errno.ENOTSUP, lambda: corrected(self.p, self.q))

        def test_libc_symbol_absent(self):
            with mock.patch.object(os, 'link', None, create=True), mock.patch.object(ctypes, 'CDLL', return_value=object()):
                self.assert_closed(errno.ENOTSUP, lambda: corrected(self.p, self.q))

        def test_kernel_or_fs_rejects_flags(self):
            for code in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP, errno.EACCES):
                with self.subTest(errno=code), mock.patch.object(os, 'link', None, create=True), mock.patch.object(ctypes, 'CDLL') as lib:
                    lib.return_value.renameat2.return_value = -1
                    with mock.patch.object(ctypes, 'get_errno', return_value=code):
                        self.assert_closed(code, lambda: corrected(self.p, self.q))

        def test_io_error_does_not_try_rename(self):
            with mock.patch.object(os, 'link', side_effect=OSError(errno.EIO, 'QA'), create=True), mock.patch.object(ctypes, 'CDLL') as lib:
                self.assert_closed(errno.EIO, lambda: corrected(self.p, self.q))
                lib.assert_not_called()

        def test_link_eexist_never_renames(self):
            self.q.write_bytes(b'preservar')
            with mock.patch.object(os, 'link', side_effect=FileExistsError(errno.EEXIST, 'QA'), create=True), mock.patch.object(ctypes, 'CDLL') as lib:
                self.assertFalse(corrected(self.p, self.q))
                lib.assert_not_called()
            self.assertEqual(self.q.read_bytes(), b'preservar')

        def test_real_rename_no_link(self):
            with mock.patch.object(os, 'link', None, create=True):
                self.assertTrue(corrected(self.p, self.q))
                self.assertFalse(self.p.exists())
                self.assertEqual(self.q.read_bytes(), b'fixture')
                self.p.write_bytes(b'otro')
                self.assertFalse(corrected(self.p, self.q))
                self.assertEqual(self.q.read_bytes(), b'fixture')
                self.assertEqual(self.p.read_bytes(), b'otro')

        def test_real_rename_after_link_eperm(self):
            with mock.patch.object(os, 'link', side_effect=OSError(errno.EPERM, 'QA'), create=True):
                self.assertTrue(corrected(self.p, self.q))
            self.assertEqual(self.q.read_bytes(), b'fixture')

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print('QA_EXCLUSIVE_FAIL_CLOSED_PASS', result.testsRun)
    print('QA_PATCHED_MODULE_SHA256', hashlib.sha256(corrected_source.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('uso: script.py paquete-fijo.txt')
    run(load_source(sys.argv[1]))
