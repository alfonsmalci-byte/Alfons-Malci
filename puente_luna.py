"""Interfaz Android de solo texto para el proceso existente de Luna."""

import hmac
import json
import re
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import BoundedSemaphore, Lock, Thread


def _objeto_sin_duplicados(pares):
    objeto = dict(pares)
    if len(objeto) != len(pares):
        raise ValueError("Clave JSON duplicada")
    return objeto


def responder_openrouter_gratis(clave, mensajes):
    """Una sola petición al router de precio cero; sin redirecciones ni fallback."""
    cuerpo = json.dumps({
        "model": "openrouter/free",
        "messages": mensajes,
        "max_tokens": 512,
        "stream": False,
        "provider": {"data_collection": "deny", "zdr": True},
    }).encode("utf-8")
    conexion = HTTPSConnection("openrouter.ai", port=443, timeout=55)
    try:
        conexion.request("POST", "/api/v1/chat/completions", body=cuerpo, headers={
            "Authorization": f"Bearer {clave}",
            "Content-Type": "application/json",
        })
        resultado = conexion.getresponse()
        if resultado.status != 200:
            raise ValueError("No hay respuesta gratuita disponible")
        datos = resultado.read(262_145)
        if len(datos) > 262_144:
            raise ValueError("Respuesta de modelo demasiado grande")
        respuesta = json.loads(datos.decode("utf-8"), object_pairs_hook=_objeto_sin_duplicados)
        texto = respuesta["choices"][0]["message"]["content"]
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError("Respuesta de modelo vacía")
        texto.encode("utf-8")
        return texto.strip()
    finally:
        conexion.close()


def iniciar_puente(token, responder, listo, puerto=8765, chat_habilitado=lambda: True, *, solo_local=False):
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
        raise ValueError("El token del puente debe tener entre 32 y 128 caracteres válidos")
    credencial = ("Bearer " + token).encode("ascii")

    conexiones = BoundedSemaphore(4)
    turno_android = Lock()

    class ServidorLocal(ThreadingHTTPServer):
        # Espera a que finalice el turno en curso antes de liberar el proceso único.
        daemon_threads = False

        def process_request(self, request, client_address):
            if not conexiones.acquire(blocking=False):
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                conexiones.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                conexiones.release()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *_args):
            pass

        def enviar(self, codigo, datos):
            cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def autorizado(self):
            cabeceras = self.headers.get_all("Authorization") or []
            if len(cabeceras) == 1 and hmac.compare_digest(cabeceras[0].encode("latin-1"), credencial):
                return True
            self.enviar(401, {"error": "Autenticación requerida"})
            return False

        def do_GET(self):
            if not self.autorizado():
                return
            if self.path != "/health":
                self.enviar(404, {"error": "Ruta desconocida"})
                return
            disponible = listo()
            salud = {"ready": disponible, "chat_enabled": disponible and chat_habilitado()}
            if solo_local and salud["chat_enabled"]:
                salud["local_only"] = True
            self.enviar(200 if disponible else 503, salud)

        def do_POST(self):
            if not self.autorizado():
                return
            if self.path != "/chat":
                self.enviar(404, {"error": "Ruta desconocida"})
                return
            longitudes = self.headers.get_all("Content-Length") or []
            if self.headers.get("Transfer-Encoding") or len(longitudes) != 1:
                self.enviar(400, {"error": "Cuerpo inválido"})
                return
            longitud = longitudes[0]
            if not re.fullmatch(r"[0-9]{1,5}", longitud) or not 0 < int(longitud) <= 36_100:
                self.enviar(413, {"error": "Cuerpo fuera del límite"})
                return
            try:
                cuerpo = self.rfile.read(int(longitud))
                if len(cuerpo) != int(longitud):
                    raise ValueError("Cuerpo incompleto")
                datos = json.loads(cuerpo.decode("utf-8"), object_pairs_hook=_objeto_sin_duplicados)
                texto = datos.get("message") if isinstance(datos, dict) else None
                if isinstance(texto, str):
                    # Un escape JSON puede producir sustitutos Unicode aislados.
                    texto.encode("utf-8")
            except (ValueError, RecursionError, OSError):
                texto = None
            if not isinstance(texto, str) or not texto.strip() or len(texto) > 6_000 or texto.strip().startswith("/"):
                self.enviar(400, {"error": "Envía texto UTF-8 de conversación sin comandos"})
                return
            if not listo():
                self.enviar(503, {"code": "owner_unlinked", "error": "Vincula primero al propietario en Telegram"})
                return
            if not chat_habilitado():
                self.enviar(503, {"code": "chat_disabled", "error": "Conversación gratuita no habilitada"})
                return
            if not turno_android.acquire(blocking=False):
                self.enviar(503, {"code": "reply_unavailable", "error": "Luna está ocupada"})
                return
            try:
                respuesta = responder(texto)
            except Exception:
                self.enviar(503, {"code": "reply_unavailable", "error": "Luna no pudo responder"})
                return
            finally:
                turno_android.release()
            self.enviar(200, {"reply": respuesta})

    servidor = ServidorLocal(("127.0.0.1", puerto), Handler)
    Thread(target=servidor.serve_forever, name="Luna-Android", daemon=True).start()
    return servidor
