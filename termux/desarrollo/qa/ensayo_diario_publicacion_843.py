"""P1 QA: full backup module, synthetic path policy and fixtures only."""
import ast
import builtins
import hashlib
import os
import sqlite3
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

PACKAGE_SHA = '18d512c499068c2e9930cd087adabcfa15ceed51e2f78f694b50b9e4c295cd57'
MODULE_SHA = 'a3bee42bc2943e4ea288c50eb98e50a62d16cc4661e5179208ec7133945907b8'
OLD = '    import ctypes,errno\n    try:rename=ctypes.CDLL(None,use_errno=True).renameat2\n'
NEW = '    import errno\n    try:\n        import ctypes\n        rename=ctypes.CDLL(None,use_errno=True).renameat2\n'

def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() == PACKAGE_SHA:
        tree = ast.parse(raw.decode('utf-8'))
        groups = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'BASES' for t in n.targets)]
        assert len(groups) == 1
        records = [g['luna_recuperacion_datos.py'] for g in groups[0].values() if 'luna_recuperacion_datos.py' in g]
        assert len(records) == 1 and records[0]['final'] == MODULE_SHA
        raw = records[0]['nuevo'].encode('utf-8')
    assert hashlib.sha256(raw).hexdigest() == MODULE_SHA
    return raw.decode('utf-8')

def run(source):
    assert source.count(OLD) == 1
    dependency = types.ModuleType('luna_reparacion_segura')
    dependency.BASES = ('qa.sqlite',)
    def safe(root, name):
        root = Path(root).resolve()
        p = root / name
        assert p.resolve().is_relative_to(root)
        assert not any(x.is_symlink() for x in [p, *p.parents] if x != root and x.is_relative_to(root))
        return p
    dependency.ruta_segura = safe
    def module(code):
        scope = {}
        with mock.patch.dict(sys.modules, {'luna_reparacion_segura': dependency}):
            exec(compile(code, '<verified-module>', 'exec'), scope)
        return scope
    original = module(source)
    corrected = module(source.replace(OLD, NEW, 1))
    real_import = builtins.__import__
    def no_ctypes(name, *a, **kw):
        if name == 'ctypes':
            raise ImportError('synthetic unavailable ctypes')
        return real_import(name, *a, **kw)
    def unavailable():
        return mock.patch.object(builtins, '__import__', side_effect=no_ctypes)
    with tempfile.TemporaryDirectory(prefix='p1-qa-diary-') as td:
        root = Path(td)
        base = root / '.luna_backups/automejora'
        old = base / 'memoria-001'
        fresh = base / 'memoria-002'
        old.mkdir(parents=True)
        fresh.mkdir()
        live = root / 'memoria_privada.json'
        db = root / 'qa.sqlite'
        live.write_bytes(b'{"revision":1}')
        with sqlite3.connect(db) as con:
            con.execute('CREATE TABLE qa (n INTEGER)')
            con.execute('INSERT INTO qa VALUES (1)')
        with mock.patch.object(os, 'link', None, create=True), unavailable():
            try:
                original['guardar_diario'](root, old)
            except ImportError:
                assert not list(old.iterdir())
                print('QA_FULL_DIARY_IMPORT_ERROR_REPRODUCED')
            else:
                raise AssertionError('original should propagate ImportError')
            corrected['guardar_diario'](root, old)
            assert not list(old.iterdir())
            assert corrected['ensayar'](root) == (0, 0, 2)
            assert live.read_bytes() == b'{"revision":1}'
            print('QA_FULL_DIARY_NO_BACKEND_PENDING_PASS')
        with mock.patch.object(os, 'link', None, create=True):
            corrected['guardar_diario'](root, old)
        assert corrected['ensayar'](root) == (2, 0, 0)
        assert (old / live.name).read_bytes() == b'{"revision":1}'
        with sqlite3.connect(old / db.name) as con:
            assert con.execute('SELECT n FROM qa').fetchone() == (1,)
        print('QA_FULL_DIARY_RETRY_REAL_RENAME_PASS')
        live.write_bytes(b'{"revision":2}')
        with sqlite3.connect(db) as con:
            con.execute('UPDATE qa SET n=2')
        with mock.patch.object(os, 'link', None, create=True), unavailable():
            corrected['guardar_diario'](root, fresh)
        assert not list(fresh.iterdir())
        assert corrected['ensayar'](root) == (2, 0, 0)
        assert (old / live.name).read_bytes() == b'{"revision":1}'
        assert live.read_bytes() == b'{"revision":2}'
        print('QA_HISTORICAL_AUDIT_NOT_FRESHNESS_REPRODUCED')
        with mock.patch.object(os, 'link', None, create=True):
            corrected['guardar_diario'](root, fresh)
        assert (fresh / live.name).read_bytes() == b'{"revision":2}'
        with sqlite3.connect(fresh / db.name) as con:
            assert con.execute('SELECT n FROM qa').fetchone() == (2,)
        assert (old / live.name).read_bytes() == b'{"revision":1}'
        with sqlite3.connect(old / db.name) as con:
            assert con.execute('SELECT n FROM qa').fetchone() == (1,)
        print('QA_FULL_DIARY_FRESH_RETRY_PRESERVES_HISTORY_PASS')

if __name__ == '__main__':
    run(load(sys.argv[1]))
