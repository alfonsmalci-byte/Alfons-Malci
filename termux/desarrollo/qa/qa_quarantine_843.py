"""P1 8.0.43 QA: quarantine must not overwrite an earlier saved file.
No production changes. The coordinator must still enforce quiescence, durable
journal, and verified recovery before this candidate can be integrated.
"""
import argparse
import ast
import base64
import hashlib
import io
import os
import stat
import tarfile
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

SOURCE_SHA = '2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d'
AUTO_SHA = '8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd'
ORIGINAL = '''    def _cuarentenar_codigo(self, nombre: str) -> tuple[bool, str]:
        if not self._relativa_segura(nombre) or not self._solo_codigo(nombre):
            return False, "ruta o tipo no autorizado; no se movió"
        try:origen=ruta_segura(self.root,nombre)
        except ValueError:return False,"ruta no segura; no se movió"
        if not origen.is_file() or origen.is_symlink():
            return False, "el archivo nuevo inválido ya no existe"
        destino = (
            self.backups
            / f"cuarentena-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
            / nombre
        )
        destino.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.replace(origen, destino)
        return True, f"{nombre} movido a cuarentena recuperable"
'''
CANDIDATE = '''    def _cuarentenar_codigo(self, nombre: str) -> tuple[bool, str]:
        if not self._relativa_segura(nombre) or not self._solo_codigo(nombre):
            return False, "ruta o tipo no autorizado; no se movió"
        try:
            origen = ruta_segura(self.root, nombre)
            if not origen.is_file() or origen.is_symlink() or origen.stat().st_nlink != 1:
                return False, "archivo ausente o no regular; no se movió"
            backups = ruta_segura(self.root, Path(self.backups).relative_to(self.root))
            backups.mkdir(parents=True, exist_ok=True, mode=0o700)
            info = backups.lstat()
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_mode & 0o022):
                return False, "directorio de copias inseguro; no se movió"
            carpeta = Path(tempfile.mkdtemp(prefix="cuarentena-", dir=backups))
            destino = ruta_segura(carpeta, nombre)
            destino.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if os.path.lexists(destino):
                return False, "destino ocupado; no se movió"
            os.replace(origen, destino)
        except (OSError, ValueError):
            return False, "cuarentena aplazada; no se confirmó el movimiento"
        return True, f"{nombre} movido a cuarentena recuperable en {carpeta.name}"
'''

def check_source(path):
    if path.stat().st_size > 400000:
        raise ValueError('oversized source')
    raw = base64.b64decode(b''.join(path.read_bytes().split()), validate=True)
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('source digest mismatch')
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        members = [m for m in archive if m.name == 'automejora_luna.py']
        if len(members) != 1 or not members[0].isfile():
            raise ValueError('invalid member')
        with archive.extractfile(members[0]) as src:
            data = src.read()
    if hashlib.sha256(data).hexdigest() != AUTO_SHA or data.count(ORIGINAL.encode()) != 1:
        raise ValueError('source/anchor mismatch')
    updated = data.replace(ORIGINAL.encode(), CANDIDATE.encode(), 1)
    ast.parse(updated)  # syntax only, never executes full production module
    print('Exact production source and unique anchor verified; candidate syntax OK.')

# Verbatim path helper from pinned repair module, used against synthetic files.
def ruta_segura(raiz,nombre):
    raiz=Path(raiz).resolve();ruta=raiz/Path(nombre)
    if Path(nombre).is_absolute() or ".." in Path(nombre).parts:
        raise ValueError("ruta no permitida")
    for p in (ruta,*ruta.parents):
        if p==raiz:break
        if p.is_symlink():raise ValueError("enlace simbólico no permitido")
    if not ruta.resolve().is_relative_to(raiz):raise ValueError("ruta fuera de Luna")
    return ruta

class FrozenTime:
    @staticmethod
    def now(_):
        return datetime(2026,12,19,12,0,0,tzinfo=timezone.utc)

class Fixture:
    def __init__(self, root):
        self.root = root
        self.backups = root / 'backups'
    @staticmethod
    def _relativa_segura(nombre):
        ruta = Path(nombre)
        return bool(nombre) and not ruta.is_absolute() and '..' not in ruta.parts
    @staticmethod
    def _solo_codigo(nombre):
        # Fixture allowlist: no private data or other production files.
        return nombre == 'new.py'

def load_method(source):
    ns = dict(os=os, stat=stat, tempfile=tempfile, Path=Path, datetime=FrozenTime,
              timezone=timezone, ruta_segura=ruta_segura)
    exec(compile('class Isolated:\n' + source, '<isolated quarantine method>', 'exec'), ns)
    return ns['Isolated']._cuarentenar_codigo

BASELINE = False
class QA(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='p1-quarantine-qa-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'live'; self.root.mkdir()
        self.obj = Fixture(self.root)
        self.src = self.root / 'new.py'
        self.src.write_bytes(b'first invalid file')
        self.memory = self.root / 'memory.json'; self.memory.write_bytes(b'synthetic')
        self.fn = load_method(ORIGINAL if BASELINE else CANDIDATE)
    def run_quarantine(self, name='new.py'):
        return self.fn(self.obj, name)
    def test_two_same_second_copies_preserved(self):
        self.assertTrue(self.run_quarantine()[0])
        self.src.write_bytes(b'second invalid file')
        self.assertTrue(self.run_quarantine()[0])
        self.assertEqual(sorted(p.read_bytes() for p in self.obj.backups.glob('cuarentena-*/new.py')),
                         [b'first invalid file',b'second invalid file'])
        self.assertEqual(self.memory.read_bytes(),b'synthetic')
    def test_backup_symlink_refused(self):
        outside = self.root.parent / 'outside'; outside.mkdir()
        self.obj.backups.symlink_to(outside, target_is_directory=True)
        self.assertFalse(self.run_quarantine()[0]); self.assertTrue(self.src.exists())
        self.assertEqual(list(outside.iterdir()), [])
    def test_unsafe_backup_permissions_refused(self):
        self.obj.backups.mkdir(); self.obj.backups.chmod(0o777)
        self.assertFalse(self.run_quarantine()[0]); self.assertTrue(self.src.exists())
    def test_hardlinked_source_refused(self):
        other = self.root.parent / 'other'; os.link(self.src, other)
        self.assertFalse(self.run_quarantine()[0]); self.assertTrue(self.src.exists())
        self.assertEqual(other.read_bytes(),b'first invalid file')
    def test_private_or_outside_refused(self):
        for name in ('memory.json','../other.py'):
            self.assertFalse(self.run_quarantine(name)[0])
        self.assertEqual(self.memory.read_bytes(), b'synthetic')
    def test_normal_preserves_bytes(self):
        self.assertTrue(self.run_quarantine()[0]); self.assertFalse(self.src.exists())
        saved = list(self.obj.backups.glob('cuarentena-*/new.py'))
        self.assertEqual(len(saved),1); self.assertEqual(saved[0].read_bytes(),b'first invalid file')
    def test_move_failure_does_not_claim_success(self):
        with patch('os.replace', side_effect=OSError('synthetic disk failure')):
            self.assertFalse(self.run_quarantine()[0])
        self.assertEqual(self.src.read_bytes(),b'first invalid file')

if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--source',type=Path); args=parser.parse_args()
    BASELINE=args.baseline
    if args.source: check_source(args.source)
    unittest.main(argv=[__file__],verbosity=2)
