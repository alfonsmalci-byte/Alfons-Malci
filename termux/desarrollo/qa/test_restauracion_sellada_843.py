"""QA inerte del consumidor de copias .43. No despliega ni accede a datos reales.
Uso: python -I este_archivo.py /ruta/fuente-843
El candidato requiere las correcciones previas que publican sellos SHA256.
No se afirma exclusión de escritores reales del bot durante una restauración.
"""
import ast
import hashlib
import json
import os
import shutil
import sys
import tempfile
import textwrap
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

BASE_METHOD_SHA='0c1309775a439a5add3e94a21e22747455cbb25b283fc4bf8bff058f16ceec32'

NEW='''    def _restaurar_memoria(self, nombre: str) -> tuple[bool, str]:
        from luna_recuperacion_datos import JSONS,MAX_JSON,_limitado
        from luna_reparacion_segura import ruta_segura
        import hashlib,tempfile
        from datetime import date
        if nombre not in JSON_PRIVATE_FILES or nombre not in JSONS:
            return False,"archivo no autorizado o fuera de respaldo sellado"
        try:
            roto=ruta_segura(self.root,nombre)
            base=ruta_segura(self.root,str(self.backups.relative_to(self.root)))
            try:anterior=_limitado(roto,MAX_JSON)
            except FileNotFoundError:anterior=None
            if anterior is not None:
                try:json.loads(anterior)
                except (ValueError,UnicodeError):pass
                else:return True,"archivo ya válido; no se sustituyó"
            for d in sorted(base.glob("memoria-*"),reverse=True):
                suf=d.name.removeprefix("memoria-")
                if len(suf)!=8 or not suf.isascii() or not suf.isdigit():continue
                try:date(int(suf[:4]),int(suf[4:6]),int(suf[6:]))
                except ValueError:continue
                # Una carpeta reciente insegura no autoriza restaurar una versión antigua.
                if d.is_symlink() or not d.is_dir():return False,"carpeta de copia insegura; no se sustituyó"
                candidato=d/nombre
                sello=d/(nombre+".sha256")
                if not os.path.lexists(candidato):
                    if os.path.lexists(sello):return False,"sello sin copia; no se sustituyó"
                    continue
                raw=_limitado(ruta_segura(self.root,str(candidato.relative_to(self.root))),MAX_JSON)
                firma=_limitado(ruta_segura(self.root,str(sello.relative_to(self.root))),65)
                if firma!=hashlib.sha256(raw).hexdigest().encode("ascii")+b"\\n":
                    return False,"huella de copia no coincide; no se sustituyó"
                json.loads(raw)
                # Usar exactamente los bytes comprobados; no volver a abrir el respaldo.
                fd,n=tempfile.mkstemp(prefix=".memoria-restaurar-",dir=roto.parent)
                tmp=Path(n)
                try:
                    with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
                    if anterior is not None:
                        qfd,_=tempfile.mkstemp(prefix="corrupto-"+nombre+"-",dir=base)
                        with os.fdopen(qfd,"wb") as f:f.write(anterior);f.flush();os.fsync(f.fileno())
                        bfd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
                        try:os.fsync(bfd)
                        finally:os.close(bfd)
                        if _limitado(roto,MAX_JSON)!=anterior:
                            return False,"archivo activo cambió; no se sustituyó"
                        os.replace(tmp,roto)
                    else:
                        # Si aparece el archivo después de comprobarlo, no sobrescribirlo.
                        os.link(tmp,roto)
                    return True,f"{nombre} restaurado desde copia sellada {d.name}"
                finally:tmp.unlink(missing_ok=True)
        except (OSError,ValueError,UnicodeError):
            return False,"copia o ruta no verificable; no se autorizó sustitución"
        return False,"sin copia sellada verificable; no se sustituyó"
'''

