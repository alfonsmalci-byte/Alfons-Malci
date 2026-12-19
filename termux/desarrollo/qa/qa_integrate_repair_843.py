"""QA only: compose already reviewed .43 repair candidates in a private copy.

No service changes, journal, update engine or release. The common local
consumer lock protects both mutation paths; a fresh analyzer result is
required for quarantine. Never run this script on a live installation.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

AUTO_SHA = "8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd"
REPAIR_SHA = "e2e77d22744005df8ae111952da67fe1fb877385e1ea69cdca74b5b0b064b5ce"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def literals(path, names):
    found = {}
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in names:
                if target.id in found:
                    raise ValueError("duplicate QA anchor")
                value = ast.literal_eval(node.value)
                if not isinstance(value, str) or not value:
                    raise ValueError("invalid QA anchor")
                found[target.id] = value
    if set(found) != set(names):
        raise ValueError("missing QA anchors")
    return found

def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError("source anchor not unique")
    return data.replace(old, new, 1)

WRAPPER = '''    def _cuarentenar_codigo(self, nombre: str) -> tuple[bool, str]:
        if not self._relativa_segura(nombre) or not self._solo_codigo(nombre):
            return False, "ruta o tipo no autorizado; no se movió"
        try:
            lease = abrir_lock_telegram(self.root / ".luna_telegram.lock", crear=True)
        except (OSError, ValueError):
            return False, "cuarentena aplazada: bloqueo Telegram ocupado o inseguro"
        with lease:
            if self._baseline_contiene(nombre):
                return False, "archivo conocido; requiere restauración verificada"
            # Do not trust a stale error from a previous inspection.
            try:
                archivo = ruta_segura(self.root, nombre)
                if not archivo.is_file() or archivo.is_symlink() or archivo.stat().st_nlink != 1:
                    return False, "archivo ausente o inseguro; no se movió"
                resultado = MotorPoliglota(self.root, ejecutor=self.ejecutor).analizar_archivo(archivo)
                invalido = resultado.ruta == nombre and resultado.estado == "error"
            except Exception:
                return False, "no se confirmó que el archivo siga inválido"
            if not invalido:
                return False, "no se confirmó que el archivo siga inválido"
            return self._cuarentenar_codigo_sin_consumidor(nombre)

'''

def stage(lab):
    root, q = lab / "candidate", lab / "qa"
    # This lab was constructed by the previous pinned prepare script.
    if not (lab / "source").is_dir() or not (lab / "source.b64").is_file():
        raise ValueError("not a prepared lab")
    a, r = root / "automejora_luna.py", root / "luna_reparacion_segura.py"
    auto, repair = a.read_bytes(), r.read_bytes()
    if digest(auto) != AUTO_SHA or digest(repair) != REPAIR_SHA:
        raise ValueError("unexpected source revision")
    g = literals(q / "qa_restore_consumer_guard_843.py",
                 {"ORIGINAL_CALL", "CANDIDATE_HELPER"})
    c = literals(q / "qa_quarantine_843.py", {"ORIGINAL", "CANDIDATE"})
    auto = auto.decode()
    auto = replace_once(auto,
        "from luna_reparacion_segura import BASES,revisar_sqlite,lock_obsoleto,aplicar_restauracion,ruta_segura",
        "from luna_reparacion_segura import BASES,revisar_sqlite,lock_obsoleto,aplicar_restauracion_exclusiva,ruta_segura,abrir_lock_telegram")
    auto = replace_once(auto, g["ORIGINAL_CALL"], replace_once(g["ORIGINAL_CALL"], "aplicar_restauracion(", "aplicar_restauracion_exclusiva("))
    body = replace_once(c["CANDIDATE"], "def _cuarentenar_codigo(", "def _cuarentenar_codigo_sin_consumidor(")
    auto = replace_once(auto, c["ORIGINAL"], WRAPPER + body)
    repair = repair.decode() + "\n\n" + g["CANDIDATE_HELPER"] + "\n"
    compile(auto, str(a), "exec")
    compile(repair, str(r), "exec")
    a.write_text(auto, encoding="utf-8")
    r.write_text(repair, encoding="utf-8")
    print("QA_COMPOSED_REPAIR", digest(a.read_bytes()), digest(r.read_bytes()))

# Exercise actual coordinator methods, not a copied implementation.
HOLD = """import fcntl, os, sys
fd=os.open(sys.argv[1], os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW, 0o600)
fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
print('ready', flush=True)
sys.stdin.read(1)
os.close(fd)
"""
PROBE = """import fcntl, os, sys
fd=os.open(sys.argv[1],os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
try:
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(3)
finally:
    os.close(fd)
"""
MODULE = None

class CoordinatorQA(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="luna-coordinator-qa-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "live"
        self.root.mkdir(mode=0o700)
        cls = next(c for c in vars(MODULE).values() if isinstance(c, type)
                   and c.__module__ == MODULE.__name__
                   and hasattr(c, "restaurar_codigo") and hasattr(c, "_cuarentenar_codigo"))
        self.obj = cls.__new__(cls)
        self.obj.root = self.root
        self.obj.backups = self.root / "backups"
        self.obj.baseline = self.root / "baseline"
        self.obj.baseline.mkdir(mode=0o700)
        self.obj.ejecutor = subprocess.run
        self.obj._evento = lambda *a: None
        self.obj._baseline_valida = lambda: True
        self.obj._archivos_codigo = lambda: [("luna.py", self.root / "luna.py")]
        self.file = self.root / "luna.py"
        self.file.write_text("x=1\n")
        (self.obj.baseline / "luna.py").write_text("x=2\n")
        (self.obj.baseline / "manifest.json").write_text(json.dumps({"files":{"luna.py":"synthetic"}}))
        self.memory = self.root / "memory.json"
        self.memory.write_text("synthetic")
        self.lock = self.root / ".luna_telegram.lock"
        self.live_checks = []
        self.fail_live = False
        def verify(path, con_pruebas=True):
            if path == self.root:
                self.live_checks.append(self.probe())
                return (not self.fail_live, "synthetic verification")
            return True, "synthetic preflight"
        self.obj.verificar_directorio = verify

    def tearDown(self):
        self.assertEqual(self.memory.read_text(), "synthetic")

    def probe(self):
        return subprocess.run([sys.executable, "-c", PROBE, str(self.lock)], timeout=4).returncode

    def hold(self):
        import select
        p = subprocess.Popen([sys.executable, "-c", HOLD, str(self.lock)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def cleanup():
            p.stdin.close()
            try: p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait(timeout=4)
            p.stdout.close()
        self.addCleanup(cleanup)
        self.assertTrue(select.select([p.stdout], [], [], 4)[0])
        self.assertEqual(p.stdout.readline().strip(), "ready")

    def test_restore_with_consumer_is_deferred(self):
        self.hold()
        self.assertFalse(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.file.read_text(), "x=1\n")
        self.assertEqual(self.live_checks, [])
        self.assertFalse(self.obj.backups.exists())

    def test_restore_holds_lock_during_live_verification(self):
        self.assertTrue(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.file.read_text(), "x=2\n")
        self.assertEqual(self.live_checks, [3])
        self.assertEqual(self.probe(), 0)
        self.assertEqual(next(self.obj.backups.glob("*/original/luna.py")).read_text(), "x=1\n")

    def test_failed_live_verification_reverts(self):
        self.fail_live = True
        self.assertFalse(self.obj.restaurar_codigo()[0])
        self.assertEqual(self.live_checks, [3])
        self.assertEqual(self.file.read_text(), "x=1\n")
        self.assertEqual(self.probe(), 0)

    def test_quarantine_with_consumer_is_deferred(self):
        new = self.root / "nuevo.sql"; new.write_text("SELECT (")
        self.hold()
        self.assertFalse(self.obj._cuarentenar_codigo("nuevo.sql")[0])
        self.assertEqual(new.read_text(), "SELECT (")
        self.assertFalse(self.obj.backups.exists())

    def test_stale_finding_does_not_move_valid_file(self):
        new = self.root / "nuevo.sql"; new.write_text("SELECT 1;")
        self.assertFalse(self.obj._cuarentenar_codigo("nuevo.sql")[0])
        self.assertEqual(new.read_text(), "SELECT 1;")
        self.assertFalse(self.obj.backups.exists())

    def test_balanced_invalid_sql_is_not_proven_by_structure_checker(self):
        # The first CI attempt exposed this known limitation in .43:
        # SQL structural validation is not a full grammar parser.
        # Keep the original inputs and prove the conservative behavior.
        import sqlite3
        new = self.root / "nuevo.sql"
        with sqlite3.connect(":memory:") as db:
            for data in ("CREATE TABLE ;", "SELECT FROM ;"):
                with self.subTest(data=data):
                    with self.assertRaises(sqlite3.OperationalError):
                        db.execute("EXPLAIN " + data)
                    new.write_text(data)
                    ok, reason = self.obj._cuarentenar_codigo("nuevo.sql")
                    self.assertFalse(ok, reason)
                    self.assertEqual(new.read_text(), data)
        self.assertFalse(self.obj.backups.exists())

    def test_known_file_cannot_be_quarantined(self):
        self.assertFalse(self.obj._cuarentenar_codigo("luna.py")[0])
        self.assertEqual(self.file.read_text(), "x=1\n")

    def test_quarantine_preserves_both_invalid_files(self):
        new = self.root / "nuevo.sql"
        for data in ("SELECT (", "SELECT ]"):
            new.write_text(data)
            ok, reason = self.obj._cuarentenar_codigo("nuevo.sql")
            self.assertTrue(ok, reason)
            self.assertFalse(new.exists())
        self.assertEqual(sorted(p.read_text() for p in self.obj.backups.glob("cuarentena-*/nuevo.sql")),
                         ["SELECT (", "SELECT ]"])
        self.assertEqual(self.probe(), 0)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("stage","test"))
    p.add_argument("lab", type=Path)
    a = p.parse_args()
    if a.mode == "stage":
        stage(a.lab)
    else:
        sys.path.insert(0,str(a.lab/"candidate"))
        import automejora_luna as MODULE
        unittest.main(argv=[__file__], verbosity=2)
