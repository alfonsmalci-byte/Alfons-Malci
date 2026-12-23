"""Read-only inventory of legacy entrypoints in the digest-pinned P1 archive.
No Luna imports or execution, no real environment or keys, no network.
"""
import ast
import unittest
from qa_legacy_provider_isolation import fixed_sources, LEGACY

def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return dotted(node.value) + "." + node.attr
    return ""

def inventory(source):
    tree = ast.parse(source)
    result = []
    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.scope = ["module"]
        def visit_FunctionDef(self, node):
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()
        visit_AsyncFunctionDef = visit_FunctionDef
        def visit_Call(self, node):
            name = dotted(node.func)
            if name in {"requests.post", "requests.get", "subprocess.Popen", "subprocess.run", "os.system", "cargar_env", "probar_y_limpiar_keys", "respuesta_inteligente", "sincronizar_nube"}:
                result.append((node.lineno, ".".join(self.scope), name))
            self.generic_visit(node)
    Visitor().visit(tree)
    return result

class EntryPoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = fixed_sources()
    def test_inventory_contains_known_bypasses(self):
        for file, function, call in ((LEGACY[0], "probar_y_limpiar_keys", "requests.post"), (LEGACY[1], "respuesta_inteligente", "requests.post"), (LEGACY[1], "sincronizar_nube", "subprocess.Popen")):
            self.assertTrue(any(scope.endswith("." + function) and name == call for _, scope, name in inventory(self.sources[file])))
    def test_no_explicit_imports_of_legacy_in_other_members(self):
        forbidden = {n[:-3] for n in LEGACY}
        for filename, source in self.sources.items():
            if filename in LEGACY:
                continue
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Import):
                    self.assertFalse(any(x.name.split(".")[0] in forbidden for x in node.names), filename)
                if isinstance(node, ast.ImportFrom):
                    self.assertNotIn((node.module or "").split(".")[0], forbidden, filename)
    def test_report_call_sites_and_main_guards(self):
        for filename in LEGACY:
            source = self.sources[filename]
            tree = ast.parse(source)
            guards = [n.lineno for n in tree.body if isinstance(n, ast.If) and "__name__" in ast.unparse(n.test) and "__main__" in ast.unparse(n.test)]
            rows = inventory(source)
            self.assertTrue(rows)
            print("LEGACY_ENTRYPOINT_INVENTORY", filename, "main_guards", guards, "calls", rows, flush=True)

if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(EntryPoints))
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("QA_LEGACY_ENTRYPOINT_INVENTORY_PASS", result.testsRun, flush=True)
