import http.client
import json
import socket
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
from contextlib import ExitStack
from functools import partial
from threading import Event, Thread

import puente_luna
import telegram_luna as luna
from comprobar_termux_luna import comprobar_puente_local

from puente_luna import iniciar_puente, responder_openrouter_gratis
from telegram_luna import Aplicacion, MemoriaChat, Propietario


class MotorPrueba:
    entorno = {}

    def responder(self, mensajes):
        self.mensajes = mensajes
        return "Respuesta de prueba", "fixture", "fixture"


class PuenteTests(unittest.TestCase):
    def test_cuerpo_invalido_no_llega_al_proveedor(self):
        token = "t" * 32
        llamadas = []

        def responder(texto):
            llamadas.append(texto)
            return "respuesta"

        servidor = iniciar_puente(token, responder, lambda: True, puerto=0)
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        encabezados = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        for cuerpo in (
            b'{"message":"antes\\ud800despues"}',
            '{"message":"hola"}'.encode("utf-16"),
            b'{"message":"\xff"}',
            b'{"message":"primero","message":"segundo"}',
        ):
            with self.subTest(cuerpo=cuerpo):
                conexion = http.client.HTTPConnection("127.0.0.1", servidor.server_port, timeout=2)
                try:
                    conexion.request("POST", "/chat", body=cuerpo, headers=encabezados)
                    respuesta = conexion.getresponse()
                    self.assertEqual(respuesta.status, 400)
                    respuesta.read()
                finally:
                    conexion.close()
        conexion = http.client.HTTPConnection("127.0.0.1", servidor.server_port, timeout=2)
        try:
            conexion.request("POST", "/chat", body=b'{"message":"hola"}',
                             headers={**encabezados, "Content-Length": "64"})
            conexion.sock.shutdown(socket.SHUT_WR)
            respuesta = conexion.getresponse()
            self.assertEqual(respuesta.status, 400)
            respuesta.read()
        finally:
            conexion.close()
        self.assertEqual(llamadas, [])

        conexion = http.client.HTTPConnection("127.0.0.1", servidor.server_port, timeout=2)
        try:
            conexion.request("POST", "/chat", body='{"message":"Luna 🌙"}'.encode(), headers=encabezados)
            respuesta = conexion.getresponse()
            self.assertEqual(respuesta.status, 200)
            self.assertEqual(json.loads(respuesta.read()), {"reply": "respuesta"})
        finally:
            conexion.close()
        self.assertEqual(llamadas, ["Luna 🌙"])

    def test_salud_responde_durante_un_turno_y_no_se_inicia_otro(self):
        empezo = Event()
        terminar = Event()
        respuestas = []

        def responder(texto):
            empezo.set()
            if not terminar.wait(5):
                raise TimeoutError()
            return texto

        token = "t" * 32
        servidor = iniciar_puente(token, responder, lambda: True, puerto=0)

        def pedir(metodo, ruta, cuerpo=None):
            cliente = http.client.HTTPConnection("127.0.0.1", servidor.server_port, timeout=2)
            try:
                cliente.request(metodo, ruta, body=cuerpo, headers={"Authorization": f"Bearer {token}"})
                respuesta = cliente.getresponse()
                return respuesta.status, json.loads(respuesta.read())
            finally:
                cliente.close()

        consulta = Thread(target=lambda: respuestas.append(pedir("POST", "/chat", '{"message":"primero"}')))
        consulta.start()
        try:
            self.assertTrue(empezo.wait(2))
            self.assertEqual(pedir("GET", "/health"), (200, {"ready": True, "chat_enabled": True}))
            codigo, datos = pedir("POST", "/chat", '{"message":"segundo"}')
            self.assertEqual((codigo, datos["code"]), (503, "reply_unavailable"))
        finally:
            terminar.set()
            consulta.join(5)
            servidor.shutdown()
            servidor.server_close()
        self.assertEqual(respuestas, [(200, {"reply": "primero"})])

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
            compartir_historial = False
            servidor = iniciar_puente(
                clave, lambda texto: app.responder_android(
                    texto, lambda mensajes: responder_openrouter_gratis("solo-prueba", mensajes),
                    compartir_historial=compartir_historial),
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
                    self.assertEqual(pedir("POST", "/chat", "calcula 18 / 12"),
                                     (200, {"reply": "El resultado exacto es 3/2."}))
                    conexion.assert_not_called()
                    self.assertEqual(MemoriaChat(archivo).obtener(42)[-2:],
                                     [{"role": "user", "content": "calcula 18 / 12"},
                                      {"role": "assistant", "content": "El resultado exacto es 3/2."}])
                    antes = archivo.read_bytes()
                    status, data = pedir("POST", "/chat", "Vuelos hoy")
                    self.assertEqual((status, data["code"]), (503, "reply_unavailable"))
                    self.assertEqual(archivo.read_bytes(), antes)
                    conexion.assert_called_once_with("openrouter.ai", port=443, timeout=55)
                    remoto.request.assert_called_once()
                    self.assertEqual(remoto.request.call_args.args, ("POST", "/api/v1/chat/completions"))
                    args = json.loads(remoto.request.call_args.kwargs["body"])
                    self.assertEqual(args["model"], "openrouter/free")
                    self.assertNotIn("tools", args)
                    self.assertEqual(args["provider"], {"data_collection": "deny", "zdr": True})
                    self.assertFalse(any(x["content"] == "Turno anterior" for x in args["messages"]))
                    for cuerpo in (
                        b'{"choices":[{"message":{"content":"uno","content":"dos"}}]}',
                        br'{"choices":[{"message":{"content":"\ud800"}}]}',
                        '{"choices":[{"message":{"content":"hola"}}]}'.encode("utf-16"),
                    ):
                        with self.subTest(cuerpo=cuerpo):
                            remoto.getresponse.return_value = SimpleNamespace(status=200, read=lambda _: cuerpo)
                            status, data = pedir("POST", "/chat", "Hola hoy")
                            self.assertEqual((status, data["code"]), (503, "reply_unavailable"))
                            self.assertEqual(archivo.read_bytes(), antes)
                    conexion.reset_mock()
                    remoto.getresponse.return_value = SimpleNamespace(
                        status=200, read=lambda _: '{"choices":[{"message":{"content":"Resultado de prueba 🌙"}}]}'.encode())
                    self.assertEqual(pedir("POST", "/chat", "Hola hoy"),
                                     (200, {"reply": "Resultado de prueba 🌙"}))
                    self.assertEqual(MemoriaChat(archivo).obtener(42)[-2:],
                                     [{"role": "user", "content": "Hola hoy"},
                                      {"role": "assistant", "content": "Resultado de prueba 🌙"}])
                    conexion.assert_called_once()
                    app.memoria_chat.agregar(42, "calcula 18 / 12", "El resultado exacto es 3/2.")
                    app.memoria_chat.agregar(43, "calcula 9 + 3", "El resultado es 12.")
                    compartir_historial = True
                    conexion.reset_mock()
                    self.assertEqual(pedir("POST", "/chat", "al resultado súmale 3"),
                                     (200, {"reply": "El resultado exacto es 9/2."}))
                    conexion.assert_not_called()
                    self.assertEqual(MemoriaChat(archivo).obtener(42)[-1]["content"],
                                     "El resultado exacto es 9/2.")
                    compartir_historial = False
                    app.memoria_chat.agregar(42, "calcula 2 + 5", "El resultado es 7.")
                    with patch.object(app.memoria_chat, "obtener", side_effect=AssertionError("historial privado")):
                        estado, datos = pedir("POST", "/chat", "al resultado súmale 3")
                    self.assertEqual(estado, 200)
                    self.assertIn("Indícame el cálculo original", datos["reply"])
                    conexion.assert_not_called()
                    antes = archivo.read_bytes()
                    with patch("telegram_luna._escribir_estado_privado", side_effect=OSError("fixture")):
                        estado, datos = pedir("POST", "/chat", "calcula 2 + 5")
                        self.assertEqual(estado, 200)
                        self.assertIn("El resultado es 7.", datos["reply"])
                        self.assertIn("no se guardó", datos["reply"])
                        conexion.assert_not_called()
                        estado, datos = pedir("POST", "/chat", "Hola hoy")
                        self.assertEqual(estado, 200)
                        self.assertIn("Resultado de prueba 🌙", datos["reply"])
                        self.assertIn("no se guardó", datos["reply"])
                        conexion.assert_called_once()
                    self.assertEqual(archivo.read_bytes(), antes)
                    buscar.assert_not_called()
                    vuelos.assert_not_called()
            finally:
                servidor.shutdown()
                servidor.server_close()

    def test_arranque_y_reinicio_comparten_propietario_memoria_y_cursor(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            owner, memoria = ruta / "owner", ruta / "memoria.json"
            cursor, bloqueo = ruta / "cursor", ruta / "lock"
            Propietario(owner).autorizar(42, "private")
            luna.guardar_offset(10, cursor)
            clave = "b" * 32
            entorno = {
                "TELEGRAM_TOKEN": "fixture",
                "LUNA_ANDROID_TOKEN": clave,
                "OPENROUTER_API_KEY": "fixture",
                "LUNA_ANDROID_OPENROUTER_FREE": "1",
                "LUNA_ANDROID_SHARE_HISTORY": "1",
            }
            pollers, offsets, mensajes_enviados, respuestas_ctx, servidores = [], [], [], [], []
            adquirir = luna.adquirir_bloqueo

            def iniciar(*args, **kwargs):
                servidor = iniciar_puente(*args, **kwargs, puerto=0)
                servidores.append(servidor)
                return servidor

            def preguntar(texto):
                with self.assertRaises(luna.LunaError):
                    adquirir()
                cliente = http.client.HTTPConnection(*servidores[-1].server_address, timeout=5)
                try:
                    cliente.request("POST", "/chat", json.dumps({"message": texto}),
                                    {"Authorization": f"Bearer {clave}"})
                    respuesta = cliente.getresponse()
                    self.assertEqual(respuesta.status, 200)
                    return json.loads(respuesta.read())["reply"]
                finally:
                    cliente.close()

            def responder_gratis(key, mensajes):
                self.assertEqual(key, "fixture")
                respuestas_ctx.append([m["content"] for m in mensajes])
                return "Respuesta Android uno"

            caso = self

            class TelegramPrueba:
                def get_me(self):
                    return {"username": "fixture"}

                def preparar_long_polling(self):
                    pollers.append(self)

                def actualizaciones(self, offset):
                    offsets.append(offset)
                    if len(offsets) == 1:
                        chat = {"id": 42, "type": "private"}
                        return [
                            {"update_id": 9, "message": {"chat": chat, "text": "Actualización ya procesada"}},
                            {"update_id": 10, "message": {"chat": chat, "text": "Hola desde Telegram"}},
                            {"update_id": 10, "message": {"chat": chat, "text": "Duplicado"}},
                            {"update_id": True, "message": {"chat": chat, "text": "Identificador inválido"}},
                        ]
                    if len(offsets) == 2:
                        caso.assertEqual(preguntar("Hola desde Android"), "Respuesta Android uno")
                        caso.assertEqual(preguntar("calcula 2 + 5"), "El resultado es 7.")
                    elif len(offsets) == 3:
                        caso.assertEqual(comprobar_puente_local(clave, servidores[-1].server_port), {
                            "estado": "autenticado", "propietario_vinculado": True,
                            "chat_configurado": True, "solo_local": True,
                        })
                        caso.assertEqual(preguntar("al resultado súmale 3"), "El resultado exacto es 10.")
                        caso.assertIn("modo local", preguntar("Android tras reinicio"))
                    elif len(offsets) == 4:
                        return [{"update_id": 11, "message": {
                            "chat": {"id": 42, "type": "private"}, "text": "Telegram sin puente"}}]
                    raise KeyboardInterrupt

                def escribiendo(self, chat_id):
                    pass

                def enviar(self, chat_id, respuesta):
                    mensajes_enviados.append((chat_id, respuesta))

            with ExitStack() as stack:
                cambios = {
                    "ROOT": ruta,
                    "LOCK_FILE": bloqueo,
                    "cargar_env": lambda: entorno,
                    "TelegramBot": lambda _: TelegramPrueba(),
                    "MotorIA": lambda config: SimpleNamespace(
                        configurados=["fixture"] if config.get("OPENROUTER_API_KEY") else [], entorno={},
                        responder=lambda _: ("Respuesta Telegram", "fixture", "fixture")),
                    "MemoriaChat": partial(MemoriaChat, memoria),
                    "Propietario": partial(Propietario, owner),
                    "cargar_offset": partial(luna.cargar_offset, cursor),
                    "guardar_offset": partial(luna.guardar_offset, ruta=cursor),
                    "buscar_contexto": lambda _: self.fail("La prueba no puede solicitar búsquedas"),
                }
                stack.enter_context(patch.multiple(luna, **cambios))
                stack.enter_context(patch.object(puente_luna, "iniciar_puente", iniciar))
                stack.enter_context(patch.object(puente_luna, "responder_openrouter_gratis", responder_gratis))
                for reinicio in (False, True):
                    if reinicio:
                        entorno.pop("OPENROUTER_API_KEY")
                        entorno["LUNA_ANDROID_LOCAL_ONLY"] = "1"
                    with self.assertRaises(KeyboardInterrupt):
                        luna.ejecutar()
                    with adquirir():
                        pass
                self.assertEqual(luna.cargar_offset(), 11)
                with patch.object(puente_luna, "iniciar_puente", side_effect=OSError("Puerto ocupado")):
                    with self.assertRaises(KeyboardInterrupt):
                        luna.ejecutar()
                self.assertEqual(luna.cargar_offset(), 12)
                with adquirir():
                    pass

            self.assertEqual(offsets, [10, 11, 11, 11, 12])
            self.assertEqual(len(pollers), 3)
            self.assertEqual(len(set(pollers)), 3)
            self.assertEqual(mensajes_enviados, [(42, "Respuesta Telegram")] * 2)
            self.assertEqual(Propietario(owner).chat_id, 42)
            self.assertIn("Respuesta Telegram", respuestas_ctx[0])
            self.assertEqual(len(respuestas_ctx), 1)
            self.assertEqual([m["content"] for m in MemoriaChat(memoria).obtener(42)], [
                "Hola desde Telegram", "Respuesta Telegram", "Hola desde Android",
                "Respuesta Android uno", "calcula 2 + 5", "El resultado es 7.",
                "al resultado súmale 3", "El resultado exacto es 10.",
                "Telegram sin puente", "Respuesta Telegram",
            ])
