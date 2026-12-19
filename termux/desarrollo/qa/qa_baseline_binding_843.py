"""P1 QA: bind restoration to the exact baseline bytes tested in a private copy.

Uses the complete pinned 8.0.43 archive. No live Termux, release, network,
update-engine change, or new transaction engine. This closes a prerequisite
of the existing bound journal; the durable recovery/admission remains separate.
"""
import base64
import hashlib
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

SOURCE_SHA = "2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d"
MODULE_SHA = "8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd"
PREPARER_BLOB = "88c73d8c9140c860e58fbcad7cc8aee814dc26e4"

# Replace exactly the existing method, retaining the existing repair function.
# The same verified private staging directory is the source of the write.
METHOD = '''    def restaurar_codigo(self) -> tuple[bool, str]:
        manifiesto = leer_json(self.baseline / "manifest.json", {})
        if not self._baseline_valida():
            return False, "no existe una última versión buena válida"
        if leer_json(self.baseline / "manifest.json", {}) != manifiesto:
            return False, "el manifiesto cambió durante la comprobación; sin restauración"
        archivos = manifiesto.get("files") if isinstance(manifiesto, dict) else None
        if not isinstance(archivos, dict) or not archivos:
            return False, "manifiesto de restauración inválido"
        nombres = []
        for n, esperado in archivos.items():
            if not isinstance(n, str) or not self._relativa_segura(n):
                return False, "ruta de restauración no autorizada"
            if not self._solo_codigo(n) or Path(n).name.startswith("test_"):
                continue
            if (not isinstance(esperado, str) or len(esperado) != 64
                    or any(c not in "0123456789abcdef" for c in esperado)):
                return False, "huella de restauración inválida"
            nombres.append(n)
        if not nombres:
            return False, "sin código autorizado para restaurar"

        def coincide(raiz):
            for nombre in nombres:
                ruta = ruta_segura(raiz, nombre)
                if not ruta.is_file() or sha256(ruta) != archivos[nombre]:
                    return False
            return True

        try:
            with tempfile.TemporaryDirectory(prefix="luna-ensayo-") as temporal:
                candidato = Path(temporal)
                for nombre, origen in self._archivos_codigo():
                    destino = ruta_segura(candidato, nombre)
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(origen, destino)
                for nombre in nombres:
                    destino = ruta_segura(candidato, nombre)
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ruta_segura(self.baseline, nombre), destino)
                if not coincide(candidato):
                    return False, "la copia no coincide con el manifiesto; sin restauración"
                ok, detalle = self.verificar_directorio(candidato, con_pruebas=True)
                if ok is not True:
                    self._evento("restauracion_rechazada", "La copia no supera las pruebas vigentes")
                    return False, "La copia anterior falla las pruebas actuales; no se modificó el código vivo."
                if not coincide(candidato):
                    return False, "la copia cambió durante el ensayo; sin restauración"

                def verificar_vivo():
                    ok, detalle = self.verificar_directorio(self.root, con_pruebas=True)
                    if ok is not True or not coincide(self.root):
                        return False, "la reparación viva no supera la verificación vinculada"
                    return True, detalle

                ok, detalle = aplicar_restauracion(self.root, candidato, nombres, self.backups,
                    verificar_vivo)
        except (OSError, ValueError) as exc:
            ok, detalle = False, "restauración rechazada: " + type(exc).__name__
        self._evento("restauracion_codigo", f"ok={ok}; {detalle}")
        return ok, detalle

'''


def digest(b):
    return hashlib.sha256(b).hexdigest()


def prepare(lab, qa):
    preparer = qa / "qa_prepare_product_lock_843.py"
    raw = preparer.read_bytes()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == PREPARER_BLOB
    prep = runpy.run_path(str(preparer))
    archive = base64.b64decode(b"".join((lab/"source.b64").read_bytes().split()), validate=True)
    files = prep["read_archive"](archive, SOURCE_SHA, 112, 900876)
    for dirname in ("source", "candidate"):
        root = lab / dirname
        root.mkdir(mode=0o700)
        for name, data in files.items():
            with (root/name).open("xb") as f:
                f.write(data)
    assert digest(files["automejora_luna.py"]) == MODULE_SHA
    p = lab/"candidate"/"automejora_luna.py"
    s = p.read_text(encoding="utf-8")
    a = "    def restaurar_codigo(self) -> tuple[bool, str]:\n"
    b = "    def _baseline_contiene(self, nombre: str) -> bool:\n"
    assert s.count(a) == s.count(b) == 1
    start, end = s.index(a), s.index(b)
    assert start < end
    original = s[start:end]
    assert "aplicar_restauracion(self.root,self.baseline,nombres,self.backups," in original
    patched = s[:start] + METHOD + s[end:]
    compile(patched, p.name, "exec")
    p.write_text(patched, encoding="utf-8")
    v = lab/"candidate"/"sabiduria_luna.py"
    s = v.read_text(encoding="utf-8")
    assert s.count('NUCLEO_VERSION = "8.0.43"') == 1
    v.write_text(s.replace('NUCLEO_VERSION = "8.0.43"', 'NUCLEO_VERSION = "8.0.44"', 1), encoding="utf-8")
    assert {n for n, data in files.items() if (lab/"candidate"/n).read_bytes() != data} == {
        "automejora_luna.py", "sabiduria_luna.py"}
    print("QA_BASELINE_BINDING_CANDIDATE_SHA256", digest(p.read_bytes()), flush=True)


