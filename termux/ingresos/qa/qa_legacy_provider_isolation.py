"""QA only: reproduce legacy transport bypasses on fixed .43 source.
No imports of Luna modules, credentials, actual requests, subprocesses or edits.
Candidate refusals are experimental, not installed or distributed.
"""
import ast
import base64
import hashlib
import io
import pathlib
import tarfile
import unittest
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "termux/desarrollo/fuente-8.0.43.tar.gz.b64"
EXPECTED = "2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d"
LEGACY = ("luna_auto_updater.py", "luna_master_system.py")
PROBES = ("GROQ", "GEMINI", "OPENROUTER", "CEREBRAS")


def fixed_sources():
    raw = base64.b64decode(ARCHIVE.read_bytes().strip(), validate=True)
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Unexpected source digest")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        members = archive.getmembers()
        assert len(members) == len({m.name for m in members}) == 112
        assert all(m.isfile() and pathlib.PurePosixPath(m.name).name == m.name
                   and m.name.endswith(".py") for m in members)
        assert sum(m.size for m in members) < 10_000_000
        return {m.name: archive.extractfile(m).read().decode("utf-8") for m in members}


def method(source, name, env):
    nodes = [n for n in ast.parse(source).body
             if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(nodes) == 1, name
    module = ast.Module(body=nodes, type_ignores=[])
    scope = dict(env)
    exec(compile(module, "<pinned-legacy-function>", "exec"), scope)
    return scope[name]


# Candidate fail-closed interfaces. Not a change to the actual updater or router.
# Preserve return types; no second router and no unattended synchronization.
def candidate_probar_y_limpiar_keys():
    return dict.fromkeys(PROBES, False)


def candidate_respuesta_inteligente(prompt, tipo="texto"):
    return "Ruta heredada no autorizada; utilizar el motor único de Luna.", "NINGUNO"


def candidate_sincronizar_nube():
    return False


class LegacyIsolationQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = fixed_sources()

    def setUp(self):
        self.posts = []
        self.processes = []
        self.loads = 0

    def env(self, variables):
        def post(url, **kwargs):
            self.posts.append((url, kwargs.get("json", {}).get("model")))
            return SimpleNamespace(status_code=200,
                                   json=lambda: {"choices":[{"message":{"content":"synthetic"}}],
                                                 "candidates":[{"content":{"parts":[{"text":"synthetic"}]}}]})

        def popen(command, **kwargs):
            self.processes.append((command, kwargs.get("shell")))
            return SimpleNamespace()

        def load():
            self.loads += 1

        return {"os": SimpleNamespace(getenv=lambda k: variables.get(k),
                                      path=SimpleNamespace(exists=lambda p: p == "synthetic-key-path")),
                "requests": SimpleNamespace(post=post),
                "subprocess": SimpleNamespace(Popen=popen),
                "cargar_env": load}

    def test_baseline_probe_bypasses_free_routing(self):
        env = self.env({p+"_API_KEY":"synthetic" for p in PROBES})
        result = method(self.sources[LEGACY[0]], "probar_y_limpiar_keys", env)()
        self.assertEqual(result, dict.fromkeys(PROBES, True))
        self.assertEqual(self.loads, 1)
        self.assertEqual(len(self.posts), 4)
        self.assertIn(("https://api.groq.com/openai/v1/chat/completions",
                       "llama-3.3-70b-versatile"), self.posts)
        self.assertIn(("https://openrouter.ai/api/v1/chat/completions", "auto"), self.posts)

    def test_baseline_direct_paid_candidates(self):
        for provider, model in (("DEEPSEEK","deepseek-chat"),("OPENAI","gpt-4o-mini"),
                                ("OPENROUTER","auto"),("GROQ","llama-3.3-70b-versatile")):
            with self.subTest(provider=provider):
                self.posts.clear()
                env = self.env({provider+"_API_KEY":"synthetic"})
                result = method(self.sources[LEGACY[1]], "respuesta_inteligente", env)("synthetic")
                self.assertEqual(result, ("synthetic", provider))
                self.assertEqual(len(self.posts), 1)
                self.assertEqual(self.posts[0][1], model)

    def test_baseline_sync_attempts_env_and_no_completion_check(self):
        env = self.env({"LUNA_CLOUD_HOST":"synthetic-host", "LUNA_CLOUD_USER":"synthetic-user",
                        "LUNA_CLOUD_KEY":"synthetic-key-path"})
        self.assertIs(method(self.sources[LEGACY[1]], "sincronizar_nube", env)(), True)
        self.assertEqual(len(self.processes), 1)
        command, shell = self.processes[0]
        self.assertIn("~/luna/.env", command)
        self.assertIs(shell, True)

    def test_static_references_in_pinned_archive(self):
        # This is NOT a complete call graph or device/service inventory.
        other = {name: text for name, text in self.sources.items() if name not in LEGACY}
        refs = [name for name, text in other.items()
                if any(path[:-3] in text for path in LEGACY)]
        self.assertEqual(refs, [])

    def test_experimental_probe_refusal(self):
        self.assertEqual(candidate_probar_y_limpiar_keys(), dict.fromkeys(PROBES, False))
        self.assertEqual(self.loads, 0)
        self.assertEqual(self.posts, [])

    def test_experimental_response_refusal(self):
        for mode in ("texto","vision","codigo"):
            message, provider = candidate_respuesta_inteligente("synthetic", mode)
            self.assertEqual(provider, "NINGUNO")
            self.assertIn("no autorizada", message)
        self.assertEqual(self.posts, [])

    def test_experimental_sync_refusal(self):
        self.assertIs(candidate_sincronizar_nube(), False)
        self.assertEqual(self.processes, [])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LegacyIsolationQA)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("QA_LEGACY_TRANSPORT_BYPASSES_REPRODUCED_AND_REFUSAL_PROTOTYPE_PASS",
          result.testsRun, flush=True)
