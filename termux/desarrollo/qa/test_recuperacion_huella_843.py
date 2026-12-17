"""QA de integridad de copias .43; no despliega ni accede a datos reales.
Uso: python -I test_recuperacion_huella_843.py /ruta/luna_recuperacion_datos.py
El candidato es texto en memoria; comprueba el SHA exacto de la base.
"""
import hashlib
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

BASE_SHA = '8e2a0d9c8444c079cd4a9e19c45ce4d40ff3db8c4a01b963cdbc53f258399495'

def candidate(source):
    if hashlib.sha256(source.encode()).hexdigest() != BASE_SHA:
        raise ValueError('base .43 no coincide')
    replacements = [
        ('''    try:os.link(tmp,destino)
    except FileExistsError:pass
''', '''    try:os.link(tmp,destino)
    except FileExistsError:return False
    return True

def _huella_path(destino):
    return destino.with_name(destino.name+'.sha256')

def _publicar(tmp,destino,maximo):
    # La huella se obtiene de la copia preparada, nunca de una copia antigua.
    raw=_limitado(tmp,maximo)
    digest=hashlib.sha256(raw).hexdigest().encode('ascii')+b"\\n"
    sello=_huella_path(destino)
    if sello.exists() or sello.is_symlink():return False
    fd,n=tempfile.mkstemp(prefix='.huella-copia-',dir=destino.parent);marca=Path(n)
    try:
        with os.fdopen(fd,'wb') as f:f.write(digest);f.flush();os.fsync(f.fileno())
        if not _enlazar(tmp,destino):return False
        # Si hay interrupción tras publicar el dato, queda copia sin sello;
        # NO se rellena retrospectivamente, se informa pendiente.
        if not _enlazar(marca,sello):return False
        fd_dir=os.open(destino.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd_dir)
        finally:os.close(fd_dir)
        return True
    finally:marca.unlink(missing_ok=True)
'''),
        ('''    if destino.exists() or destino.is_symlink():return False
''', '''    if destino.exists() or destino.is_symlink() or _huella_path(destino).exists() or _huella_path(destino).is_symlink():return False
'''),
        ('''        _db_ok(tmp);_enlazar(tmp,destino);return True
''', '''        _db_ok(tmp);return _publicar(tmp,destino,MAX_DB)
'''),
        ('''                _enlazar(tmp,dst)
''', '''                _publicar(tmp,dst,MAX_JSON)
'''),
        ('''    buenos=0;errores=0;vistos=set()
''', '''    buenos=0;errores=0;vistos=set();sin_huella=set()
'''),
        ('''                    q=Path(t)/nombre;q.write_bytes(raw);q.chmod(0o600)
''', '''                    sello=_huella_path(p)
                    try:esperada=_limitado(sello,65)
                    except FileNotFoundError:esperada=None
                    # Un sello ausente no se fabrica a partir del contenido actual.
                    if esperada is not None and esperada!=hashlib.sha256(raw).hexdigest().encode('ascii')+b"\\n":raise ValueError('huella original no coincide')
                    q=Path(t)/nombre;q.write_bytes(raw);q.chmod(0o600)
'''),
        ('''                    buenos+=1
''', '''                    if esperada is None:sin_huella.add(nombre)
                    else:buenos+=1
'''),
        ('''    return buenos,errores,len(esperados-vistos)
''', '''    return buenos,errores,len((esperados-vistos)|sin_huella)
'''),
    ]
    for old,new in replacements:
        if source.count(old)!=1:raise ValueError('ancla de cambio no única')
        source=source.replace(old,new,1)
    return source


def load(source):
    # Solo se sustituye el registro de nombres y el resolvedor de rutas para
    # aislar estos ensayos; no se prueba ruta_segura del sistema real.
    deps=types.ModuleType('luna_reparacion_segura')
    deps.BASES=('sintetica.db',)
    deps.ruta_segura=lambda raiz,nombre:Path(raiz)/nombre
    mod=types.ModuleType('recuperacion_qa')
    with patch.dict(sys.modules,{'luna_reparacion_segura':deps}):
        exec(compile(source,'<recuperacion_qa>','exec'),mod.__dict__)
    return mod