class QA(unittest.TestCase):
    def setUp(self):
        import automejora_luna as m
        import json
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.name = "luna_reparacion_segura.py"
        self.live = self.root/self.name
        self.good = b"value = 1\n"
        self.old = b"value = 2\n"
        self.other = b"value = 3\n"
        self.live.write_bytes(self.old)
        self.private = self.root/"memoria_telegram.json"
        self.private.write_bytes(b'{"synthetic":[]}')
        self.obj = m.SistemaAutomejora.__new__(m.SistemaAutomejora)
        self.obj.root = self.root
        self.obj.baseline = self.root/".luna_last_good"
        self.obj.backups = self.root/".luna_backups"/"automejora"
        self.obj.baseline.mkdir()
        self.base = self.obj.baseline/self.name
        self.base.write_bytes(self.good)
        self.manifest = self.obj.baseline/"manifest.json"
        self.manifest.write_text(json.dumps({"files": {self.name: digest(self.good)}}))
        self.obj._archivos_codigo = lambda: [(self.name, self.live)]
        self.obj._evento = lambda *a: None
        self.assertTrue(self.obj._baseline_valida())

    def assert_private(self):
        self.assertEqual(self.private.read_bytes(), b'{"synthetic":[]}')

    def test_baseline_changes_after_rehearsal(self):
        def verify(path, **kw):
            if path != self.root:
                self.assertEqual((path/self.name).read_bytes(), self.good)
                self.base.write_bytes(self.other)
            return True, "synthetic callback"
        self.obj.verificar_directorio = verify
        ok, detail = self.obj.restaurar_codigo()
        self.assertTrue(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.good)
        self.assertEqual(self.base.read_bytes(), self.other)
        self.assert_private()

    def test_staged_bytes_change_during_rehearsal(self):
        def verify(path, **kw):
            if path != self.root:
                (path/self.name).write_bytes(self.other)
            return True, "synthetic callback"
        self.obj.verificar_directorio = verify
        ok, detail = self.obj.restaurar_codigo()
        self.assertFalse(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.old)
        self.assert_private()

    def test_baseline_changes_after_initial_validation(self):
        validate = self.obj._baseline_valida
        def changed():
            ok = validate()
            self.base.write_bytes(self.other)
            return ok
        self.obj._baseline_valida = changed
        self.obj.verificar_directorio = lambda *a, **k: (True, "synthetic callback")
        ok, detail = self.obj.restaurar_codigo()
        self.assertFalse(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.old)
        self.assert_private()

    def test_manifest_and_baseline_change_after_initial_validation(self):
        import json
        validate = self.obj._baseline_valida
        def changed():
            ok = validate()
            self.base.write_bytes(self.other)
            self.manifest.write_text(json.dumps({"files": {self.name: digest(self.other)}}))
            return ok
        self.obj._baseline_valida = changed
        self.obj.verificar_directorio = lambda *a, **k: (True, "synthetic callback")
        ok, detail = self.obj.restaurar_codigo()
        self.assertFalse(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.old)
        self.assert_private()

    def test_valid_baseline_restored_and_backup_preserved(self):
        self.obj.verificar_directorio = lambda *a, **k: (True, "synthetic callback")
        ok, detail = self.obj.restaurar_codigo()
        self.assertTrue(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.good)
        self.assertEqual(next(self.obj.backups.glob("*/original/"+self.name)).read_bytes(), self.old)
        self.assert_private()

    def test_failed_live_verification_rolls_back(self):
        self.obj.verificar_directorio = lambda path, **k: (path != self.root, "synthetic callback")
        ok, detail = self.obj.restaurar_codigo()
        self.assertFalse(ok, detail)
        self.assertEqual(self.live.read_bytes(), self.old)
        self.assert_private()


def test(root, baseline):
    sys.path.insert(0, str(root))
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(QA))
    expected = {"test_baseline_changes_after_rehearsal", "test_staged_bytes_change_during_rehearsal",
                "test_baseline_changes_after_initial_validation",
                "test_manifest_and_baseline_change_after_initial_validation"} if baseline else set()
    actual = {case._testMethodName for case, _ in result.failures}
    assert result.testsRun == 6 and not result.errors and actual == expected, (actual, expected, result.errors)
    print("QA_BASELINE_BINDING_" + ("REPRODUCED" if baseline else "CANDIDATE_PASS"), flush=True)


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "prepare":
        prepare(Path(sys.argv[2]), Path(sys.argv[3]))
    elif action in ("baseline", "candidate"):
        test(Path(sys.argv[2]), action == "baseline")
    else:
        raise SystemExit("unknown QA action")
