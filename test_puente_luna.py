import http.client
import json
import tempfile
import unittest
from pathlib import Path

from puente_luna import iniciar_puente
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
            self.assertEqual(pedir("GET", "/health", clave), (200, {"ready": True}))
            self.assertEqual(pedir("POST", "/chat", clave, '{"message":"/reiniciar"}')[0], 400)
            self.assertEqual(pedir("POST", "/chat", clave, '{"message":"Hola desde Android"}'),
                             (200, {"reply": "Respuesta de prueba"}))
            self.assertIn("Turno previo", [m["content"] for m in motor.mensajes])
            self.assertEqual(MemoriaChat(archivo).obtener(42)[-2]["content"], "Hola desde Android")
