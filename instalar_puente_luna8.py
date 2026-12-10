#!/usr/bin/env python3
"""Minimal Luna 8 health-only installation; rollback code/config on failure."""
import argparse
import fcntl
import hashlib
import json
import os
import pathlib
import secrets
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.request

from comprobar_termux_luna import leer_acotado

root=pathlib.Path.home()/"luna"
source=pathlib.Path(__file__).resolve().parent
def sv(*args):
    return subprocess.check_output(["sv", *args], text=True, stderr=subprocess.STDOUT, timeout=40)
def status(name):
    salida = sv("status", name).split(";", 1)[0].strip()
    if salida.startswith("run:") and ", want down" not in salida and ", paused" not in salida:
        return True
    if salida.startswith("down:"):
        return False
    raise RuntimeError("El supervisor no confirmó el estado del servicio.")
def patch(s):
    pairs=[
      ("    offset = cargar_offset()\n    espera = 2", """    from puente_luna import iniciar_puente
    puente = iniciar_puente(
        entorno["LUNA_ANDROID_TOKEN"], lambda texto: None,
        lambda: aplicacion.propietario.chat_id is not None,
        chat_habilitado=lambda: False)
    offset = cargar_offset()
    espera = 2"""),
      ("    finally:\n        vigilante.detener()\n        bloqueo.close()", "    finally:\n        puente.shutdown()\n        puente.server_close()\n        vigilante.detener()\n        bloqueo.close()")]
    for old,new in pairs:
        if s.count(old)!=1: raise RuntimeError("Unsupported source")
        s=s.replace(old,new)
    return s
# Huella del archivo telegram_luna.py en el commit Luna 8 f9d10c683d74.
BASE_SHA256 = "d19f4a8d36fd86d0b8d83953a680c92aa6999b04d2264085b8c114532f9ce4f2"


def preflight(root, source):
    for nombre in ("puente_luna.py", ".luna_en_oracle", ".luna_mantenimiento_local"):
        if os.path.lexists(root / nombre):
            raise RuntimeError("Ya existe un puente o una pausa de Luna.")
    original = leer_acotado(root / "telegram_luna.py", 4 * 1024 * 1024)
    if original is None or hashlib.sha256(original).hexdigest() != BASE_SHA256:
        raise RuntimeError("La revisión de Luna no coincide con la base aprobada.")
    updated = patch(original.decode("utf-8"))
    compile(updated, "telegram_luna.py", "exec")
    bridge = leer_acotado(source / "puente_luna.py", 4 * 1024 * 1024)
    if bridge is None:
        raise RuntimeError("El código candidato del puente no es legible.")
    compile(bridge, "puente_luna.py", "exec")
    env = (root / ".env").stat(follow_symlinks=False)
    if not stat.S_ISREG(env.st_mode) or stat.S_IMODE(env.st_mode) & 0o077:
        raise RuntimeError("El archivo de configuración debe ser regular y privado.")
    return updated, bridge


def instalar():
    os.umask(0o077)
    updated, bridge = preflight(root, source)
    if not status("luna-telegram"): raise RuntimeError("Telegram not running")
    auto=status("luna-automejora")
    prefix = pathlib.Path(os.environ["PREFIX"])
    if not prefix.is_absolute():
        raise RuntimeError("Se requiere un entorno Termux válido.")
    # Esta revisión no coordina la pausa y restauración del gestor de claves.
    if os.path.lexists(prefix / "var/service/luna-keys"):
        raise RuntimeError("El gestor de claves requiere una pausa supervisada antes del traspaso.")
    backup=pathlib.Path(tempfile.mkdtemp(prefix="luna-android-backup-",dir=pathlib.Path.home()))
    token=secrets.token_urlsafe(48)
    changed=False
    def put(name, data, mode=0o600):
        fd, nombre = tempfile.mkstemp(dir=root)
        temporal = pathlib.Path(nombre)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                os.fchmod(stream.fileno(), mode)
            os.replace(temporal, root / name)
        finally:
            temporal.unlink(missing_ok=True)

    try:
        if auto: sv("-w","30","down","luna-automejora")
        sv("-w","30","down","luna-telegram")
        if status("luna-telegram") or status("luna-automejora"): raise RuntimeError("Service still running")
        with (root/".luna_telegram.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            for name in ("telegram_luna.py",".env",".telegram_owner","memoria_telegram.json","memoria_telegram_offset.json"):
                p=root/name
                if os.path.lexists(p):
                    info = p.stat(follow_symlinks=False)
                    if not stat.S_ISREG(info.st_mode):
                        raise RuntimeError("El estado contiene un archivo no regular.")
                    shutil.copyfile(p, backup / name, follow_symlinks=False)
            # Volver a comprobar la base bajo el bloqueo antes de escribir.
            updated, bridge = preflight(root, source)
            env=(root/".env").read_text()
            if "LUNA_ANDROID_TOKEN" in env: raise RuntimeError("Existing token configuration")
            code_mode = stat.S_IMODE((root / "telegram_luna.py").stat().st_mode) & 0o777
            changed=True
            put("puente_luna.py",bridge)
            put("telegram_luna.py",updated.encode())
            put(".env",(env+"\nLUNA_ANDROID_TOKEN="+token+"\n").encode())
        sv("up","luna-telegram")
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(45):
            try:
                req=urllib.request.Request("http://127.0.0.1:8765/health",headers={"Authorization":"Bearer "+token})
                with opener.open(req,timeout=2) as f:
                    if json.load(f)=={"ready":True,"chat_enabled":False} and status("luna-telegram"): break
            except (OSError,ValueError): pass
            time.sleep(1)
        else: raise RuntimeError("Health check failed")
        print("HEALTH OK; chat disabled. Backup:",backup)
        print("El token se guardó en la configuración privada local.")
        print("Updater remains paused until integration is reviewed.")
    except BaseException:
        if changed:
            sv("-w","30","down","luna-telegram")
            if status("luna-telegram"):
                raise RuntimeError("No se confirmó la detención de Telegram; se conservó el respaldo.")
            with (root/".luna_telegram.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                put("telegram_luna.py", (backup / "telegram_luna.py").read_bytes(), code_mode)
                put(".env", (backup / ".env").read_bytes())
                (root/"puente_luna.py").unlink(missing_ok=True)
        sv("up","luna-telegram")
        if auto: sv("up","luna-automejora")
        raise
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="instala el puente en el servicio de Termux")
    opciones = parser.parse_args(argv)
    try:
        if opciones.aplicar:
            instalar()
        else:
            preflight(root, source)
            print("LUNA-INSTALL-PREFLIGHT: base y candidato compatibles. Servicios no comprobados.")
    except (OSError, RuntimeError, KeyError, ValueError, SyntaxError, subprocess.SubprocessError):
        print("No se completó la operación del puente. Comprueba revisión, archivos y estado local.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
