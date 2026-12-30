#!/usr/bin/env python3
"""Gestor local y seguro de credenciales para Luna en Termux.

No crea cuentas, no obtiene claves ajenas y no evita límites de los proveedores.
Abre portales oficiales, guarda claves proporcionadas por su propietario, las
valida sin generar texto de pago y avisa por Telegram cuando cambia su estado.
"""

from __future__ import annotations

import argparse
import getpass
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import secrets
from contextlib import contextmanager
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
OWNER_FILE = ROOT / ".telegram_owner"
HOME_DIR = Path.home()
PRIVATE_DIR = HOME_DIR / ".config" / "luna"
ACCOUNT_FILE = PRIVATE_DIR / "cuenta.json"
STATE_FILE = PRIVATE_DIR / "estado_keys.json"
USER_AGENT = "Luna-Key-Manager/1.0"
ESTADOS_AUTENTICADOS = {"activa", "limitada"}


@dataclass(frozen=True)
class Proveedor:
    nombre: str
    variable: str
    portal: str
    endpoint: str
    acceso: str
    autenticacion: str = "bearer"


@dataclass(frozen=True)
class Resultado:
    proveedor: str
    estado: str
    detalle: str
    configurada: bool
    huella: str = ""

    @property
    def utilizable(self) -> bool:
        return self.estado in ESTADOS_AUTENTICADOS


PROVEEDORES = {
    "groq": Proveedor(
        "groq",
        "GROQ_API_KEY",
        "https://console.groq.com/keys",
        "https://api.groq.com/openai/v1/models",
        "nivel gratuito con límites",
    ),
    "gemini": Proveedor(
        "gemini",
        "GEMINI_API_KEY",
        "https://aistudio.google.com/app/apikey",
        "https://generativelanguage.googleapis.com/v1beta/models",
        "nivel gratuito según modelo y región",
        "google",
    ),
    "openrouter": Proveedor(
        "openrouter",
        "OPENROUTER_API_KEY",
        "https://openrouter.ai/settings/keys",
        "https://openrouter.ai/api/v1/auth/key",
        "modelos :free con límites",
    ),
    "cerebras": Proveedor(
        "cerebras",
        "CEREBRAS_API_KEY",
        "https://cloud.cerebras.ai/platform/",
        "https://api.cerebras.ai/v1/models",
        "prueba temporal; puede exigir tarjeta",
    ),
    "deepseek": Proveedor(
        "deepseek",
        "DEEPSEEK_API_KEY",
        "https://platform.deepseek.com/api_keys",
        "https://api.deepseek.com/models",
        "normalmente requiere saldo",
    ),
    "openai": Proveedor(
        "openai",
        "OPENAI_API_KEY",
        "https://platform.openai.com/api-keys",
        "https://api.openai.com/v1/models",
        "normalmente requiere saldo",
    ),
    "telegram": Proveedor(
        "telegram",
        "TELEGRAM_TOKEN",
        "https://t.me/BotFather",
        "https://api.telegram.org/bot{key}/getMe",
        "gratuito; sirve como interfaz y avisos",
        "telegram",
    ),
    "tavily": Proveedor(
        "tavily",
        "TAVILY_API_KEY",
        "https://app.tavily.com/home",
        "https://api.tavily.com/usage",
        "búsqueda web; el nivel gratuito tiene créditos mensuales",
    ),
    "brave": Proveedor(
        "brave",
        "BRAVE_SEARCH_API_KEY",
        "https://api-dashboard.search.brave.com/app/keys",
        (
            "https://api.search.brave.com/res/v1/web/search"
            "?q=Python+programming+language&count=1&search_lang=en"
        ),
        "búsqueda web; requiere un plan activo",
        "brave",
    ),
    "serpapi": Proveedor(
        "serpapi",
        "SERPAPI_API_KEY",
        "https://serpapi.com/manage-api-key",
        "https://serpapi.com/account.json",
        "Google Flights estructurado; la consulta de cuenta no gasta créditos",
        "serpapi",
    ),
}

