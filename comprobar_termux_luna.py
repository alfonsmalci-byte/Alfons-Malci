#!/usr/bin/env python3
"""Inspección local de solo lectura antes de conectar Luna Android a Termux."""

import argparse
import getpass
import gzip
import hashlib
import json
import os
import re
import sqlite3
import stat
import subprocess
import warnings
from http.client import HTTPConnection, HTTPException
import tarfile
import zlib
from pathlib import Path


SERVICIOS = ("luna-telegram", "luna-automejora", "luna-keys")
CODIGO = ("telegram_luna.py", "puente_luna.py", "automejora_luna.py")
MAX_MEMORIA = 8 * 1024 * 1024
LIMITE_TAR = 128 * 1024 * 1024
LIMITE_ENTRADAS_TAR = 20_000
ESTADO_RESPALDABLE = {
    ".telegram_owner": 64,
    "memoria_telegram.json": MAX_MEMORIA,
    "memoria_telegram_offset.json": 64,
    "memoria_privada.json": MAX_MEMORIA,
}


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


def _cargar_json_utf8(datos):
    def objeto_sin_duplicados(pares):
        objeto = {}
        for clave, valor in pares:
            if clave in objeto:
                raise ValueError("Clave JSON duplicada")
            objeto[clave] = valor
        return objeto

    return json.loads(datos.decode("utf-8"), object_pairs_hook=objeto_sin_duplicados)


def _historial_valido(info, owner):
    if not isinstance(info, dict) or owner is None or str(owner) not in info:
        return False
    for mensajes in info.values():
        if not isinstance(mensajes, list):
            return False
        for mensaje in mensajes:
            if (not isinstance(mensaje, dict) or mensaje.get("role") not in ("user", "assistant")
                    or not isinstance(mensaje.get("content"), str)):
                return False
    try:
        # El servicio conserva las claves y los campos históricos al guardar.
        for fragmento in json.JSONEncoder(ensure_ascii=False).iterencode(info):
            fragmento.encode("utf-8")
    except (UnicodeError, RecursionError):
        return False
    return True


def memoria_valida(root, owner):
    dato = leer_acotado(root / "memoria_telegram.json", MAX_MEMORIA)
    if dato is None:
        return False
    try:
        info = _cargar_json_utf8(dato)
    except (ValueError, UnicodeError, RecursionError):
        return False
    return _historial_valido(info, owner)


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


def comparar_copia(root, copia):
    """Compara estado privado sin copiar, restaurar ni imprimir contenidos."""
    if not root.is_dir() or not copia.is_dir() or root.samefile(copia):
        return {"directorios_distintos": False, "coincide": False}

    resultado = {}
    estado_copia = {}
    estado_origen = {
        nombre: leer_acotado(root / nombre, limite)
        for nombre, limite in ESTADO_RESPALDABLE.items()
    }
    for nombre, limite in ESTADO_RESPALDABLE.items():
        origen = root / nombre
        destino = copia / nombre
        try:
            mismo_archivo = os.path.samestat(origen.lstat(), destino.lstat())
        except FileNotFoundError:
            mismo_archivo = False
        respaldo = leer_acotado(destino, limite)
        if respaldo is not None:
            estado_copia[nombre] = respaldo
        if mismo_archivo:
            resultado[nombre] = "mismo_archivo"
            continue
    for nombre, limite in ESTADO_RESPALDABLE.items():
        if nombre in resultado:
            continue
        origen = root / nombre
        destino = copia / nombre
        antes = estado_origen[nombre]
        respaldo = estado_copia.get(nombre)
        despues = leer_acotado(origen, limite)
        if nombre == "memoria_privada.json" and antes is None and despues is None:
            if not os.path.lexists(origen) and not os.path.lexists(destino):
                resultado[nombre] = "ausente_opcional"
                continue
        if antes != despues:
            estado = "origen_cambio"
        elif antes is None or respaldo is None:
            estado = "no_legible"
        elif antes != respaldo:
            estado = "diferente"
        else:
            estado = "igual"
        resultado[nombre] = estado

    formato_valido = _formato_estado(estado_copia)
    return {
        "directorios_distintos": True,
        "archivos": resultado,
        "formato_valido": formato_valido,
        "coincide": formato_valido and all(
            estado in {"igual", "ausente_opcional"} for estado in resultado.values()
        ),
    }


