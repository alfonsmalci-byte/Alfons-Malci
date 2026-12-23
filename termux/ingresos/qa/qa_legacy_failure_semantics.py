"""QA only: reproduce false-success ambiguity on the installed inert legacy stubs.
Compare explicit refusal exceptions; no changes to Luna, services, files or network.
"""
import ast
import contextlib
import hashlib
import io
import pathlib
import sys
import unittest

from qa_legacy_fail_closed import AUTO, MASTER, signatures, load

EXPECTED = (
    "640319cd6f4c31bb1e9f89c58d9a129813d6db8ae7f97926b9bd3c04a094c1a0",
    "a1d5b351bf358280958605b11d73502df7978ce12d40111e4fd3c4346c13e26b",
)
NAMES = ("luna_auto_updater.py", "luna_master_system.py")

class ExplicitRefusal(ast.NodeTransformer):
    def visit_Return(self, node):
        return ast.copy_location(ast.Raise(
            exc=ast.Call(func=ast.Name(id="RuntimeError", ctx=ast.Load()),
                         args=[ast.Constant("Ruta heredada deshabilitada; utilizar el motor autorizado.")],
                         keywords=[]), cause=None), node)

def candidate(source):
    tree = ExplicitRefusal().visit(ast.parse(source))
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"

def sources(root):
    result = []
    for name, digest, donor in zip(NAMES, EXPECTED, (AUTO, MASTER)):
        data = (root / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name
        assert data.decode() == donor.rstrip("\n") + "\n", name
        result.append(data.decode())
    return result

class FailureSemantics(unittest.TestCase):
    def test_existing_probe_dictionary_is_truthy_despite_total_failure(self):
        old = load(BASE[0], "qa_old")
        result = old["probar_y_limpiar_keys"]()
        self.assertTrue(bool(result))
        self.assertFalse(any(result.values()))

    def test_existing_reply_tuple_can_be_mistaken_for_generated_content(self):
        old = load(BASE[1], "qa_old")
        result = old["respuesta_inteligente"]("synthetic")
        self.assertTrue(bool(result))
        reply, provider = result
        self.assertTrue(bool(reply))
        self.assertEqual(provider, "NINGUNO")

    def test_candidate_signatures_and_no_imports(self):
        for old in BASE:
            new = candidate(old)
            self.assertEqual(signatures(old), signatures(new))
            self.assertFalse(any(isinstance(n, (ast.Import, ast.ImportFrom))
                                 for n in ast.walk(ast.parse(new))))

    def test_candidate_never_returns_false_success(self):
        a, b = [load(candidate(s), "qa_explicit") for s in BASE]
        for fn, args in (
            (a["cargar_env"], ()),
            (a["probar_y_limpiar_keys"], ()),
            (a["agregar_nueva_key"], ("synthetic", "private-test-value")),
            (b["sincronizar_nube"], ()),
            (b["respuesta_inteligente"], ("private-test-value",)),
            (b["respuesta_inteligente"], ("private-test-value", "vision")),
        ):
            with self.subTest(fn=fn.__name__):
                with self.assertRaises(RuntimeError) as err:
                    fn(*args)
                self.assertNotIn("private-test-value", str(err.exception))

    def test_candidate_does_not_reach_synthetic_success_action(self):
        a, b = [load(candidate(s), "qa_explicit") for s in BASE]
        effects = []
        def check_keys():
            if a["probar_y_limpiar_keys"]():
                effects.append("keys accepted")
        def check_reply():
            reply, provider = b["respuesta_inteligente"]("synthetic")
            if reply:
                effects.append("generated reply")
        for caller in (check_keys, check_reply):
            with self.assertRaises(RuntimeError):
                caller()
        self.assertEqual(effects, [])

    def test_cli_retains_explicit_failure(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:
                load(candidate(BASE[0]), "__main__")
        self.assertEqual(err.exception.code, 78)
        self.assertIn("deshabilitada", out.getvalue())

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass only the isolated installed candidate directory")
    BASE = sources(pathlib.Path(sys.argv[1]))
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(FailureSemantics))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("QA_LEGACY_FALSE_SUCCESS_AND_EXPLICIT_REFUSAL_PASS", result.testsRun, flush=True)
