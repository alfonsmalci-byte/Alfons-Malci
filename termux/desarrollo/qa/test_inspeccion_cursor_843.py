"""QA inerte del diagnóstico de cursor Telegram, no despliega ni accede a red.
Uso con fuente verificada .43: python -I test_inspeccion_cursor_843.py /ruta/fuente-843
Sin argumento: prueba los fragmentos exactos extraídos de esa fuente (ver registro).
No modifica el lector, no decide offset de inicio ni restaura copias antiguas.
"""
import ast
import dataclasses
import json
import os
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ANCHOR = '''        for nombre in JSON_PRIVATE_FILES:
            ruta = self.root / nombre
            if not ruta.is_file() or ruta.stat().st_size > 2 * 1024 * 1024:
                continue
            try:
                json.loads(ruta.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                hallazgos.append(
                    Hallazgo(
                        "json_corrupto",
                        "alto",
                        f"{nombre}: {type(error).__name__}",
                        "restaurar_memoria",
                    )
                )
'''
REPLACEMENT = ANCHOR.replace('            if not ruta.is_file()', '''            if nombre == "memoria_telegram_offset.json":
                # El cursor no es una memoria JSON genérica. Nunca repararlo
                # restaurando un valor anterior sin reconciliar confirmaciones.
                from luna_recuperacion_datos import _limitado
                try:
                    if int(_limitado(ruta,4096).decode("utf-8").strip()) < 0:
                        raise ValueError("cursor negativo")
                except FileNotFoundError:
                    # No marcar una instalación nueva sin historial conocido.
                    if next(self.backups.glob("memoria-*/"+nombre),None) is not None:
                        hallazgos.append(Hallazgo("cursor_reconciliar","alto",nombre+": ausente con respaldo previo"))
                except (OSError,UnicodeError,ValueError):
                    hallazgos.append(Hallazgo("cursor_reconciliar","alto",nombre+": ilegible o inválido"))
                continue
            if not ruta.is_file()''',1)


def candidate(source):
    if source.count(ANCHOR)!=1:raise ValueError('ancla de inspección no única')
    return source.replace(ANCHOR,REPLACEMENT,1)


# Fragmentos de fuente exacta .43 para ejecución aislada sin el árbol completo.
LIMITADO = '''def _limitado(p,maximo):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        import stat
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError('no regular')
        data=f.read(maximo+1)
    if len(data)>maximo:raise ValueError('límite')
    return data
'''
READER = '''def cargar_offset(ruta: Path = OFFSET_FILE) -> int | None:
    if not ruta.exists():
        return None
    try:
        valor = int(ruta.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return valor if valor >= 0 else None
'''
ALLOWED = ('memoria_privada.json','memoria_telegram.json','memoria_telegram_offset.json','rendimiento_proveedores.json','estado_busquedas.json')

@dataclasses.dataclass(frozen=True)
class Hallazgo:
    codigo: str
    nivel: str
    detalle: str
    reparacion: str = ""


def extract(source,name):
    nodes=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name==name]
    if len(nodes)!=1:raise ValueError('función no única: '+name)
    n=nodes[0]
    return textwrap.dedent(''.join(source.splitlines(keepends=True)[n.lineno-1:n.end_lineno]))


def load_loop(block):
    ns=dict(JSON_PRIVATE_FILES=ALLOWED,json=json,Hallazgo=Hallazgo)
    exec('def inspect(self):\n    hallazgos=[]\n'+textwrap.indent(textwrap.dedent(block),'    ')+'    return hallazgos\n',ns)
    return ns['inspect']


