#!/usr/bin/env python3
"""Offline regression for unsolicited recovery chat; no Telegram credentials or network."""
import argparse
import ast
import base64
import contextlib
import hashlib
import io
import pathlib
import sys
import tarfile
import threading
from types import SimpleNamespace

SOURCE = "2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d"
RECOVERY = """                if fallo_telegram_desde is not None:
                    minutos = max(1, round((time.monotonic() - fallo_telegram_desde) / 60))
                    if time.monotonic()-fallo_telegram_desde>=300 and aplicacion.propietario.chat_id is not None:
                        try:
                            telegram.enviar(
                                aplicacion.propietario.chat_id,
                                f"✅ Telegram/Internet volvió después de unos {minutos} min.",
                            )
                        except LunaError:
                            pass
                    fallo_telegram_desde = None
"""
PROVIDER = """            if ok:
                self._avisar(f"✅ {nombre} volvió a autenticar.")
            else:
"""


class Stop(BaseException):
    pass


class LunaError(Exception):
    pass


class HttpJsonError(LunaError):
    pass


def source(path):
    pack = base64.b64decode(path.read_bytes().strip(), validate=True)
    if hashlib.sha256(pack).hexdigest() != SOURCE:
        raise ValueError("Unexpected 8.0.43 archive")
    with tarfile.open(fileobj=io.BytesIO(pack), mode="r:gz") as archive:
        return archive.extractfile("telegram_luna.py").read().decode()


def candidate(text):
    if any(text.count(old) != 1 for old in (RECOVERY, PROVIDER)):
        raise ValueError("Expected one exact anchor for each recovery message")
    return text.replace(RECOVERY, """                if fallo_telegram_desde is not None:
                    fallo_telegram_desde = None
""").replace(PROVIDER, "            if not ok:\n")


def poll(tree, fail_count, restart_at):
    run, = (n for n in tree.body if getattr(n, "name", None) == "ejecutar")
    start, = (i for i,n in enumerate(run.body) if isinstance(n, ast.Assign)
              and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", None) == "cargar_offset")
    sink, offsets, slept = [], [], []
    clock = SimpleNamespace(monotonic=lambda: sum(slept), sleep=lambda seconds: slept.append(seconds))
    steps = iter([None]*fail_count + ["new", "stop"])
    cleanup = []
    durable = [restart_at]
    def get(offset):
        offsets.append(offset)
        step = next(steps)
        if step is None:
            raise LunaError("synthetic transport outage")
        if step == "stop":
            raise Stop
        return [{"update_id": 41, "message": {"text": "/estado"}}] if offset <= 41 else []
    transport = SimpleNamespace(actualizaciones=get, enviar=lambda chat,text: sink.append((chat,text)))
    def manejar(message):
        assert message == {"text": "/estado"}
        transport.enviar(5, "respuesta solicitada")
    bot = SimpleNamespace(propietario=SimpleNamespace(chat_id=5), manejar=manejar)
    env = dict(cargar_offset=lambda:durable[0], guardar_offset=lambda value:durable.__setitem__(0,value),
               telegram=transport, aplicacion=bot, time=clock, sys=sys, LunaError=LunaError, HttpJsonError=HttpJsonError,
               vigilante=SimpleNamespace(detener=lambda:cleanup.append("watch")),
               bloqueo=SimpleNamespace(close=lambda:cleanup.append("lock")))
    with contextlib.redirect_stderr(io.StringIO()) as stderr:
        try:
            exec(compile(ast.Module(body=run.body[start:], type_ignores=[]), "telegram_poll_exact", "exec"), env)
        except Stop:
            pass
        else:
            raise AssertionError("fixture did not stop")
    assert cleanup == ["watch","lock"]
    assert offsets[-1] == durable[0] == 42
    if fail_count:
        assert len(slept) == fail_count and "reintento" in stderr.getvalue()
    return sink, sum(slept)


def providers(tree):
    cls, = (n for n in tree.body if getattr(n, "name", None) == "Vigilante")
    method, = (n for n in cls.body if getattr(n, "name", None) == "revisar")
    ns = {"MotorIA":type("UnusedRealMotor",(),{})}
    exec(compile(ast.Module(body=[method], type_ignores=[]), "telegram_watch_exact", "exec"), ns)
    statuses = iter([{"test": (True,"")}, {"test": (False,"synthetic")}, {"test": (True,"")}])
    sent = []
    watch = SimpleNamespace(motor=SimpleNamespace(comprobar_salud=lambda:next(statuses)),
                            _lock=threading.Lock(), estados={}, _avisar=sent.append)
    for _ in range(3):
        ns["revisar"](watch, True)
    assert watch.estados == {"test":(True,"")}
    assert sent[0].startswith("⚠️ test dejó de autenticar")
    return sent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    text = source(args.archive)
    tree = ast.parse(text if args.baseline else candidate(text))
    sink, seconds = poll(tree, fail_count=16, restart_at=41)
    restarted, _ = poll(tree, fail_count=0, restart_at=42)
    assert seconds >= 300 and restarted == []
    watch = providers(tree)
    if args.baseline:
        assert len(sink) == 2 and "Telegram/Internet volvió" in sink[0][1]
        assert len(watch) == 2 and "volvió a autenticar" in watch[1]
        print("QA_843_UNSOLICITED_RECOVERY_REPRODUCED")
    else:
        assert sink == [(5,"respuesta solicitada")]
        assert len(watch) == 1
        print("QA_843_QUIET_RECOVERY_AND_SINGLE_REPLY_PASS")


if __name__ == "__main__":
    main()