ORDEN = tuple(PROVEEDORES)
GRATIS_SIN_TARJETA = (
    "groq",
    "gemini",
    "openrouter",
    "telegram",
    "tavily",
    "serpapi",
)


def leer_env(ruta: Path = ENV_FILE) -> dict[str, str]:
    if not ruta.exists():
        return {}
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        if linea.startswith("export "):
            linea = linea[7:].lstrip()
        if "=" not in linea:
            continue
        nombre, valor = linea.split("=", 1)
        nombre = nombre.strip()
        valor = valor.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nombre):
            continue
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        valores[nombre] = valor
    return valores


def _valor_env_seguro(valor: str) -> str:
    valor = valor.strip()
    if not valor or len(valor) > 8_192:
        raise ValueError("valor vacío o demasiado largo")
    if any(caracter in valor for caracter in ("\n", "\r", "\0", "\"", "'", "`", "\\")):
        raise ValueError("la clave contiene caracteres no admitidos")
    return valor


def actualizar_env(cambios: dict[str, str], ruta: Path = ENV_FILE) -> None:
    """Actualiza .env atómicamente y conserva una copia privada anterior."""
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}")
    cambios = {nombre: _valor_env_seguro(valor) for nombre, valor in cambios.items()}
    originales = ruta.read_text(encoding="utf-8").splitlines()
    nuevas = []
    pendientes = dict(cambios)
    for linea in originales:
        coincidencia = re.match(
            r"^(?P<prefijo>\s*(?:export\s+)?)"
            r"(?P<nombre>[A-Za-z_][A-Za-z0-9_]*)\s*=",
            linea,
        )
        if coincidencia and coincidencia.group("nombre") in pendientes:
            nombre = coincidencia.group("nombre")
            nuevas.append(f"{nombre}={pendientes.pop(nombre)}")
        else:
            nuevas.append(linea)
    if pendientes:
        if nuevas and nuevas[-1].strip():
            nuevas.append("")
        nuevas.extend(f"{nombre}={valor}" for nombre, valor in pendientes.items())

    copia = ruta.with_name(".env.antes_de_rotar")
    shutil.copy2(ruta, copia)
    os.chmod(copia, 0o600)
    descriptor, temporal_nombre = tempfile.mkstemp(prefix=".env.nuevo.", dir=ruta.parent)
    temporal = Path(temporal_nombre)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as salida:
            salida.write("\n".join(nuevas).rstrip() + "\n")
        os.chmod(temporal, 0o600)
        os.replace(temporal, ruta)
        os.chmod(ruta, 0o600)
    finally:
        if temporal.exists():
            temporal.unlink()


def _comprobar_directorio_privado(fd: int) -> None:
    st = os.fstat(fd)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        raise PermissionError("directorio privado no comprobado")


