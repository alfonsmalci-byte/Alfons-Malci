#!/usr/bin/env python3
"""Offline fault injection against exact Telegram polling-loop AST. No app import."""
import ast
import contextlib
import hashlib
import io
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

class Stop(BaseException): pass
class LunaError(Exception): pass
class HttpJsonError(LunaError): pass

raw = Path(sys.argv[1]).read_bytes()
blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
assert blob == "0f21ee51bc80118e07f58357d810903f7d198f30", blob
func, = (n for n in ast.parse(raw).body
         if isinstance(n, ast.FunctionDef) and n.name == "ejecutar")
start, = (i for i,n in enumerate(func.body)
          if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
          and isinstance(n.value.func, ast.Name) and n.value.func.id == "cargar_offset")
# Include only the three initializers and the pinned polling loop, not startup/credentials.
body = func.body[start:]
assert len(body) == 4 and isinstance(body[-1], ast.Try)
code = compile(ast.Module(body=body, type_ignores=[]), "pinned_telegram_loop", "exec")

class Delivery:
    def __init__(self, ids):
        self.items = {i: {"update_id":i, "message":{"synthetic":i}} for i in ids}
        self.polls = []
        self.acked = []
    def actualizaciones(self, offset):
        self.polls.append(offset)
        for i in list(self.items):
            if offset is not None and i < offset:
                self.acked.append(i)
                del self.items[i]
        if len(self.polls) == 2:
            raise Stop
        return list(self.items.values())

def run(server, path, handler, crash_id=None):
    def save(offset):
        if offset == crash_id:
            raise Stop
        path.write_text(str(offset), encoding="utf-8")
    noop = lambda: None
    clock = SimpleNamespace(monotonic=lambda: 0, sleep=lambda _: None)
    env = dict(cargar_offset=lambda: int(path.read_text()) if path.exists() else None,
               guardar_offset=save, telegram=server, aplicacion=SimpleNamespace(manejar=handler),
               LunaError=LunaError, HttpJsonError=HttpJsonError,
               vigilante=SimpleNamespace(detener=noop), bloqueo=SimpleNamespace(close=noop),
               sys=sys, time=clock)
    with contextlib.redirect_stderr(io.StringIO()) as errors:
        try:
            exec(code, env)
        except Stop:
            return errors.getvalue()
    raise AssertionError("loop did not stop")

with tempfile.TemporaryDirectory() as td:
    cursor = Path(td)/"cursor"
    effects = []
    def reject_one(msg):
        i = msg["synthetic"]
        if i == 101:
            raise LunaError("synthetic transport failure before outcome")
        effects.append(i)
    server = Delivery([101,102])
    errors = run(server, cursor, reject_one)
    assert "Mensaje no procesado" in errors
    assert server.polls == [None,103] and server.acked == [101,102] and effects == [102]
    print("TELEGRAM_FAILED_OUTCOME_ACKNOWLEDGED_REPRODUCED")
    cursor.write_text("201")
    journal = Path(td)/"synthetic-action-log"
    def action(msg):
        with journal.open("a", encoding="utf-8") as file:
            file.write(str(msg["synthetic"])+"\n")
    server = Delivery([201])
    run(server, cursor, action, crash_id=202)
    assert cursor.read_text() == "201" and journal.read_text() == "201\n"
    server.polls = []  # new bot process; same remote pending queue
    run(server, cursor, action)
    assert server.polls == [201,202] and server.acked == [201]
    assert journal.read_text() == "201\n201\n"
    print("TELEGRAM_ACTION_REPLAY_BEFORE_OFFSET_REPRODUCED")
