#!/usr/bin/env python3
"""Inspección local de solo lectura antes de conectar Luna Android a Termux."""

import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path


SERVICIOS = ("luna-telegram", "luna-automejora", "luna-keys")
CODIGO = ("telegram_luna.py", "puente_luna.py", "automejora_luna.py")
MAX_MEMORIA = 8 * 1024 * 1024


def leer_acotado(ruta, maximo):
    try:
        # No seguir enlaces ni abrir FIFO, dispositivos o sockets de la instalación.
        fd = os.open(ruta, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as entrada:
            st = os.fstat(entrada.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size > maximo:
                return None
            datos = entrada.read(maximo + 1)
            return datos if len(datos) <= maximo else None
    except OSError:
        return None


def entero(ruta, positivo=False):
    dato = leer_acotado(ruta, 64)
    if dato is None or not re.fullmatch(rb"[0-9]{1,20}", dato.strip()):
        return None
    valor = int(dato.strip())
    return valor if valor > 0 or not positivo else None


def revision(root, ejecutar):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        resultado = ejecutar(
            ["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            env=env, capture_output=True, timeout=5, check=False,
        )
        sha = resultado.stdout.strip().decode("ascii")
        if resultado.returncode == 0 and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", sha):
            return sha
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    return None


def servicio(prefix, nombre, ejecutar):
    dir_servicio = prefix / "var/service" / nombre
    if not dir_servicio.is_dir():
        return "ausente", None
    try:
        resultado = ejecutar(
            ["sv", "status", str(dir_servicio)],
            env=dict(os.environ, SVDIR=str(dir_servicio.parent), LC_ALL="C"),
            capture_output=True, timeout=5, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "no_verificado", None
    parte = resultado.stdout.split(b";", 1)[0].strip()
    if resultado.returncode == 0 and parte.startswith(b"run:"):
        pid = re.search(rb"\(pid ([1-9][0-9]{0,9})\)", parte)
        return ("en_pausa" if b", want down" in parte or b", paused" in parte
                else "activo"), (int(pid[1]) if pid else None)
    if parte.startswith(b"down:"):
        return "detenido", None
    return "no_verificado", None


def memoria_valida(root, owner):
    dato = leer_acotado(root / "memoria_telegram.json", MAX_MEMORIA)
    if dato is None:
        return False
    try:
        info = json.loads(dato)
    except (ValueError, UnicodeError, RecursionError):
        return False
    if not isinstance(info, dict) or not all(isinstance(v, list) for v in info.values()):
        return False
    return owner is not None and isinstance(info.get(str(owner)), list)


def inspeccionar(root, prefix, ejecutar=subprocess.run):
    estados = {nombre: servicio(prefix, nombre, ejecutar) for nombre in SERVICIOS}
    telegram_pid = estados["luna-telegram"][1]
    pid_lock = entero(root / ".luna_telegram.lock", positivo=True)
    owner = entero(root / ".telegram_owner", positivo=True)
    hashes = {}
    for nombre in CODIGO:
        dato = leer_acotado(root / nombre, 4 * 1024 * 1024)
        hashes[nombre] = hashlib.sha256(dato).hexdigest() if dato is not None else None
    return {
        "revision": revision(root, ejecutar),
        "codigo": hashes,
        "servicios": {nombre: estado[0] for nombre, estado in estados.items()},
        "bloqueo_coincide_con_servicio": telegram_pid is not None and telegram_pid == pid_lock,
        "propietario_validado": owner is not None,
        "memoria_propietario_legible": memoria_valida(root, owner),
        "cursor_legible": entero(root / "memoria_telegram_offset.json") is not None,
        "pausa_oracle": (root / ".luna_en_oracle").exists(),
        "pausa_mantenimiento": (root / ".luna_mantenimiento_local").exists(),
        "config_presente": (root / ".env").is_file() and not (root / ".env").is_symlink(),
    }


if __name__ == "__main__":
    prefix = os.environ.get("PREFIX")
    if not prefix or not Path(prefix).is_absolute():
        raise SystemExit("Ejecuta esta comprobación dentro de Termux.")
    exportar = inspeccionar(Path.home() / "luna", Path(prefix))
    print("LUNA-PREFLIGHT", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
