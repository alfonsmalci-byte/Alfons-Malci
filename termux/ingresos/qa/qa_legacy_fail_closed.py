"""QA only: inspect fixed .43 legacy entrypoints and test inert compatibility stubs.
No credentials, live services, network or production changes.
"""
import ast
import contextlib
import io
import unittest
from qa_legacy_provider_isolation import fixed_sources, LEGACY

AUTO = '''"""Legacy compatibility interface: use the authorized Luna motor."""
def cargar_env():
    raise RuntimeError("Ruta heredada deshabilitada; utilizar configuración autorizada.")

def probar_y_limpiar_keys():
    return dict.fromkeys(("GROQ", "GEMINI", "OPENROUTER", "CEREBRAS"), False)

def agregar_nueva_key(proveedor, nueva_clave):
    raise RuntimeError("Ruta heredada deshabilitada; utilizar configuración autorizada.")

if __name__ == "__main__":
    print("Ruta heredada deshabilitada; utilizar el motor único de Luna.")
    raise SystemExit(78)
'''
MASTER = '''"""Legacy compatibility interface: use the authorized Luna motor."""
def sincronizar_nube():
    return False

def respuesta_inteligente(prompt, tipo="texto"):
    return "Ruta heredada no autorizada; utilizar el motor único de Luna.", "NINGUNO"
'''

def signatures(source):
    return {n.name: ast.dump(n.args, include_attributes=False)
            for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}

def load(source, name):
    scope = {"__name__": name}
    exec(compile(source, "<qa-only-stub>", "exec"), scope)
    return scope

class LegacyFailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = fixed_sources()

    def test_baseline_import_loads_environment(self):
        tree = ast.parse(self.sources[LEGACY[1]])
        self.assertTrue(any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                            and isinstance(n.value.func, ast.Name)
                            and n.value.func.id == "load_dotenv" for n in tree.body))

    def test_baseline_key_writer_direct_truncation(self):
        tree = ast.parse(self.sources[LEGACY[0]])
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
                  and n.name == "agregar_nueva_key")
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
        self.assertTrue(any(isinstance(n.func, ast.Name) and n.func.id == "open"
                            and len(n.args) >= 2 and isinstance(n.args[1], ast.Constant)
                            and n.args[1].value == "w" for n in calls))
        self.assertFalse(any(isinstance(n.func, ast.Attribute)
                             and n.func.attr in {"replace","fsync","flock"} for n in calls))

    def test_signature_compatibility(self):
        for name, stub in zip(LEGACY, (AUTO, MASTER)):
            self.assertEqual(signatures(self.sources[name]), signatures(stub))
            self.assertFalse(any(isinstance(n, (ast.Import, ast.ImportFrom))
                                 for n in ast.walk(ast.parse(stub))))

    def test_import_and_functions_fail_closed(self):
        a, b = load(AUTO, "qa_auto"), load(MASTER, "qa_master")
        self.assertEqual(a["probar_y_limpiar_keys"](),
                         dict.fromkeys(("GROQ","GEMINI","OPENROUTER","CEREBRAS"),False))
        for call, args in (("cargar_env", ()), ("agregar_nueva_key", ("SYNTHETIC","dummy"))):
            with self.assertRaises(RuntimeError) as err:
                a[call](*args)
            self.assertNotIn("dummy", str(err.exception))
        self.assertIs(b["sincronizar_nube"](), False)
        self.assertEqual(b["respuesta_inteligente"]("dummy")[1], "NINGUNO")

    def test_cli_explicit_failure(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:
                load(AUTO, "__main__")
        self.assertEqual(err.exception.code, 78)
        self.assertIn("deshabilitada", out.getvalue())
        self.assertNotIn("Operativo", out.getvalue())

if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LegacyFailClosed))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("QA_LEGACY_IMPORT_KEY_WRITE_AND_CLI_FAIL_CLOSED_PASS", result.testsRun, flush=True)