def method(source):
    if source.startswith('    def _restaurar_memoria('):
        result=source
    else:
        nodes=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='_restaurar_memoria']
        if len(nodes)!=1:raise ValueError('método no único')
        n=nodes[0];result=''.join(source.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
    if hashlib.sha256(result.encode()).hexdigest()!=BASE_METHOD_SHA:raise ValueError('método base no coincide')
    return result

def candidate(source):
    old=method(source)
    if source.count(old)!=1:raise ValueError('ancla no única')
    return source.replace(old,NEW,1)

def load(body):
    env=dict(JSON_PRIVATE_FILES=('recuerdos_luna.json',),json=json,os=os,shutil=shutil,time=time,Path=Path)
    exec(compile(textwrap.dedent(body),'<metodo_qa>','exec'),env)
    return env['_restaurar_memoria']

class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.backups=self.root/'.luna_backups'/'automejora'
        self.day=self.backups/'memoria-20261217';self.day.mkdir(parents=True)
        self.name='recuerdos_luna.json';self.active=self.root/self.name
        self.active.write_bytes(b'json roto');self.old=load(method(SOURCE));self.fixed=load(NEW)
        self.obj=types.SimpleNamespace(root=self.root,backups=self.backups)

    def seal(self,raw=b'{"valor":17}',day=None):
        d=day or self.day;d.mkdir(parents=True,exist_ok=True)
        p=d/self.name;p.write_bytes(raw)
        p.with_name(p.name+'.sha256').write_bytes(hashlib.sha256(raw).hexdigest().encode()+b'\n')
        return p

    def run_fixed(self):return self.fixed(self.obj,self.name)[0]

    def test_01_original_acepta_copia_alterada_candidato_bloquea(self):
        p=self.seal();p.write_bytes(b'{"valor":99}')
        self.assertFalse(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'json roto')
        self.assertTrue(self.old(self.obj,self.name)[0]);self.assertEqual(self.active.read_bytes(),b'{"valor":99}')

    def test_02_copia_legada_no_se_certifica(self):
        (self.day/self.name).write_bytes(b'{"valor":17}')
        self.assertFalse(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'json roto')

    def test_03_copia_sellada_restaura_y_conserva_original(self):
        self.seal();self.assertTrue(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'{"valor":17}')
        q=list(self.backups.glob('corrupto-*'));self.assertEqual(len(q),1);self.assertEqual(q[0].read_bytes(),b'json roto')

    def test_04_enlace_de_carpeta_no_se_sigue(self):
        external=self.root/'otra';external.mkdir();self.seal(day=external)
        self.day.rmdir();self.day.symlink_to(external,target_is_directory=True)
        self.assertFalse(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'json roto')
        self.assertTrue(self.old(self.obj,self.name)[0]);self.assertEqual(self.active.read_bytes(),b'{"valor":17}')

    def test_05_enlace_de_archivo_no_se_sigue(self):
        p=self.seal();target=self.root/'otro';p.rename(target);p.symlink_to(target)
        self.assertFalse(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'json roto')

    def test_06_reciente_alterada_no_autoriza_anterior(self):
        self.seal(day=self.backups/'memoria-20261216');p=self.seal();p.write_bytes(b'{"valor":99}')
        self.assertFalse(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'json roto')

    def test_07_archivo_activo_valido_no_se_toca(self):
        self.seal();self.active.write_bytes(b'{"valor":23}')
        self.assertTrue(self.run_fixed());self.assertEqual(self.active.read_bytes(),b'{"valor":23}')
        self.assertFalse(list(self.backups.glob('corrupto-*')))

    def test_08_aparicion_concurrente_no_se_sobrescribe(self):
        self.seal();self.active.unlink();real=os.link
        def race(src,dst,*a,**kw):
            if Path(dst)==self.active:self.active.write_bytes(b'{"valor":23}')
            return real(src,dst,*a,**kw)
        with patch.object(os,'link',side_effect=race):self.assertFalse(self.run_fixed())
        self.assertEqual(self.active.read_bytes(),b'{"valor":23}')

    def test_09_usa_bytes_verificados_no_reabre_copia(self):
        import luna_recuperacion_datos as rec
        p=self.seal();read=rec._limitado
        def mutate(path,limit):
            data=read(path,limit)
            if Path(path)==p.with_name(p.name+'.sha256'):p.write_bytes(b'{"valor":99}')
            return data
        with patch.object(rec,'_limitado',side_effect=mutate):self.assertTrue(self.run_fixed())
        self.assertEqual(self.active.read_bytes(),b'{"valor":17}')

if __name__=='__main__':
    root=Path(sys.argv.pop(1)).resolve();sys.path.insert(0,str(root))
    SOURCE=(root/'automejora_luna.py').read_text(encoding='utf-8')
    candidate(SOURCE)
    unittest.main(verbosity=2)
