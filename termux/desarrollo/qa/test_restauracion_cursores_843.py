"""QA de integración de copias y restauración .43, sin despliegue ni red.
Uso: python -I test_restauracion_cursores_843.py /ruta/fuente-843
No añade Recuerdos a la lista de reparaciones. El cursor Telegram necesita
reconciliación independiente; una copia sellada no prueba que siga vigente.
"""
import ast, hashlib, json, os, runpy, shutil, sys, tempfile, textwrap, time, types, unittest
from pathlib import Path
from unittest.mock import patch

ANCHOR = '''            return False,"archivo no autorizado o fuera de respaldo sellado"
        try:
'''
REPLACEMENT = '''            return False,"archivo no autorizado o fuera de respaldo sellado"
        if nombre == "memoria_telegram_offset.json":
            try:
                activo=_limitado(ruta_segura(self.root,nombre),MAX_JSON)
                if int(activo.decode("utf-8").strip()) >= 0:
                    return True,"cursor activo legible; no se sustituyó"
            except (OSError,ValueError,UnicodeError):pass
            return False,"cursor Telegram requiere reconciliación; no se restauró una copia antigua"
        try:
'''

def candidate(source):
    if source.count(ANCHOR)!=1:raise ValueError('ancla de cursor no única')
    return source.replace(ANCHOR,REPLACEMENT,1)

def extract(source,name):
    nodes=[n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name==name]
    if len(nodes)!=1:raise ValueError('función no única: '+name)
    n=nodes[0]
    return textwrap.dedent(''.join(source.splitlines(keepends=True)[n.lineno-1:n.end_lineno]))

def literal(source,name):
    nodes=[n for n in ast.parse(source).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    if len(nodes)!=1:raise ValueError('constante no única: '+name)
    return ast.literal_eval(nodes[0].value)

def module(source,name,env=None):
    m=types.ModuleType(name)
    m.__dict__.update(env or {})
    exec(compile(source,'<qa:'+name+'>','exec'),m.__dict__)
    return m

def prepare(root):
    q=Path(__file__).parent
    transformations=[runpy.run_path(str(q/f))['candidate'] for f in ('test_recuperacion_huella_843.py','test_restauracion_sellada_843.py','test_restauracion_concurrencia_843.py')]
    a=(root/'automejora_luna.py').read_text(encoding='utf-8')
    r=(root/'luna_recuperacion_datos.py').read_text(encoding='utf-8')
    s=(root/'luna_reparacion_segura.py').read_text(encoding='utf-8')
    t=(root/'telegram_luna.py').read_text(encoding='utf-8')
    allowed=literal(a,'JSON_PRIVATE_FILES')
    # Se utiliza el registro y función de rutas reales, no una lista sintética.
    safe=module(extract(s,'ruta_segura'),'luna_reparacion_segura',dict(Path=Path,BASES=literal(s,'BASES')))
    with patch.dict(sys.modules,{'luna_reparacion_segura':safe}):
        producer=module(transformations[0](r),'luna_recuperacion_datos')
    before=transformations[2](transformations[1](a))
    after=candidate(before)
    env=dict(JSON_PRIVATE_FILES=allowed,json=json,os=os,shutil=shutil,time=time,Path=Path)
    restore=lambda src:module(extract(src,'_restaurar_memoria'),'restore_qa',env)._restaurar_memoria
    reader=module(extract(t,'cargar_offset'),'offset_qa',dict(Path=Path,OFFSET_FILE=Path('unused'))).cargar_offset
    return safe,producer,restore(a),restore(before),restore(after),reader,allowed

class QA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.base=self.root/'.luna_backups'/'automejora'
        self.day=self.base/'memoria-20261217';self.day.mkdir(parents=True)
        self.obj=types.SimpleNamespace(root=self.root,backups=self.base)
        self.safe,self.producer,self.original,self.previous,self.fixed,self.reader,self.allowed=prepare(SOURCE)
        ctx=patch.dict(sys.modules,{'luna_reparacion_segura':self.safe,'luna_recuperacion_datos':self.producer});ctx.start();self.addCleanup(ctx.stop)

    def seal(self,name,raw,day=None):
        p=self.root/name;p.write_bytes(raw)
        self.producer.guardar_diario(self.root,day or self.day)
        b=(day or self.day)/name
        self.assertEqual(b.read_bytes(),raw)
        self.assertEqual(b.with_name(name+'.sha256').read_bytes(),hashlib.sha256(raw).hexdigest().encode()+b'\n')
        return p,b

    def test_real_allowlist_not_expanded(self):
        self.assertEqual(set(self.allowed),{'memoria_privada.json','memoria_telegram.json','memoria_telegram_offset.json','rendimiento_proveedores.json','estado_busquedas.json'})
        name='recuerdos_luna.json';p,b=self.seal(name,b'{"recuerdos":[]}');p.unlink()
        for f in (self.original,self.previous,self.fixed):self.assertFalse(f(self.obj,name)[0])
        self.assertFalse(p.exists());self.assertTrue(b.is_file())

    def test_previous_candidate_restores_stale_offset(self):
        name='memoria_telegram_offset.json';p,b=self.seal(name,b'100')
        p.write_bytes(b'200');self.assertEqual(self.reader(p),200)
        # Simula ausencia posterior, no un reinicio o entrega real de Telegram.
        p.unlink();self.assertTrue(self.previous(self.obj,name)[0]);self.assertEqual(self.reader(p),100)
        p.unlink();self.assertFalse(self.fixed(self.obj,name)[0]);self.assertFalse(p.exists());self.assertEqual(b.read_bytes(),b'100')

    def test_other_four_names_restore_absence(self):
        for name in sorted(set(self.allowed)-{'memoria_telegram_offset.json'}):
            with self.subTest(name=name):
                p,b=self.seal(name,b'{}');p.unlink()
                self.assertTrue(self.fixed(self.obj,name)[0]);self.assertEqual(p.read_bytes(),b'{}')

    def test_invalid_active_and_altered_backup_preserved(self):
        name='memoria_telegram.json';p,b=self.seal(name,b'{}');p.write_bytes(b'invalido')
        self.assertFalse(self.fixed(self.obj,name)[0]);self.assertEqual(p.read_bytes(),b'invalido')
        p.unlink();b.write_bytes(b'{"alterado":true}');self.assertFalse(self.fixed(self.obj,name)[0]);self.assertFalse(p.exists())

    def test_cursor_valid_active_untouched(self):
        name='memoria_telegram_offset.json';p,b=self.seal(name,b'100');p.write_bytes(b'200')
        self.assertTrue(self.fixed(self.obj,name)[0]);self.assertEqual(self.reader(p),200)

    def test_json_valid_but_unusable_cursor_preserved(self):
        name='memoria_telegram_offset.json';p,b=self.seal(name,b'100')
        for raw in (b'-1',b'"100"',b'{}',b'true'):
            with self.subTest(raw=raw):
                p.write_bytes(raw);self.assertIsNone(self.reader(p))
                self.assertFalse(self.fixed(self.obj,name)[0]);self.assertEqual(p.read_bytes(),raw)
        self.assertEqual(b.read_bytes(),b'100')

    def test_ambiguous_anchor(self):
        with self.assertRaises(ValueError):candidate(ANCHOR+ANCHOR)

if __name__=='__main__':
    SOURCE=Path(sys.argv.pop(1)).resolve()
    unittest.main(verbosity=2)
