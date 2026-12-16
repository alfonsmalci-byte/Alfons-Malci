"""Contrasta avisos de arranque de 8.0.25 sin red, secretos ni servicios."""
import ast
import difflib
import hashlib
import threading
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
TARGET = "84be2bc91e04e012e1f6e20bdf5083028900da82a815cbe97b8d1c302b075423"
NAME = "telegram_luna.py"

def normalized(s):
    return s.rstrip("\n") + "\n"

def digest(s):
    return hashlib.sha256(normalized(s).encode()).hexdigest()

def from_chain():
    base = normalized((ROOT / NAME).read_text(encoding="utf-8"))
    by_hash = {digest(base): base}
    for v in range(1, 26):
        manifest = ROOT / "termux" / f"LUNA-Actualizacion-8.0.{v}.txt"
        for n in ast.parse(manifest.read_text(encoding="utf-8")).body:
            if not (isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                    and n.targets[0].id in ("BASES", "PATCHES")):
                continue
            d = ast.literal_eval(n.value)
            for variant in (d.values() if n.targets[0].id == "BASES" else (d,)):
                if NAME not in variant:
                    continue
                q = variant[NAME]
                if q["base"] is None:
                    new = normalized(q["nuevo"])
                elif q["base"] in by_hash:
                    lines = by_hash[q["base"]].splitlines(keepends=True)
                    for a, b, text in reversed(q["ediciones"]):
                        lines[a:b] = text.splitlines(keepends=True)
                    new = "".join(lines)
                    assert digest(new) == q["final"], v
                else:
                    continue
                by_hash[digest(new)] = new
    return by_hash[TARGET]

def remove_exact(text, block):
    assert text.count(block) == 1
    return text.replace(block, "", 1)

before = from_chain()
after = remove_exact(before, '            activos = [nombre for nombre, (ok, _) in nuevos.items() if ok]\n')
after = remove_exact(after, '''            else:
                self._avisar(
                    f"🟢 Autenticación: {len(activos)}/{len(nuevos)} APIs responden al catálogo de modelos. No se generó texto."
                )
''')
after = remove_exact(after, '''    if aplicacion.propietario.chat_id is not None:
        try:
            telegram.enviar(
                aplicacion.propietario.chat_id,
                "♻️ Luna está ejecutándose como servicio. La vigilancia comprueba autenticación; una respuesta completa solo se confirma cuando la recibo.",
            )
        except LunaError:
            pass

''')
tests_before = (ROOT / "test_telegram_luna.py").read_text(encoding="utf-8")
tests_after = tests_before.replace(
    '        self.assertTrue(any("Autenticación" in texto for texto in textos))',
    '        self.assertEqual(len(textos), 2)\n'
    '        self.assertFalse(any("Autenticación:" in texto for texto in textos))', 1)
assert tests_after != tests_before

class FakeTelegram:
    def __init__(self):
        self.sent = []

    def preparar_long_polling(self):
        pass

    def escribiendo(self, chat_id):
        assert chat_id == 77

    def enviar(self, chat_id, text):
        assert chat_id == 77
        self.sent.append(text)

def exercise(src):
    compile(src, NAME, "exec")
    m = ast.parse(src)
    vigilante = next(n for n in m.body if isinstance(n, ast.ClassDef) and n.name == "Vigilante")
    execute = next(n for n in m.body if isinstance(n, ast.FunctionDef) and n.name == "ejecutar")
    app = next(n for n in m.body if isinstance(n, ast.ClassDef) and n.name == "Aplicacion")
    # Exercise exact startup code but cut before polling. Thread runner checks once.
    def key(n):
        return n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None
    start = next(i for i, n in enumerate(execute.body) if key(n) == "bloqueo")
    end = next(i for i, n in enumerate(execute.body) if key(n) == "offset")
    branch = next(n for method in app.body for n in ast.walk(method)
                  if isinstance(n, ast.If) and ast.unparse(n.test) == "comando == '/vigilar'")
    diagnostic = ast.FunctionDef(name="diagnostic", args=ast.parse("def f(self, chat_id): pass").body[0].args,
                                 body=branch.body, decorator_list=[])
    mod = ast.fix_missing_locations(ast.Module(body=[vigilante, diagnostic], type_ignores=[]))
    env = dict(TelegramBot=object, MotorIA=object, Propietario=object, LunaError=RuntimeError,
               threading=threading, print=lambda *_: None)
    exec(compile(mod, NAME, "exec"), env)
    env["Vigilante"].iniciar = lambda self: self.revisar()
    env["adquirir_bloqueo"] = lambda: None
    env["entorno"] = {}
    ok = {"groq": (True, "activo")}
    down = {"groq": (False, "HTTP 503")}
    sent = []
    for initial in (ok, ok, {}):
        t = FakeTelegram()
        owner = SimpleNamespace(chat_id=77)
        a = SimpleNamespace(telegram=t, propietario=owner)
        def connect(v):
            a.vigilante = v
        a.conectar_vigilante = connect
        env.update(telegram=t, motor=SimpleNamespace(configurados=list(initial),
                   comprobar_salud=lambda: initial), Aplicacion=lambda *_: a)
        prefix = ast.Module(body=execute.body[start:end], type_ignores=[])
        exec(compile(prefix, NAME, "exec"), env)
        sent.append(len(t.sent))
        if initial:
            env["diagnostic"](a, 77)
            assert "groq: activo" in t.sent[-1] and len(t.sent) == sent[-1] + 1
    t = FakeTelegram()
    states = iter((ok, down, down, ok, ok))
    v = env["Vigilante"](t, SimpleNamespace(comprobar_salud=lambda: next(states)), owner)
    for _ in range(5):
        v.revisar()
    once = FakeTelegram()
    v = env["Vigilante"](once, SimpleNamespace(comprobar_salud=lambda: down), owner)
    v.revisar()
    v.revisar()
    assert len(once.sent) == 1 and "No autentican: groq" in once.sent[0]
    return sent, t.sent

starts, notices = exercise(before)
assert starts == [2, 2, 2] and len(notices) == 3
starts, notices = exercise(after)
assert starts == [0, 0, 0] and len(notices) == 2
assert "dejó de autenticar" in notices[0] and "volvió a autenticar" in notices[1]
print("Dos arranques sanos y uno sin proveedores: 0 avisos; /vigilar, caída y recuperación: PASS")
patch = "".join("".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
                 fromfile="a/" + name, tofile="b/" + name))
                 for name, a, b in ((NAME, before, after), ("test_telegram_luna.py", tests_before, tests_after)))
patchfile = ROOT / "termux/qa/avisos-825.patch"
if patchfile.exists():
    assert patchfile.read_text(encoding="utf-8") == patch
else:
    print(patch, end="")