class QA(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.backups=self.root/'backups';self.backups.mkdir()
        self.cursor=self.root/ALLOWED[2]
        self.obj=types.SimpleNamespace(root=self.root,backups=self.backups)
        m=types.ModuleType('luna_recuperacion_datos');m.os=os
        reader=dict(Path=Path,OFFSET_FILE=self.cursor)
        if SOURCE:
            a=(SOURCE/'automejora_luna.py').read_text(encoding='utf-8')
            self.assertEqual(a.count(ANCHOR),1);ast.parse(candidate(a))
            lim=extract((SOURCE/'luna_recuperacion_datos.py').read_text(encoding='utf-8'),'_limitado')
            rd=extract((SOURCE/'telegram_luna.py').read_text(encoding='utf-8'),'cargar_offset')
            self.assertEqual(lim.strip(),LIMITADO.strip());self.assertEqual(rd.strip(),READER.strip())
        else:lim,rd=LIMITADO,READER
        exec(lim,m.__dict__);exec(rd,reader);self.reader=reader['cargar_offset']
        p=patch.dict(sys.modules,{'luna_recuperacion_datos':m});p.start();self.addCleanup(p.stop)
        self.old=load_loop(ANCHOR);self.fixed=load_loop(candidate(ANCHOR))

    def assert_cursor(self):
        found=self.fixed(self.obj)
        self.assertEqual(len(found),1)
        self.assertEqual((found[0].codigo,found[0].nivel,found[0].reparacion),('cursor_reconciliar','alto',''))

    def test_existing_json_valid_wrong_schema(self):
        for raw in (b'-1',b'"100"',b'{}',b'true',b'null',b'1.2'):
            with self.subTest(raw=raw):
                self.cursor.write_bytes(raw);self.assertIsNone(self.reader(self.cursor))
                self.assertEqual(self.old(self.obj),[]);self.assert_cursor()
                self.assertEqual(self.cursor.read_bytes(),raw)

    def test_unparseable_never_requests_restore(self):
        self.cursor.write_bytes(b'bad');self.assertEqual(self.old(self.obj)[0].reparacion,'restaurar_memoria');self.assert_cursor()
        self.assertEqual(self.cursor.read_bytes(),b'bad')

    def test_valid_reader_offset_not_flagged(self):
        for raw in (b'0',b'100\n',b'00100',b'+100'):
            with self.subTest(raw=raw):
                self.cursor.write_bytes(raw);self.assertIsNotNone(self.reader(self.cursor));self.assertEqual(self.fixed(self.obj),[])
        self.assertEqual(self.old(self.obj)[0].reparacion,'restaurar_memoria')

    def test_missing_after_backup(self):
        day=self.backups/'memoria-20261217';day.mkdir();b=day/self.cursor.name;b.write_bytes(b'100')
        self.assertEqual(self.old(self.obj),[]);self.assert_cursor()
        self.assertFalse(self.cursor.exists());self.assertEqual(b.read_bytes(),b'100')

    def test_missing_fresh_not_an_error(self):
        self.assertEqual(self.fixed(self.obj),[])

    def test_oversized_is_flagged(self):
        self.cursor.write_bytes(b'1'*(2*1024*1024+1));self.assertEqual(self.old(self.obj),[]);self.assert_cursor()
        self.assertEqual(self.cursor.stat().st_size,2*1024*1024+1)

    def test_symlink_and_fifo_without_reading_target(self):
        target=self.root/'target';target.write_bytes(b'42');self.cursor.symlink_to(target)
        self.assertEqual(self.old(self.obj),[]);self.assert_cursor();self.assertEqual(target.read_bytes(),b'42')
        self.cursor.unlink();os.mkfifo(self.cursor);self.assertEqual(self.old(self.obj),[]);self.assert_cursor()

    def test_other_json_unchanged(self):
        p=self.root/ALLOWED[0];p.write_bytes(b'bad');self.assertEqual(self.fixed(self.obj),self.old(self.obj))
        self.assertEqual(self.fixed(self.obj)[0].reparacion,'restaurar_memoria')

    def test_unique_anchor(self):
        with self.assertRaises(ValueError):candidate(ANCHOR+ANCHOR)
        with self.assertRaises(ValueError):candidate('')

if __name__=='__main__':
    SOURCE=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 and not sys.argv[1].startswith('-') else None
    unittest.main(verbosity=2)
