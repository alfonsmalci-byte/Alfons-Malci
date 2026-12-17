"""QA aislada del candidato previo de restauración sellada. Sin despliegue.
Ejecutar junto a test_restauracion_sellada_843.py. No toca memoria real.
La reparación de un archivo existente queda pendiente de un protocolo común
con TODOS los escritores; un bloqueo sólo del reparador no es suficiente.
"""
import ast
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

OLD = '''                    if anterior is not None:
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
'''
NEW = '''                    if anterior is not None:
                        # No hay compare-and-swap de archivos con os.replace.
                        # Conservar ambos originales hasta coordinar todos los escritores.
                        return False,"archivo activo inválido; copia sellada disponible, falta exclusión de escritores"
                    # Enlace exclusivo: jamás sustituir un archivo activo existente.
                    os.link(tmp,roto)
                    afd=os.open(roto.parent,os.O_RDONLY|os.O_DIRECTORY)
                    try:os.fsync(afd)
                    finally:os.close(afd)
'''

def candidate(source):
    if source.count(OLD)!=1:raise ValueError('ancla de restauración no única')
    return source.replace(OLD,NEW,1)

# Extraer exactamente el fragmento ya publicado sin ejecutar el otro fichero.
def previous_fragment():
    path=Path(__file__).with_name('test_restauracion_sellada_843.py')
    nodes=[n for n in ast.parse(path.read_text(encoding='utf-8')).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='NEW' for t in n.targets)]
    if len(nodes)!=1:raise ValueError('candidato anterior ambiguo')
    text=ast.literal_eval(nodes[0].value)
    if text.count(OLD)!=1:raise ValueError('ancla anterior no coincide')
    return OLD

def load(fragment):
    # Únicamente la rama de publicación real del candidato, con lectura acotada
    # reproducida; el resto de la restauración y sus rutas no se ensayan aquí.
    import textwrap
    def limited(p,maximum):
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            import stat
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('no regular')
            data=f.read(maximum+1)
        if len(data)>maximum:raise ValueError('límite')
        return data
    env=dict(os=os,tempfile=tempfile,_limitado=limited,MAX_JSON=2*1024*1024)
    body='def publish(anterior,nombre,base,roto,tmp):\n'+textwrap.indent(textwrap.dedent(fragment),'    ')+'    return True,"publicado"\n'
    exec(compile(body,'<publicacion_qa>','exec'),env)
    return env['publish']

class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.base=Path(t.name);self.active=self.base/'recuerdos_luna.json'
        self.staged=self.base/'preparado';self.staged.write_bytes(b'{"valor":17}')
        self.active.write_bytes(b'json roto');self.old=load(previous_fragment());self.fixed=load(candidate(OLD))
    def publish(self,fn,anterior=b'json roto'):
        return fn(anterior,self.active.name,self.base,self.active,self.staged)[0]
    def test_01_carrera_reproduce_perdida_de_escritura_valida(self):
        real_replace=os.replace
        def concurrent(src,dst):
            writer=self.base/'escritura';writer.write_bytes(b'{"valor":99}')
            real_replace(writer,dst)
            real_replace(src,dst)
        with patch.object(os,'replace',side_effect=concurrent):self.assertTrue(self.publish(self.old))
        self.assertEqual(self.active.read_bytes(),b'{"valor":17}')
        self.assertFalse(any(p.read_bytes()==b'{"valor":99}' for p in self.base.iterdir() if p.is_file()))
    def test_02_existente_invalido_no_se_sustituye(self):
        with patch.object(os,'replace',side_effect=AssertionError('no debe reemplazar')):
            self.assertFalse(self.publish(self.fixed))
        self.assertEqual(self.active.read_bytes(),b'json roto')
        self.assertEqual(self.staged.read_bytes(),b'{"valor":17}')
    def test_03_ausente_se_publica_con_enlace_exclusivo(self):
        self.active.unlink();self.assertTrue(self.publish(self.fixed,None))
        self.assertEqual(self.active.read_bytes(),b'{"valor":17}')
    def test_04_aparicion_concurrente_preservada(self):
        self.active.unlink();real_link=os.link
        def concurrent(src,dst):
            self.active.write_bytes(b'{"valor":99}');return real_link(src,dst)
        with patch.object(os,'link',side_effect=concurrent),self.assertRaises(FileExistsError):self.publish(self.fixed,None)
        self.assertEqual(self.active.read_bytes(),b'{"valor":99}')
    def test_05_ancla_ambigua_rechazada(self):
        with self.assertRaises(ValueError):candidate(OLD+OLD)

if __name__=='__main__':unittest.main(verbosity=2)
