"""QA de integración de dos correcciones, nunca un actualizador para instalar."""
import ast
import difflib
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
TERMUX = ROOT / "termux"
def norm(s):
    return s.rstrip("\n") + "\n"
def sha(s):
    return hashlib.sha256(norm(s).encode()).hexdigest()
def patchset(v):
    src = (TERMUX / f"LUNA-Actualizacion-8.0.{v}.txt").read_text(encoding="utf-8")
    n = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign)
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("BASES", "PATCHES"))
    d = ast.literal_eval(n.value)
    return list(d.values()) if n.targets[0].id == "BASES" else [d]

def reconstruct(name):
    original = ROOT / name
    old = norm(original.read_text(encoding="utf-8")) if original.is_file() else None
    options = {sha(old): old} if old is not None else {}
    for v in range(1, 26):
        for d in patchset(v):
            q = d.get(name)
            if q is None:
                continue
            if q["base"] is None:
                old = norm(q["nuevo"])
            elif q["base"] in options:
                ls = options[q["base"]].splitlines(keepends=True)
                for a, b, text in reversed(q["ediciones"]):
                    ls[a:b] = text.splitlines(keepends=True)
                old = "".join(ls)
                assert sha(old) == q["final"], (name, v)
            else:
                raise ValueError(f"{name}: no source for update {v}")
            options[sha(old)] = old
    assert old is not None
    return old

def edits(a, b):
    a, b = a.splitlines(keepends=True), b.splitlines(keepends=True)
    return [(i, j, "".join(b[k:l])) for op, i, j, k, l in
            difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes() if op != "equal"]

def form_base():
    expected = ["telegram_luna.py", "test_telegram_luna.py", "luna_resolver.py"]
    original = {name: reconstruct(name) for name in expected + ["sabiduria_luna.py"]}
    with tempfile.TemporaryDirectory() as temp:
        t = Path(temp)
        for n, s in original.items():
            (t / n).write_text(s, encoding="utf-8")
        for p in ("avisos-825.patch", "resolver-precios-822.patch"):
            subprocess.run(["patch", "--batch", "--fuzz=0", "-p1", "-i", str(TERMUX / "qa" / p)],
                           cwd=t, check=True, capture_output=True)
        changed = {n: (t / n).read_text(encoding="utf-8") for n in original
                   if (t / n).read_text(encoding="utf-8") != original[n]}
    assert set(changed) == set(expected)
    manifest = {sha(original["sabiduria_luna.py"]): {n: {
        "base":sha(original[n]), "final":sha(s), "ediciones":edits(original[n], s)
    } for n, s in changed.items()}}
    return original, changed, manifest

def load_updater(manifest):
    p = TERMUX / "LUNA-Actualizacion-8.0.25.txt"
    tree = ast.parse(p.read_text(encoding="utf-8"))
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign)
                      and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "BASES")
    assignment.value = ast.parse(repr(manifest), mode="eval").body
    ns = {"__name__":"fixture"}
    exec(compile(ast.fix_missing_locations(tree), str(p), "exec"), ns)
    return ns["main"]

def exercise(case, original, changed, manifest):
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        r = home / "luna"
        r.mkdir()
        for n, s in original.items():
            (r / n).write_text(s, encoding="utf-8")
            (r / n).chmod(0o640)
        protected = {"memoria.json":b'{"synthetic":true}', ".env":b"SYNTHETIC=true\n",
                     "modelo.gguf":b"synthetic placeholder"}
        for n, data in protected.items():
            (r / n).write_bytes(data)
        states = (".luna_last_good", ".luna_last_good.previous")
        for name in states:
            d = r / name
            d.mkdir()
            (d / "original.txt").write_text(name, encoding="utf-8")
        main = load_updater(manifest)
        g = main.__globals__
        running = {"luna-telegram":True,"luna-automejora":True}
        events = []
        calls = {"seal":0}
        def verify(root, new):
            assert root == r and new == changed
            events.append("QA seam")
            if case == "reject_staged":
                raise RuntimeError("staging rejected")
        def service(cmd, name):
            events.append((cmd, name))
            if cmd == "down":
                running[name] = False
            if cmd == "up":
                if name == "luna-telegram" and case == "bot_restart" and not calls.get("refused"):
                    calls["refused"] = True
                    return subprocess.CompletedProcess([], 1)
                running[name] = True
            return subprocess.CompletedProcess([], 0, stdout=("run:" if running[name] else "down:"))
        def seal(*args, **kw):
            assert kw["cwd"] == r and "sellar_version_buena" in args[0][-1]
            assert not any(running.values())
            assert all((r / n).read_text(encoding="utf-8") == s for n, s in changed.items())
            calls["seal"] += 1
            d = r / states[0]
            d.mkdir()
            files = {}
            for n in changed:
                data = (r / n).read_bytes()
                (d / n).write_bytes(data)
                files[n] = hashlib.sha256(data).hexdigest()
            if case == "bad_manifest":
                files["luna_resolver.py"] = "0"*64
            (d / "manifest.json").write_text(json.dumps({"files":files}), encoding="utf-8")
        g.update(probar=verify, servicio=service, print=lambda *_a, **_kw: None)
        with patch.object(Path, "home", lambda: home), patch.object(sys, "argv", ["fixture"]), \
                patch("shutil.which", return_value="/no-real-runit/sv"), patch("subprocess.run", side_effect=seal), \
                patch("time.sleep", return_value=None):
            try:
                main()
            except RuntimeError as err:
                expected = {"reject_staged":"staging rejected", "bad_manifest":"No quedó sellado",
                            "bot_restart":"No se pudo iniciar Telegram"}
                assert case in expected and expected[case] in str(err), (case, err)
            else:
                assert case == "ok", case
        assert all(running.values())
        assert all((r / n).read_bytes() == data for n, data in protected.items())
        if case == "ok":
            for n, s in changed.items():
                assert (r / n).read_text(encoding="utf-8") == s
                assert (r / states[0] / n).read_text(encoding="utf-8") == s
        else:
            for n, s in original.items():
                assert (r / n).read_text(encoding="utf-8") == s
            for n in states:
                assert (r / n / "original.txt").read_text(encoding="utf-8") == n
        for n in original:
            assert (r / n).stat().st_mode & 0o777 == 0o640
        backups = list(home.glob("luna-respaldo-825-*"))
        if case == "reject_staged":
            assert not backups and events == ["QA seam"] and calls["seal"] == 0
        else:
            assert len(backups) == 1 and calls["seal"] == 1
            if case == "ok":
                assert all((backups[0] / n / "original.txt").is_file() for n in states)
            else:
                assert (backups[0] / (states[0]+".intento") / "manifest.json").is_file()
        print(case, "PASS")

if __name__ == "__main__":
    original, changed, manifest = form_base()
    for case in ("ok", "reject_staged", "bad_manifest", "bot_restart"):
        exercise(case, original, changed, manifest)