@contextmanager
def _directorio_privado(ruta: Path, *, crear: bool):
    """Anchor the two real private components; never follow their symlinks."""
    ruta = Path(ruta)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fds = []
    try:
        if ruta.parent == PRIVATE_DIR:
            if Path.home() != HOME_DIR:
                raise PermissionError("HOME privado distinto")
            fd = os.open(HOME_DIR, flags)
            fds.append(fd)
            _comprobar_directorio_privado(fd)
            for parte in (".config", "luna"):
                if crear:
                    try:
                        os.mkdir(parte, 0o700, dir_fd=fd)
                        os.fsync(fd)
                    except FileExistsError:
                        pass
                fd = os.open(parte, flags, dir_fd=fd)
                fds.append(fd)
                _comprobar_directorio_privado(fd)
        else:
            # Alternate explicitly supplied path: existing trusted test directory.
            fd = os.open(ruta.parent, flags)
            fds.append(fd)
            _comprobar_directorio_privado(fd)
        def comprobar_ruta():
            if ruta.parent == PRIVATE_DIR:
                pares = [(HOME_DIR, None, fds[0]),
                         (".config", fds[0], fds[1]),
                         ("luna", fds[1], fds[2])]
            else:
                pares = [(ruta.parent, None, fd)]
            for nombre, padre, abierto in pares:
                a = os.stat(nombre, dir_fd=padre, follow_symlinks=False)
                b = os.fstat(abierto)
                _comprobar_directorio_privado(abierto)
                if (a.st_dev, a.st_ino, a.st_mode, a.st_uid) != (
                        b.st_dev, b.st_ino, b.st_mode, b.st_uid):
                    raise PermissionError("ruta privada sustituida")
        # Cooperating new readers/writers serialize on this exact directory
        # inode. This does not claim exclusion of the historical watcher.
        limite = time.monotonic() + 2.0
        while True:
            try:
                fcntl.flock(fd, (fcntl.LOCK_EX if crear else fcntl.LOCK_SH) | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= limite:
                    raise TimeoutError("estado privado ocupado")
                time.sleep(0.02)
        comprobar_ruta()
        yield fd, comprobar_ruta
    finally:
        for fd in reversed(fds):
            os.close(fd)


def _comprobar_archivo_privado(st) -> None:
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid()
            or st.st_nlink != 1 or stat.S_IMODE(st.st_mode) != 0o600):
        raise PermissionError("archivo privado no comprobado")