class _LecturaLimitada:
    def __init__(self, origen, limite):
        self.origen, self.restante = origen, limite

    def read(self, n):
        datos = self.origen.read(min(n, self.restante + 1))
        self.restante -= len(datos)
        if self.restante < 0:
            raise ValueError("limite")
        return datos


def _leer_archivo_estado(ruta):
    """Inspecciona un tar.gz sin extraer archivos a disco y verifica el final gzip."""
    encontrados = {}
    prefijo = None
    fd = os.open(ruta, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as bruto:
        antes = os.fstat(bruto.fileno())
        if not stat.S_ISREG(antes.st_mode) or antes.st_size > LIMITE_TAR:
            raise ValueError("archivo")
        with gzip.GzipFile(fileobj=bruto, mode="rb") as descomprimido:
            limitado = _LecturaLimitada(descomprimido, LIMITE_TAR)
            with tarfile.open(fileobj=limitado, mode="r|") as tar:
                for indice, item in enumerate(tar, 1):
                    partes = [p for p in item.name.split("/") if p not in {"", "."}]
                    if indice > LIMITE_ENTRADAS_TAR or item.name.startswith("/") or ".." in partes:
                        raise ValueError("ruta")
                    if not partes or partes[-1] not in ESTADO_RESPALDABLE:
                        continue
                    if partes[:-1] not in ([], ["luna"]):
                        continue
                    raiz, nombre = tuple(partes[:-1]), partes[-1]
                    if ((prefijo is not None and raiz != prefijo) or nombre in encontrados or
                            not item.isreg() or getattr(item, "sparse", None) is not None or
                            not 0 <= item.size <= ESTADO_RESPALDABLE[nombre]):
                        raise ValueError("entrada")
                    prefijo = raiz
                    with tar.extractfile(item) as contenido:
                        datos = contenido.read(ESTADO_RESPALDABLE[nombre] + 1)
                    if len(datos) != item.size:
                        raise ValueError("lectura")
                    encontrados[nombre] = datos
            while limitado.read(128 * 1024):
                pass
        despues = os.fstat(bruto.fileno())
        if (antes.st_size, antes.st_mtime_ns, antes.st_ctime_ns) != (
                despues.st_size, despues.st_mtime_ns, despues.st_ctime_ns):
            raise ValueError("archivo_cambio")
    return encontrados


def _formato_estado(datos):
    try:
        titular = datos[".telegram_owner"].strip()
        id_cursor = datos["memoria_telegram_offset.json"].strip()
        historial = _cargar_json_utf8(datos["memoria_telegram.json"])
        if "memoria_privada.json" in datos:
            json.loads(datos["memoria_privada.json"])
        return bool(
            re.fullmatch(rb"[0-9]{1,20}", titular) and int(titular) > 0
            and re.fullmatch(rb"[0-9]{1,20}", id_cursor)
            and _historial_valido(historial, int(titular))
        )
    except (KeyError, ValueError, UnicodeError, RecursionError):
        return False


def validar_archivo(archivo):
    """Verifica el estado básico de un respaldo histórico sin la instalación original."""
    try:
        datos = _leer_archivo_estado(archivo)
    except (OSError, EOFError, ValueError, tarfile.TarError, zlib.error):
        return {"archivo_valido": False, "formato_valido": False}
    return {
        "archivo_valido": True,
        "formato_valido": _formato_estado(datos),
        "archivos_presentes": {nombre: nombre in datos for nombre in ESTADO_RESPALDABLE},
    }


def comparar_archivo(root, archivo):
    def estado_local():
        return {n: (os.path.lexists(root / n), leer_acotado(root / n, limite))
                for n, limite in ESTADO_RESPALDABLE.items()}

    inicial = estado_local()
    try:
        respaldo = _leer_archivo_estado(archivo)
    except (OSError, EOFError, ValueError, tarfile.TarError, zlib.error):
        return {"archivo_valido": False, "formato_valido": False, "coincide": False}
    final = estado_local()
    informe = {}
    for nombre in ESTADO_RESPALDABLE:
        if inicial[nombre] != final[nombre]:
            informe[nombre] = "origen_cambio"
        elif nombre not in respaldo and not inicial[nombre][0] and nombre == "memoria_privada.json":
            informe[nombre] = "ausente_opcional"
        elif nombre not in respaldo or inicial[nombre][1] is None:
            informe[nombre] = "no_legible"
        else:
            informe[nombre] = "igual" if inicial[nombre][1] == respaldo[nombre] else "diferente"
    formato = _formato_estado(respaldo)
    return {
        "archivo_valido": True, "archivos": informe, "formato_valido": formato,
        "coincide": formato and all(v in {"igual", "ausente_opcional"} for v in informe.values()),
    }


def inventario_trabajo(copia):
    """Comprueba el esquema en una copia aislada, sin consultar filas privadas."""
    esperado = ("trabajos", "caja", "config", "respuestas")
    resultado = {
        "copia_legible": False,
        "base": "no_verificable",
        "tablas_esperadas": {nombre: False for nombre in esperado},
        "revisiones_regulares": None,
        "exportacion_caja_presente": False,
    }
    directorio = copia / "negocio_luna"
    if not copia.is_dir() or copia.is_symlink():
        return resultado
    try:
        if not os.path.lexists(directorio):
            resultado.update(copia_legible=True, base="ausente", revisiones_regulares=0)
            return resultado
        if not stat.S_ISDIR(directorio.stat(follow_symlinks=False).st_mode):
            return resultado

        with os.scandir(directorio) as entradas:
            revisiones = 0
            exportacion = False
            for numero, entrada in enumerate(entradas, 1):
                if numero > LIMITE_ENTRADAS_TAR:
                    return resultado
                if entrada.is_file(follow_symlinks=False):
                    if entrada.name.startswith("revision_") and entrada.name.endswith(".json"):
                        revisiones += 1
                    if entrada.name == "caja.csv":
                        exportacion = True
        resultado.update(
            copia_legible=True, revisiones_regulares=revisiones, exportacion_caja_presente=exportacion,
        )
        archivo = directorio / "trabajo.sqlite3"
        if any(os.path.lexists(archivo.with_name(archivo.name + sufijo))
               for sufijo in ("-wal", "-shm", "-journal")):
            resultado["base"] = "archivos_auxiliares_presentes"
            return resultado
        if not os.path.lexists(archivo):
            resultado["base"] = "ausente"
            return resultado
        datos = archivo.stat(follow_symlinks=False)
        if not stat.S_ISREG(datos.st_mode) or not 100 <= datos.st_size <= LIMITE_TAR:
            return resultado

        conexion = sqlite3.connect(archivo.absolute().as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            conexion.execute("PRAGMA trusted_schema=OFF")
            for nombre in esperado:
                fila = conexion.execute(
                    "SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?)",
                    (nombre,),
                ).fetchone()
                resultado["tablas_esperadas"][nombre] = bool(fila[0])
            resultado["base"] = (
                "esquema_identificado" if all(resultado["tablas_esperadas"].values()) else "esquema_incompleto"
            )
        finally:
            conexion.close()
    except (OSError, sqlite3.Error):
        pass
    return resultado


def comprobar_puente_local(token, puerto=8765):
    """Comprueba el contrato de salud sin validar chat ni enviar conversación."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
        return {"estado": "token_invalido"}

    def peticion(headers):
        conexion = HTTPConnection("127.0.0.1", puerto, timeout=4)
        try:
            conexion.request("GET", "/health", headers=headers)
            respuesta = conexion.getresponse()
            return respuesta.status, respuesta.read(4097)
        finally:
            conexion.close()

    try:
        estado, _ = peticion({})
        if estado != 401:
            return {"estado": "autenticacion_no_verificada"}
        estado, cuerpo = peticion({"Authorization": "Bearer " + token})
        if estado == 401:
            return {"estado": "token_rechazado"}
        if estado not in (200, 503) or len(cuerpo) > 4096:
            return {"estado": "respuesta_no_verificada"}
        salud = _cargar_json_utf8(cuerpo)
    except (OSError, HTTPException):
        return {"estado": "puente_no_accesible"}
    except (ValueError, RecursionError):
        return {"estado": "respuesta_no_verificada"}
    if not isinstance(salud, dict) or type(salud.get("ready")) is not bool or type(salud.get("chat_enabled")) is not bool:
        return {"estado": "respuesta_no_verificada"}
    if salud["ready"] != (estado == 200) or (not salud["ready"] and salud["chat_enabled"]):
        return {"estado": "respuesta_no_verificada"}
    informe = {"estado": "autenticado", "propietario_vinculado": salud["ready"], "chat_configurado": salud["chat_enabled"]}
    if "local_only" in salud:
        if salud["local_only"] is not True or not salud["chat_enabled"]:
            return {"estado": "respuesta_no_verificada"}
        informe["solo_local"] = True
    return informe


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    respaldo = parser.add_mutually_exclusive_group()
    respaldo.add_argument(
        "--comparar-copia", type=Path, metavar="DIRECTORIO",
        help="compara el estado de una copia existente con ~/luna, sin leer .env",
    )
    respaldo.add_argument(
        "--comparar-archivo", type=Path, metavar="ARCHIVO_TAR_GZ",
        help="compara un respaldo tar.gz sin extraer a disco",
    )
    respaldo.add_argument(
        "--validar-archivo", type=Path, metavar="ARCHIVO_TAR_GZ",
        help="valida un respaldo histórico sin consultar ~/luna ni extraer archivos",
    )
    respaldo.add_argument(
        "--inventario-trabajo", type=Path, metavar="COPIA_AISLADA",
        help="verifica el esquema legado de Luna Trabajo sin consultar datos de la base",
    )
    respaldo.add_argument(
        "--comprobar-puente", action="store_true",
        help="diagnostica /health en loopback; pide el token sin mostrarlo",
    )
    opciones = parser.parse_args()
    if opciones.comprobar_puente:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                token = getpass.getpass("Token privado del puente: ").strip()
            exportar = comprobar_puente_local(token)
        except (getpass.GetPassWarning, EOFError, KeyboardInterrupt, OSError):
            exportar = {"estado": "entrada_privada_no_disponible"}
        print("LUNA-BRIDGE-CHECK", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
        raise SystemExit(0 if exportar["estado"] == "autenticado" else 1)
    if opciones.inventario_trabajo is not None:
        exportar = inventario_trabajo(opciones.inventario_trabajo)
        print("LUNA-TRABAJO-INVENTARIO", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
        raise SystemExit(0 if exportar["base"] == "esquema_identificado" else 1)
    if opciones.validar_archivo is not None:
        exportar = validar_archivo(opciones.validar_archivo)
        print("LUNA-ARCHIVE-VALIDATION", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
        raise SystemExit(0 if exportar["formato_valido"] else 1)
    root = Path.home() / "luna"
    if opciones.comparar_archivo is not None:
        exportar = comparar_archivo(root, opciones.comparar_archivo)
        print("LUNA-ARCHIVE-CHECK", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
        raise SystemExit(0 if exportar["coincide"] else 1)
    if opciones.comparar_copia is not None:
        try:
            exportar = comparar_copia(root, opciones.comparar_copia)
        except OSError:
            exportar = {"directorios_distintos": False, "coincide": False}
        print("LUNA-BACKUP-CHECK", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
        raise SystemExit(0 if exportar["coincide"] else 1)
    prefix = os.environ.get("PREFIX")
    if not prefix or not Path(prefix).is_absolute():
        raise SystemExit("Ejecuta esta comprobación dentro de Termux.")
    exportar = inspeccionar(root, Path(prefix))
    print("LUNA-PREFLIGHT", json.dumps(exportar, ensure_ascii=False, separators=(",", ":")))
