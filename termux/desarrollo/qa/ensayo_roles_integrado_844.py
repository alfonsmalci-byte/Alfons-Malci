"""QA del candidato .44 + validación de roles, separado del candidato fijo.
No instala en móvil, no publica paquetes, no toca datos reales.
Ejecutar únicamente en el namespace offline del workflow QA existente.
"""
import ast
import base64
import hashlib
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def replace_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError("ancla no única")
    return text.replace(anchor, replacement, 1)

TESTS = '''
class QAValidacionTurnosIntegrada(unittest.TestCase):
    def setUp(self):
        from telegram_luna import MemoriaChat
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name)
        self.p=self.root/"memoria_telegram.json"
        self.cls=MemoriaChat

    def test_historial_normal_unicode_y_turno_suelto(self):
        raw='{"1":[{"role":"user","content":"Mirë, ¿qué tal?"}]}'
        self.p.write_text(raw,encoding="utf-8")
        a=self.cls(self.p)
        a.agregar(1,"Ciao","Bună")
        self.assertEqual([m["content"] for m in a.obtener(1)],
                         ["Mirë, ¿qué tal?","Ciao","Bună"])

    def test_escritura_rechaza_turnos_invalidos_sin_pisar(self):
        a=self.cls(self.p)
        a.agregar(1,"uno","respuesta")
        for m in ({}, {"role":"system","content":"sintetico"},
                  {"role":"user","content":["sintetico"]},
                  {"role":"assistant"}):
            raw=json.dumps({"1":[m]}).encode()
            self.p.write_bytes(raw)
            with self.assertRaises(ValueError):
                a.agregar(1,"nuevo","respuesta")
            self.assertEqual(self.p.read_bytes(),raw)

    def test_auditoria_y_recuperacion_preservan_original(self):
        import test_automejora_luna as testmod
        testmod._crear_raiz(self.root)
        cls=next(c for c in vars(testmod).values() if isinstance(c,type) and hasattr(c,"test_memoria_corrupta_vuelve_a_copia_valida"))
        obj=cls("test_memoria_corrupta_vuelve_a_copia_valida")._sistema(self.root)
        a=self.cls(self.p)
        a.agregar(1,"conservar","respuesta")
        good=self.p.read_bytes()
        obj.snapshot_memoria()
        raw=b'{"1":[{"role":"tool","content":"sintetico"}]}'
        self.p.write_bytes(raw)
        findings=[h for h in obj.inspeccionar() if h.detalle.startswith(self.p.name+":")]
        self.assertEqual(len(findings),1)
        self.assertTrue(obj._restaurar_memoria(self.p.name)[0])
        self.assertEqual(self.p.read_bytes(),good)
        self.assertTrue(any(f.read_bytes()==raw for f in obj.backups.glob("corrupto-*")))
        self.assertEqual(a.obtener(1)[0]["content"],"conservar")
'''

def main(parent):
    q=parent/"qa"
    entrega=runpy.run_path(str(q/"ensayo_entrega_memoria_844.py"))
    package,_,_=entrega["delta"](parent)
    assert sha(package.encode())=="72114a4d866c6c8f9c1e0506cf4090b0eba697da7f5b5cf03e2e677d6a1b8594"
    raw=base64.b64decode((parent/"fuente-candidata-8.0.44.tar.gz.b64").read_bytes().strip(),validate=True)
    assert sha(raw)=="b5fc1741716c07ee392584ab80ae781c63e7f6683fd7741d90a2f0efbef71bb8"
    lab=parent/"roles-integradas"
    lab.mkdir(mode=0o700)
    for n in ("source","candidate","qa"):
        shutil.copytree(parent/n,lab/n,ignore=shutil.ignore_patterns("__pycache__"))
    home=lab/"home"
    home.mkdir(mode=0o700)
    env=dict(os.environ,HOME=str(home))
    p=lab/"candidate"/"luna_reparacion_segura.py"
    transform=runpy.run_path(str(q/"test_memoria_roles_844.py"))["candidate"]
    changed=transform(p.read_text(encoding="utf-8"))
    ast.parse(changed)
    p.write_text(changed,encoding="utf-8")
    tests=lab/"candidate"/"test_memoria_exclusion_luna.py"
    changed=replace_once(tests.read_text(encoding="utf-8"),'if __name__=="__main__":unittest.main()',TESTS+'\nif __name__=="__main__":unittest.main()')
    ast.parse(changed)
    tests.write_text(changed,encoding="utf-8")
    # No modificar el candidato anterior; solo esta copia adicional.
    def run(*args):
        subprocess.run([sys.executable,*args],cwd=lab/"candidate",env=env,check=True)
    run("-I",str(q/"test_memoria_roles_844.py"))
    run("-m","unittest","discover","-v")
    run("-I",str(q/"ensayo_entrega_memoria_844.py"),"install",str(lab))
    # Ejecutar la misma prueba de reversión sobre los nuevos bytes, sin
    # reemplazar los hashes fijados ni el ensayo previo.
    os.environ["HOME"]=str(home)
    package,_,old=entrega["delta"](lab)
    nuevo_sha=sha(package.encode())
    assert nuevo_sha!="72114a4d866c6c8f9c1e0506cf4090b0eba697da7f5b5cf03e2e677d6a1b8594"
    assert (lab/"candidato-8.0.44.txt").read_text(encoding="utf-8")==package
    case=runpy.run_path(str(q/"ensayo_reversion_844.py"))["case"]
    case(lab,package,old,1)
    case(lab,package,old,2)
    print("QA_ROLES_INTEGRATED_PASS copia separada, sin aceptación móvil",flush=True)

if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