def _destino_privado(fd: int, nombre: str) -> None:
    try:
        st = os.stat(nombre, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    _comprobar_archivo_privado(st)


def _escribir_json_privado(ruta: Path, datos: dict, *, precondicion=None) -> bool:
    raw = (json.dumps(datos, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    with _directorio_privado(ruta, crear=True) as (dirfd, comprobar_ruta):
        _destino_privado(dirfd, ruta.name)
        if precondicion is not None and not precondicion(dirfd, comprobar_ruta):
            return False
        temporal = "." + ruta.name + "." + secrets.token_hex(16) + ".tmp"
        fd = os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dirfd)
        identidad = os.fstat(fd)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb", closefd=False) as salida:
                salida.write(raw)
                salida.flush()
                os.fsync(fd)
            st = os.stat(temporal, dir_fd=dirfd, follow_symlinks=False)
            _comprobar_archivo_privado(st)
            if (st.st_dev, st.st_ino) != (identidad.st_dev, identidad.st_ino):
                raise PermissionError("temporal privado sustituido")
            comprobar_ruta()
            _destino_privado(dirfd, ruta.name)
            os.replace(temporal, ruta.name, src_dir_fd=dirfd, dst_dir_fd=dirfd)
            os.fsync(dirfd)
            comprobar_ruta()
            return True
        finally:
            os.close(fd)
            # Never remove a foreign entry even if the name was replaced.
            try:
                st = os.stat(temporal, dir_fd=dirfd, follow_symlinks=False)
                if (st.st_dev, st.st_ino) == (identidad.st_dev, identidad.st_ino):
                    os.unlink(temporal, dir_fd=dirfd)
            except FileNotFoundError:
                pass


class EstadoPrivadoInvalido(ValueError):
    pass


class EstadoPrivadoConflicto(RuntimeError):
    pass


_MAX_JSON_PRIVADO = 65536


def _identidad_archivo(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _identidad_directorio(fd):
    st = os.fstat(fd)
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid)


def _pares_unicos(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise EstadoPrivadoInvalido("estado privado no válido")
        resultado[clave] = valor
    return resultado


def _constante_invalida(_):
    raise EstadoPrivadoInvalido("estado privado no válido")


def _leer_json_at(dirfd: int, nombre: str, comprobar_ruta):
    """Distinguish verified absence from malformed or changed data."""
    try:
        anterior = os.stat(nombre, dir_fd=dirfd, follow_symlinks=False)
    except FileNotFoundError:
        comprobar_ruta()
        return None, None
    _comprobar_archivo_privado(anterior)
    if not 0 <= anterior.st_size <= _MAX_JSON_PRIVADO:
        raise EstadoPrivadoInvalido("estado privado fuera de límite")
    fd = os.open(nombre, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK |
                 os.O_CLOEXEC, dir_fd=dirfd)
    try:
        st = os.fstat(fd)
        _comprobar_archivo_privado(st)
        identidad = _identidad_archivo(st)
        if identidad != _identidad_archivo(anterior):
            raise EstadoPrivadoConflicto("estado privado cambió")
        with os.fdopen(fd, "rb", closefd=False) as entrada:
            raw = entrada.read(_MAX_JSON_PRIVADO + 1)
        if (len(raw) != st.st_size or len(raw) > _MAX_JSON_PRIVADO
                or _identidad_archivo(os.fstat(fd)) != identidad
                or _identidad_archivo(os.stat(nombre, dir_fd=dirfd, follow_symlinks=False)) != identidad):
            raise EstadoPrivadoConflicto("estado privado cambió")
        comprobar_ruta()
        try:
            datos = json.loads(raw.decode("utf-8"), object_pairs_hook=_pares_unicos,
                               parse_constant=_constante_invalida)
        except (ValueError, UnicodeError, RecursionError):
            raise EstadoPrivadoInvalido("estado privado no válido") from None
        if not isinstance(datos, dict):
            raise EstadoPrivadoInvalido("estado privado no válido")
        return datos, (identidad, hashlib.sha256(raw).digest())
    finally:
        os.close(fd)


def _leer_json_privado(ruta: Path) -> dict:
    entrado = False
    try:
        with _directorio_privado(ruta, crear=False) as (dirfd, comprobar_ruta):
            entrado = True
            datos, _ = _leer_json_at(dirfd, ruta.name, comprobar_ruta)
            return {} if datos is None else datos
    except FileNotFoundError:
        if entrado:
            raise
        return {}


def guardar_correo(correo: str, ruta: Path = ACCOUNT_FILE) -> None:
    correo = correo.strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", correo) or len(correo) > 254:
        raise ValueError("correo no válido")
    _escribir_json_privado(ruta, {"correo": correo})


def cargar_correo(ruta: Path = ACCOUNT_FILE) -> str:
    datos = _leer_json_privado(ruta)
    correo = str(datos.get("correo", "")).strip()
    return correo if "@" in correo else ""


def huella(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()[:10]


def _peticion(proveedor: Proveedor, clave: str) -> urllib.request.Request:
    headers = {"User-Agent": USER_AGENT}
    url = proveedor.endpoint
    if proveedor.autenticacion == "google":
        headers["x-goog-api-key"] = clave
    elif proveedor.autenticacion == "telegram":
        url = url.format(key=urllib.parse.quote(clave, safe=":"))
    elif proveedor.autenticacion == "brave":
        headers["Accept"] = "application/json"
        headers["X-Subscription-Token"] = clave
    elif proveedor.autenticacion == "serpapi":
        separador = "&" if "?" in url else "?"
        url += separador + urllib.parse.urlencode({"api_key": clave})
    else:
        headers["Authorization"] = f"Bearer {clave}"
    return urllib.request.Request(url, headers=headers, method="GET")


class _SinRedireccionClaves(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

    def http_error_302(self, req, fp, code, msg, headers):
        try:
            if fp is not None:
                fp.close()
        finally:
            # No adjuntar Location, URL original con token o cuerpo de error.
            raise urllib.error.HTTPError(None, code, "Redirección rechazada", {}, None) from None

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _abrir_clave(peticion, timeout):
    return urllib.request.build_opener(_SinRedireccionClaves()).open(peticion, timeout=timeout)


def validar_clave(
    proveedor: Proveedor,
    clave: str,
    *,
    abridor=_abrir_clave,
    timeout: int = 25,
) -> Resultado:
    clave = clave.strip()
    if not clave:
        return Resultado(proveedor.nombre, "no_configurada", "falta", False)
    # Brave no ofrece una comprobación de cuenta en esta ruta: es una
    # búsqueda facturable, incluso como prueba de autenticación.
    if proveedor.nombre == "brave":
        return Resultado(proveedor.nombre, "coste_no_verificado",
                         "clave conservada; no se hizo una búsqueda de pago potencial",
                         True, huella(clave))
    try:
        peticion = _peticion(proveedor, clave)
        with abridor(peticion, timeout=timeout) as respuesta:
            codigo = int(getattr(respuesta, "status", respuesta.getcode()))
            contenido = respuesta.read(8_192)
    except urllib.error.HTTPError as error:
        codigo = int(error.code)
        error.close()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return Resultado(
            proveedor.nombre,
            "sin_comprobar",
            f"red: {type(error).__name__}",
            True,
            huella(clave),
        )

    if 200 <= codigo < 300 and proveedor.autenticacion == "serpapi":
        try:
            cuenta = json.loads(contenido.decode("utf-8", errors="replace"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            cuenta = {}
        estado_cuenta = str(cuenta.get("account_status", "")).strip().lower()
        restantes = cuenta.get("total_searches_left", cuenta.get("plan_searches_left"))
        if cuenta.get("error") or (not estado_cuenta and not isinstance(restantes, (int, float))):
            estado, detalle = "rechazada", "cuenta no verificable"
        elif estado_cuenta and estado_cuenta not in {"active", "activo"}:
            estado, detalle = "rechazada", f"cuenta {estado_cuenta}"
        elif isinstance(restantes, (int, float)) and restantes <= 0:
            estado, detalle = "sin_saldo", "autenticada, sin búsquedas disponibles"
        else:
            estado, detalle = "activa", f"HTTP {codigo}; cuenta verificada"
    elif 200 <= codigo < 300:
        estado, detalle = "activa", f"HTTP {codigo}"
    elif codigo == 429:
        estado, detalle = "limitada", "autenticada, límite temporal HTTP 429"
    elif codigo == 402:
        estado, detalle = "sin_saldo", "autenticada, pero exige saldo HTTP 402"
    elif codigo in (401, 403):
        estado, detalle = "rechazada", f"credencial rechazada HTTP {codigo}"
    else:
        estado, detalle = "error_proveedor", f"HTTP {codigo}"
    return Resultado(proveedor.nombre, estado, detalle, True, huella(clave))


def validar_todas(
    entorno: dict[str, str],
    *,
    abridor=_abrir_clave,
) -> dict[str, Resultado]:
    resultados: dict[str, Resultado] = {}
    tareas = {}
    with ThreadPoolExecutor(max_workers=len(ORDEN), thread_name_prefix="luna-keys") as executor:
        for nombre in ORDEN:
            proveedor = PROVEEDORES[nombre]
            clave = entorno.get(proveedor.variable, "").strip()
            if not clave:
                resultados[nombre] = Resultado(nombre, "no_configurada", "falta", False)
                continue
            futuro = executor.submit(validar_clave, proveedor, clave, abridor=abridor)
            tareas[futuro] = nombre
        for futuro in as_completed(tareas):
            nombre = tareas[futuro]
            try:
                resultados[nombre] = futuro.result()
            except Exception as error:
                resultados[nombre] = Resultado(
                    nombre,
                    "sin_comprobar",
                    f"error controlado: {type(error).__name__}",
                    True,
                )
    return {nombre: resultados[nombre] for nombre in ORDEN}


def _icono(resultado: Resultado) -> str:
    return {
        "activa": "✅",
        "limitada": "🟡",
        "sin_saldo": "💳",
        "rechazada": "❌",
        "error_proveedor": "⚠️",
        "sin_comprobar": "⚠️",
        "no_configurada": "➖",
    }.get(resultado.estado, "⚠️")


def texto_estado(resultados: dict[str, Resultado]) -> str:
    lineas = ["🔐 Autenticación de claves (no demuestra una respuesta completa):"]
    for nombre in ORDEN:
        resultado = resultados[nombre]
        extra = f" · id {resultado.huella}" if resultado.huella else ""
        etiqueta = {
            "activa": "autenticada",
            "limitada": "autenticada_con_límite",
        }.get(resultado.estado, resultado.estado)
        lineas.append(
            f"{_icono(resultado)} {nombre}: {etiqueta} ({resultado.detalle}){extra}"
        )
    return "\n".join(lineas)


def abrir_url(url: str) -> bool:
    programa = shutil.which("termux-open-url")
    if not programa:
        return False
    subprocess.run(
        [programa, url],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return True


def mostrar_enlaces(*, todos: bool = False, abrir: bool = False) -> None:
    seleccion = ORDEN if todos else GRATIS_SIN_TARJETA
    correo = cargar_correo()
    if correo:
        print(f"Correo local para iniciar sesión: {correo}")
    for nombre in seleccion:
        proveedor = PROVEEDORES[nombre]
        print(f"\n{nombre.upper()} — {proveedor.acceso}\n{proveedor.portal}")
        if abrir:
            abrir_url(proveedor.portal)


def _reiniciar_luna() -> None:
    sv = shutil.which("sv")
    servicio = Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "var/service/luna-telegram"
    if sv and (servicio / "run").exists():
        subprocess.run([sv, "restart", str(servicio)], check=False)


def rotar(nombre: str, *, ruta_env: Path = ENV_FILE) -> bool:
    nombre = nombre.lower()
    if nombre not in PROVEEDORES:
        raise ValueError("proveedor desconocido: " + nombre)
    proveedor = PROVEEDORES[nombre]
    print(f"Abriendo el portal oficial de {nombre}: {proveedor.portal}")
    abrir_url(proveedor.portal)
    nueva = getpass.getpass(f"Pega la nueva {proveedor.variable} (no se mostrará): ").strip()
    resultado = validar_clave(proveedor, nueva)
    print(f"{_icono(resultado)} {resultado.estado}: {resultado.detalle}")
    if not resultado.utilizable:
        print("❌ No se cambió la clave anterior.")
        return False
    actualizar_env({proveedor.variable: nueva}, ruta_env)
    _reiniciar_luna()
    print("✅ Nueva clave validada, guardada y Luna reiniciada.")
    return True


def configurar() -> None:
    correo = cargar_correo()
    if not correo:
        correo = input("Correo para tus cuentas (se guarda solo en el móvil): ").strip()
        guardar_correo(correo)
    entorno = leer_env()
    for nombre in GRATIS_SIN_TARJETA:
        proveedor = PROVEEDORES[nombre]
        if entorno.get(proveedor.variable, "").strip():
            print(f"✅ {nombre}: ya está configurada")
            continue
        respuesta = input(f"¿Abrir y configurar {nombre}? [s/N]: ").strip().lower()
        if respuesta not in ("s", "si", "sí", "y", "yes"):
            continue
        abrir_url(proveedor.portal)
        nueva = getpass.getpass(f"Pega {proveedor.variable} (no se mostrará): ").strip()
        resultado = validar_clave(proveedor, nueva)
        print(f"{_icono(resultado)} {resultado.estado}: {resultado.detalle}")
        if resultado.utilizable:
            actualizar_env({proveedor.variable: nueva})
            entorno[proveedor.variable] = nueva
            print("✅ Guardada de forma privada.")
        else:
            print("❌ No se guardó porque no pudo validarse.")
    _reiniciar_luna()


def _guardar_estado(resultados: dict[str, Resultado], ruta: Path = STATE_FILE) -> None:
    datos = {nombre: asdict(resultado) for nombre, resultado in resultados.items()}
    _escribir_json_privado(ruta, datos)


_ESTADOS_CONOCIDOS = {
    "no_configurada", "coste_no_verificado", "sin_comprobar", "activa",
    "limitada", "sin_saldo", "rechazada", "error_proveedor",
}


def _validar_estado_privado(datos):
    if datos is None:
        return {}
    # The catalog and five fields are shared by the verified 8.0.43 and
    # candidate. Preserve other/older schemas for explicit recovery.
    if not isinstance(datos, dict) or set(datos) != set(ORDEN):
        raise EstadoPrivadoInvalido("estado privado con esquema no comprobado")
    for nombre, valor in datos.items():
        if (not isinstance(valor, dict) or set(valor) != {"proveedor", "estado", "detalle", "configurada", "huella"}
                or valor["proveedor"] != nombre or type(valor["estado"]) is not str
                or valor["estado"] not in _ESTADOS_CONOCIDOS or type(valor["detalle"]) is not str
                or type(valor["configurada"]) is not bool or type(valor["huella"]) is not str
                or not re.fullmatch(r"(?:[a-f0-9]{10})?", valor["huella"])
                or (valor["estado"] == "no_configurada") == valor["configurada"]):
            raise EstadoPrivadoInvalido("estado privado con esquema no comprobado")
    return datos


def _cargar_estado(ruta: Path = STATE_FILE) -> dict[str, dict]:
    entrado = False
    try:
        with _directorio_privado(ruta, crear=False) as (dirfd, comprobar_ruta):
            entrado = True
            datos, _ = _leer_json_at(dirfd, ruta.name, comprobar_ruta)
            return _validar_estado_privado(datos)
    except FileNotFoundError:
        if entrado:
            raise
        return {}


def _capturar_estado():
    # Create only the verified private directory if genuinely absent; lock
    # is released before any provider I/O.
    with _directorio_privado(STATE_FILE, crear=True) as (dirfd, comprobar_ruta):
        datos, recibo = _leer_json_at(dirfd, STATE_FILE.name, comprobar_ruta)
        return _validar_estado_privado(datos), (_identidad_directorio(dirfd), recibo)


def _confirmar_estado(actuales, esperado):
    datos = {nombre: asdict(resultado) for nombre, resultado in actuales.items()}
    _validar_estado_privado(datos)
    def condicion(dirfd, comprobar_ruta):
        actual, recibo = _leer_json_at(dirfd, STATE_FILE.name, comprobar_ruta)
        _validar_estado_privado(actual)
        if _identidad_directorio(dirfd) != esperado[0]:
            raise EstadoPrivadoConflicto("directorio privado cambió")
        # A concurrent identical state is a no-op, not a second notice.
        if actual == datos:
            return False
        if recibo != esperado[1]:
            raise EstadoPrivadoConflicto("ciclo privado obsoleto")
        return True
    return _escribir_json_privado(STATE_FILE, datos, precondicion=condicion)


def cambios_estado(
    anteriores: dict[str, dict],
    actuales: dict[str, Resultado],
) -> list[str]:
    avisos = []
    if not anteriores:
        # Arranque normal y catálogo de autenticaciones no requieren aviso.
        # Una credencial configurada con fallo comprobado sí es accionable.
        return [f"⚠️ La clave de {nombre} requiere revisión: {actual.estado}."
                for nombre,actual in actuales.items()
                if actual.configurada and actual.estado in {"rechazada","sin_saldo"}]
    for nombre, actual in actuales.items():
        anterior = str(anteriores.get(nombre, {}).get("estado", ""))
        if actual.estado == "coste_no_verificado":
            continue  # no es un fallo de autenticación y no genera una falsa alarma.
        if anterior == "coste_no_verificado":
            # Un coste no verificado no acredita una caída previa.
            if actual.configurada and actual.estado in {"rechazada","sin_saldo"}:
                avisos.append(f"⚠️ La clave de {nombre} requiere revisión: {actual.estado}.")
            continue
        antes_ok = anterior in ESTADOS_AUTENTICADOS
        ahora_ok = actual.utilizable
        if antes_ok and not ahora_ok:
            avisos.append(f"⚠️ La clave de {nombre} dejó de autenticar: {actual.estado}.")
        elif anterior and not antes_ok and ahora_ok:
            avisos.append(f"✅ La clave de {nombre} volvió a autenticar.")
    return avisos


def enviar_telegram(texto: str, entorno: dict[str, str]) -> bool:
    token = entorno.get("TELEGRAM_TOKEN", "").strip()
    if not token or not OWNER_FILE.exists():
        return False
    try:
        chat_id = int(OWNER_FILE.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    url = f"https://api.telegram.org/bot{urllib.parse.quote(token, safe=':')}/sendMessage"
    cuerpo = urllib.parse.urlencode({"chat_id": chat_id, "text": texto}).encode("utf-8")
    peticion = urllib.request.Request(
        url,
        data=cuerpo,
        headers={"User-Agent": USER_AGENT},
        method="POST",
    )
    try:
        with _abrir_clave(peticion, timeout=25) as respuesta:
            return 200 <= int(respuesta.status) < 300
    except urllib.error.HTTPError as error:
        error.close()
        return False
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def vigilar(*, notificar: bool = False) -> dict[str, Resultado]:
    anteriores, recibo = _capturar_estado()
    entorno = leer_env()
    actuales = validar_todas(entorno)
    guardado = _confirmar_estado(actuales, recibo)
    avisos = cambios_estado(anteriores, actuales) if guardado else []
    print(texto_estado(actuales))
    if notificar:
        for aviso in avisos:
            enviar_telegram(aviso, entorno)
    return actuales


def ejecutar_servicio() -> None:
    while True:
        try:
            vigilar(notificar=True)
        except Exception as error:
            print(
                f"⚠️ Vigilancia controló un error: {type(error).__name__}",
                file=sys.stderr,
                flush=True,
            )
        entorno = leer_env()
        try:
            intervalo = int(entorno.get("LUNA_KEYS_INTERVAL", "21600"))
        except ValueError:
            intervalo = 21600
        time.sleep(max(900, min(86_400, intervalo)))


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gestiona y vigila las claves privadas de Luna sin mostrarlas."
    )
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("estado", help="comprueba todas las claves sin generar texto")
    enlaces = sub.add_parser("enlaces", help="muestra portales oficiales")
    enlaces.add_argument("--todos", action="store_true", help="incluye proveedores de pago/prueba")
    enlaces.add_argument("--abrir", action="store_true", help="abre los portales en Android")
    sub.add_parser("configurar", help="asistente local para claves gratuitas que faltan")
    rotacion = sub.add_parser("rotar", help="valida y sustituye una clave")
    rotacion.add_argument("proveedor", choices=ORDEN)
    correo = sub.add_parser("correo", help="guarda el correo solo en el móvil")
    correo.add_argument("direccion")
    vigilancia = sub.add_parser("vigilar", help="comprueba cambios de estado")
    vigilancia.add_argument("--notificar", action="store_true")
    sub.add_parser("servicio", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    comando = args.comando or "estado"
    if comando == "estado":
        print(texto_estado(validar_todas(leer_env())))
    elif comando == "enlaces":
        mostrar_enlaces(todos=args.todos, abrir=args.abrir)
    elif comando == "configurar":
        configurar()
    elif comando == "rotar":
        return 0 if rotar(args.proveedor) else 1
    elif comando == "correo":
        guardar_correo(args.direccion)
        print("✅ Correo guardado solo en el móvil; no se guardó ninguna contraseña.")
    elif comando == "vigilar":
        vigilar(notificar=args.notificar)
    elif comando == "servicio":
        ejecutar_servicio()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, FileNotFoundError, EstadoPrivadoConflicto) as error:
        print(f"❌ {error}", file=sys.stderr)
        raise SystemExit(1)
