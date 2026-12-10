import http.client
import json
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

from puente_luna import iniciar_puente, responder_openrouter_gratis
from telegram_luna import Aplicacion, MemoriaChat, Propietario


class MotorPrueba:
    entorno = {}

    def responder(self, mensajes):
        self.mensajes = mensajes
        return "Respuesta de prueba", "fixture", "fixture"


class PuenteTests(unittest.TestCase):
    def test_conexion_local_autenticada_y_memoria_compartida(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            archivo = ruta / "memoria.json"
            motor = MotorPrueba()
            app = Aplicacion(None, motor)
            app.propietario = Propietario(ruta / "owner")
            app.memoria_chat = MemoriaChat(archivo)
            clave = "a" * 32

            def procesar(texto):
                respuestas = []
                app.manejar({"chat": {"id": 42, "type": "private"}, "text": texto},
                            enviar=lambda _, respuesta: respuestas.append(respuesta))
                return respuestas[0]

            servidor = iniciar_puente(clave, procesar, lambda: app.propietario.chat_id == 42, puerto=0)
            self.addCleanup(servidor.server_close)
            self.addCleanup(servidor.shutdown)

            def pedir(metodo, destino, token="", contenido=None):
                cliente = http.client.HTTPConnection(*servidor.server_address, timeout=5)
                try:
                    cliente.request(metodo, destino, contenido, {"Authorization": f"Bearer {token}"})
                    respuesta = cliente.getresponse()
                    return respuesta.status, json.loads(respuesta.read())
                finally:
                    cliente.close()

            self.assertEqual(pedir("GET", "/health")[0], 401)
            self.assertEqual(pedir("GET", "/health", clave)[0], 503)
            app.propietario.autorizar(42, "private")
            app.memoria_chat.agregar(42, "Hola desde Telegram", "Turno previo")
            self.assertEqual(pedir("GET", "/health", clave), (200, {"ready": True, "chat_enabled": True}))
            self.assertEqual(pedir("POST", "/chat", clave, '{"message":"/reiniciar"}')[0], 400)
            self.assertEqual(pedir("POST", "/chat", clave, '{"message":"Hola desde Android"}'),
                             (200, {"reply": "Respuesta de prueba"}))
            self.assertIn("Turno previo", [m["content"] for m in motor.mensajes])
            self.assertEqual(MemoriaChat(archivo).obtener(42)[-2]["content"], "Hola desde Android")

    def test_android_directo_sin_herramientas_ni_fallback(self):
        class MotorQueNoDebeLlamarse:
            entorno = {nombre: "fixture" for nombre in (
                "TAVILY_API_KEY", "BRAVE_SEARCH_API_KEY", "SERPAPI_API_KEY", "GROQ_API_KEY")}

            def responder(self, mensajes):
                raise AssertionError("El router habitual no debe recibir solicitudes Android")

        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            archivo = ruta / "memoria.json"
            app = Aplicacion(None, MotorQueNoDebeLlamarse())
            app.memoria_chat = MemoriaChat(archivo)
            app.propietario = Propietario(ruta / "owner")
            app.propietario.autorizar(42, "private")
            app.memoria_chat.agregar(42, "Hola desde Telegram", "Turno anterior")
            antes = archivo.read_bytes()
            clave = "a" * 32
            habilitado = False
            servidor = iniciar_puente(
                clave, lambda texto: app.responder_android(
                    texto, lambda mensajes: responder_openrouter_gratis("solo-prueba", mensajes)),
                lambda: True, puerto=0, chat_habilitado=lambda: habilitado)

            def pedir(metodo, ruta, texto=None):
                cliente = http.client.HTTPConnection(*servidor.server_address, timeout=5)
                try:
                    cuerpo = None if texto is None else json.dumps({"message": texto})
                    cliente.request(metodo, ruta, cuerpo, {"Authorization": f"Bearer {clave}"})
                    respuesta = cliente.getresponse()
                    return respuesta.status, json.loads(respuesta.read())
                finally:
                    cliente.close()

            try:
                with patch("puente_luna.HTTPSConnection") as conexion, (
                    patch("telegram_luna.buscar_contexto", side_effect=AssertionError("buscar"))
                ) as buscar, patch(
                    "telegram_luna.responder_consulta_vuelo", side_effect=AssertionError("vuelos")
                ) as vuelos:
                    remoto = conexion.return_value
                    remoto.getresponse.return_value = SimpleNamespace(status=429)
                    self.assertEqual(pedir("GET", "/health"), (200, {"ready": True, "chat_enabled": False}))
                    status, data = pedir("POST", "/chat", "Vuelos hoy")
                    self.assertEqual((status, data["code"]), (503, "chat_disabled"))
                    conexion.assert_not_called()
                    habilitado = True
                    status, data = pedir("POST", "/chat", "Vuelos hoy")
                    self.assertEqual((status, data["code"]), (503, "reply_unavailable"))
                    self.assertEqual(archivo.read_bytes(), antes)
                    conexion.assert_called_once_with("openrouter.ai", port=443, timeout=55)
                    remoto.request.assert_called_once()
                    self.assertEqual(remoto.request.call_args.args, ("POST", "/api/v1/chat/completions"))
                    args = json.loads(remoto.request.call_args.kwargs["body"])
                    self.assertEqual(args["model"], "openrouter/free")
                    self.assertNotIn("tools", args)
                    self.assertTrue(any(x["content"] == "Turno anterior" for x in args["messages"]))
                    remoto.getresponse.return_value = SimpleNamespace(
                        status=200, read=lambda _: b'{"choices":[{"message":{"content":"Resultado de prueba"}}]}')
                    self.assertEqual(pedir("POST", "/chat", "Hola hoy"),
                                     (200, {"reply": "Resultado de prueba"}))
                    self.assertEqual(MemoriaChat(archivo).obtener(42)[-2:],
                                     [{"role": "user", "content": "Hola hoy"},
                                      {"role": "assistant", "content": "Resultado de prueba"}])
                    self.assertEqual(conexion.call_count, 2)
                    buscar.assert_not_called()
                    vuelos.assert_not_called()
            finally:
                servidor.shutdown()
                servidor.server_close()