class QA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.dest=self.root/'.luna_backups'/'automejora'/'memoria-2026-12-17'
        self.dest.mkdir(parents=True)
        self.orig=load(SOURCE);self.fixed=load(candidate(SOURCE))
        self.mem=self.root/'recuerdos_luna.json'
        self.db=self.root/'sintetica.db'

    def write_db(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('create table recuerdos(valor integer)');db.execute('insert into recuerdos values(17)');db.commit()

    def test_colision_real_no_se_declara_copia_creada(self):
        self.write_db();real_link=os.link
        for mod,expect in ((self.orig,True),(self.fixed,False)):
            out=self.dest/('original.db' if mod is self.orig else 'candidata.db')
            def race(src,dst,*a,**kw):
                if Path(dst)==out:out.write_bytes(b'otra copia concurrente')
                return real_link(src,dst,*a,**kw)
            with patch.object(mod.os,'link',side_effect=race):self.assertIs(mod.copia_sqlite(self.db,out),expect)
            self.assertEqual(out.read_bytes(),b'otra copia concurrente')
            self.assertFalse(out.with_name(out.name+'.sha256').exists())

    def test_mutacion_json_sintacticamente_valida(self):
        self.mem.write_text('{"valor":17}');self.fixed.guardar_diario(self.root,self.dest)
        b=self.dest/self.mem.name;self.assertEqual(self.fixed.ensayar(self.root),(1,0,0))
        b.write_text('{"valor":23}')
        self.assertEqual(self.orig.ensayar(self.root),(1,0,0))
        self.assertEqual(self.fixed.ensayar(self.root),(0,1,0))
        self.assertEqual(self.mem.read_text(),'{"valor":17}')

    def test_mutacion_sqlite_consistente(self):
        self.write_db();self.fixed.guardar_diario(self.root,self.dest)
        b=self.dest/self.db.name
        with closing(sqlite3.connect(b)) as db:
            db.execute('update recuerdos set valor=23');db.commit()
            self.assertEqual(db.execute('pragma quick_check').fetchone(),('ok',))
        self.assertEqual(self.orig.ensayar(self.root),(1,0,0))
        self.assertEqual(self.fixed.ensayar(self.root),(0,1,0))
        with closing(sqlite3.connect(self.db)) as db:self.assertEqual(db.execute('select valor from recuerdos').fetchone(),(17,))

    def test_copia_legada_sin_sello_es_pendiente_no_corrupta(self):
        self.mem.write_text('{"valor":17}');self.orig.guardar_diario(self.root,self.dest)
        self.assertEqual(self.fixed.ensayar(self.root),(0,0,1))
        self.fixed.guardar_diario(self.root,self.dest)
        self.assertFalse((self.dest/(self.mem.name+'.sha256')).exists())
        self.assertEqual(self.fixed.ensayar(self.root),(0,0,1))

    def test_copia_wal_y_json_verificada_sin_sustituir(self):
        self.mem.write_text('{"valor":17}')
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('pragma journal_mode=WAL');db.execute('create table recuerdos(valor integer)');db.execute('insert into recuerdos values(17)');db.commit()
            self.fixed.guardar_diario(self.root,self.dest)
            self.assertEqual(self.fixed.ensayar(self.root),(2,0,0))
            files={p.name:p.read_bytes() for p in self.dest.iterdir()}
            self.mem.write_text('{"valor":23}');db.execute('update recuerdos set valor=23');db.commit()
            self.fixed.guardar_diario(self.root,self.dest)
            self.assertEqual({p.name:p.read_bytes() for p in self.dest.iterdir()},files)
            self.assertEqual(self.fixed.ensayar(self.root),(2,0,0))
            with closing(sqlite3.connect(self.dest/self.db.name)) as saved:self.assertEqual(saved.execute('select valor from recuerdos').fetchone(),(17,))
            self.assertEqual(db.execute('select valor from recuerdos').fetchone(),(23,))

    def test_sello_huerfano_no_se_sustituye(self):
        self.write_db();out=self.dest/self.db.name;seal=self.dest/(self.db.name+'.sha256')
        seal.write_bytes(b'sello anterior')
        self.assertFalse(self.fixed.copia_sqlite(self.db,out))
        self.assertFalse(out.exists());self.assertEqual(seal.read_bytes(),b'sello anterior')

    def test_sello_enlace_simbolico_rechazado(self):
        self.mem.write_text('{"valor":17}');self.fixed.guardar_diario(self.root,self.dest)
        seal=self.dest/(self.mem.name+'.sha256');saved=seal.read_bytes();seal.unlink()
        other=self.root/'otro';other.write_bytes(saved);seal.symlink_to(other)
        self.assertEqual(self.fixed.ensayar(self.root),(0,1,0))
        self.assertEqual(other.read_bytes(),saved)

    def test_interrupcion_entre_publicaciones_no_certifica_copia(self):
        self.write_db();out=self.dest/self.db.name;real=self.fixed._enlazar
        def fail_seal(tmp,dst):
            if dst.name.endswith('.sha256'):raise OSError('interrupción simulada')
            return real(tmp,dst)
        with patch.object(self.fixed,'_enlazar',side_effect=fail_seal):
            with self.assertRaises(OSError):self.fixed.copia_sqlite(self.db,out)
        self.assertTrue(out.is_file());self.assertEqual(self.fixed.ensayar(self.root),(0,0,1))
        self.assertFalse(self.fixed.copia_sqlite(self.db,out))
        self.assertEqual(self.fixed.ensayar(self.root),(0,0,1))

if __name__=='__main__':
    SOURCE=Path(sys.argv.pop(1)).read_text(encoding='utf-8')
    unittest.main(verbosity=2)
