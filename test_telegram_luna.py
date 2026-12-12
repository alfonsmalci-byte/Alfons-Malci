import io
import os
import tempfile
import unittest
from datetime import datetime, timezone
from contextlib import redirect_stdout
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import telegram_luna

from telegram_luna import (
    Aplicacion,
    HttpJsonError,
    LunaError,
    MAX_HISTORY_CHARS,
    MemoriaChat,
    MotorIA,
    Propietario,
    TelegramBot,
    Vigilante,
    cargar_env,
    cargar_offset,
    dividir_texto,
    buscar_contexto,
    comprobar_busquedas_reales,
    comprobar_nueve_conexiones,
    contradice_busqueda_real,
    extraer_texto_documento,
    guardar_offset,
    limpiar_consulta_busqueda,
    limpiar_referencias_internas,
    mensaje_busqueda_fallida,
    necesita_web,
    respuesta_resultados_directos,
    respuesta_cumple_datos_solicitados,
    _puntuacion_modelo,
)


class _TelegramFalso:
    def __init__(self):
        self.enviados = []

    def escribiendo(self, _chat_id):
        pass

    def enviar(self, chat_id, texto):
        self.enviados.append((chat_id, texto))


class _PropietarioFalso:
    def autorizar(self, _chat_id, _tipo_chat):
        return True, False


class _MemoriaFalsa:
    def __init__(self):
        self.guardado = None

    def obtener(self, _chat_id, _consulta=""):
        return []

    def agregar(self, chat_id, pregunta, respuesta):
        self.guardado = (chat_id, pregunta, respuesta)

    def borrar(self, _chat_id):
        pass


class _RendimientoFalso:
    def ordenar(self, nombres):
        return list(nombres)

    def registrar(self, *_args, **_kwargs):
        pass

    def resumen(self, nombres):
        return ", ".join(nombres)


def _aplicacion_falsa(motor):
    app = Aplicacion.__new__(Aplicacion)
    app.telegram = _TelegramFalso()
    app.motor = motor
    app.memoria_chat = _MemoriaFalsa()
    app.propietario = _PropietarioFalso()
    app.vigilante = None
    return app


class ConfiguracionTests(unittest.TestCase):
    def test_check_telegram_autentica_sin_modelo_ni_sondeo(self):
        with (
            patch("telegram_luna.cargar_env", return_value={"TELEGRAM_TOKEN": "fixture"}),
            patch("telegram_luna.TelegramBot") as crear_bot,
            patch("telegram_luna.MotorIA") as crear_motor,
            patch("telegram_luna.adquirir_bloqueo") as adquirir_bloqueo,
            redirect_stdout(io.StringIO()) as salida,
        ):
            bot = crear_bot.return_value
            bot.get_me.return_value = {"username": "fixture_bot"}
            self.assertEqual(telegram_luna.ejecutar(check_telegram=True), 0)
            bot.get_me.assert_called_once_with()
            bot.verificar_sin_webhook.assert_called_once_with()
            bot.preparar_long_polling.assert_not_called()
            bot.actualizaciones.assert_not_called()
            crear_motor.assert_not_called()
            adquirir_bloqueo.assert_not_called()
            self.assertIn("@fixture_bot", salida.getvalue())

    def test_comprobacion_webhook_no_cambia_estado_ni_muestra_url(self):
        for resultado, error in (
            ({"url": ""}, None),
            ({"url": "https://example.org/privado"}, "webhook activo"),
            ({}, "estado de webhook verificable"),
        ):
            with self.subTest(resultado=resultado):
                metodos = []

                def solicitar(url, **_kwargs):
                    metodos.append(url.rsplit("/", 1)[-1])
                    return {"ok": True, "result": resultado}

                bot = TelegramBot("123:fixture", solicitante=solicitar)
                if error is None:
                    bot.preparar_long_polling()
                else:
                    with self.assertRaisesRegex(LunaError, error) as fallo:
                        bot.preparar_long_polling()
                    self.assertNotIn("example.org", str(fallo.exception))
                self.assertEqual(metodos, ["getWebhookInfo"])

    def test_arranque_libera_bloqueo_si_telegram_usa_webhook(self):
        with (
            patch("telegram_luna.cargar_env", return_value={"TELEGRAM_TOKEN": "fixture"}),
            patch("telegram_luna.TelegramBot") as crear_bot,
            patch("telegram_luna.MotorIA", return_value=SimpleNamespace(configurados=["fixture"])),
            patch("telegram_luna.Aplicacion"),
            patch("telegram_luna.cargar_offset", return_value=42),
            patch("telegram_luna.adquirir_bloqueo") as adquirir,
            patch("telegram_luna.Vigilante") as vigilante,
            redirect_stdout(io.StringIO()),
        ):
            bot = crear_bot.return_value
            bot.preparar_long_polling.side_effect = LunaError("webhook activo")
            with self.assertRaisesRegex(LunaError, "webhook activo"):
                telegram_luna.ejecutar()
            adquirir.return_value.close.assert_called_once_with()
            bot.actualizaciones.assert_not_called()
            vigilante.assert_not_called()

    def test_carga_env_con_comillas_y_export(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text('A="uno"\nexport B=dos\n# comentario\n', encoding="utf-8")
            with patch.dict(os.environ, {"A": "valor-viejo"}):
                valores = cargar_env(ruta)
                self.assertEqual(os.environ["A"], "uno")
        self.assertEqual(valores, {"A": "uno", "B": "dos"})

    def test_divide_respuesta_para_telegram(self):
        partes = dividir_texto("a" * 100, limite=30)
        self.assertGreater(len(partes), 1)
        self.assertTrue(all(len(parte) <= 30 for parte in partes))
        self.assertEqual("".join(partes), "a" * 100)

    def test_detecta_consulta_web(self):
        self.assertTrue(necesita_web("Busca en Internet noticias de hoy"))
        self.assertTrue(necesita_web("Hazme una búsqueda online sobre Albania"))
        self.assertTrue(necesita_web("/buscar@LacKurbin_bot Albania"))
        self.assertTrue(necesita_web("/busca un vuelo Tirana Malpensa"))
        self.assertFalse(necesita_web("Hola, ¿qué tal?"))

    def test_limpia_comando_antes_de_buscar(self):
        with patch("telegram_luna.search_web", return_value=([{"title": "ok"}], [])) as buscar:
            consulta, resultados, _ = buscar_contexto(
                "Busca en Internet noticias de Albania hoy"
            )
        self.assertEqual(consulta, "noticias de Albania hoy")
        buscar.assert_called_once_with("noticias de Albania hoy")
        self.assertEqual(resultados[0]["title"], "ok")

    def test_limpia_el_alias_busca_usado_en_la_captura(self):
        consulta = limpiar_consulta_busqueda(
            "/busca el primer bilieto desde Albania a milano malpense"
        )
        self.assertEqual(
            consulta,
            "el primer bilieto desde Albania a milano malpense",
        )

    def test_bloquea_falsa_negacion_de_internet(self):
        self.assertTrue(contradice_busqueda_real("No tengo acceso a Internet."))
        self.assertTrue(contradice_busqueda_real("Abre tu navegador y obtén una API key."))
        self.assertFalse(contradice_busqueda_real("Encontré dos noticias recientes."))

    def test_fallo_no_inventa_resultados(self):
        mensaje = mensaje_busqueda_fallida("Albania", ["gdelt devolvió 0 resultados"])
        self.assertIn("no voy a inventar", mensaje)
        self.assertIn("gdelt", mensaje)

    def test_respuesta_directa_contiene_resultados_reales(self):
        texto = respuesta_resultados_directos(
            "Albania",
            [{"title": "Titular", "snippet": "Resumen", "url": "https://x.test"}],
        )
        self.assertIn("Resultados web encontrados", texto)
        self.assertIn("Titular", texto)
        self.assertIn("https://x.test", texto)

    def test_rechaza_respuesta_generica_para_peticion_de_precio(self):
        self.assertFalse(
            respuesta_cumple_datos_solicitados(
                "coche en venta en Laç por 1000 euros",
                "Pasos para encontrarlo: abre un buscador y revisa los resultados.",
            )
        )
        self.assertTrue(
            respuesta_cumple_datos_solicitados(
                "coche en venta en Laç por 1000 euros",
                "Golf 2005 en Laç: precio 1.000 €. Fuente comprobada.",
            )
        )

    def test_oculta_nombre_interno_del_contexto(self):
        texto = limpiar_referencias_internas(
            "En el bloque **CONTEXTO WEB** no aparece el precio."
        )
        self.assertNotIn("CONTEXTO WEB", texto)
        self.assertIn("resultados consultados", texto)


class MotorIATests(unittest.TestCase):
    def test_comprueba_exactamente_las_nueve_conexiones(self):
        entorno = {
            "GROQ_API_KEY": "a",
            "GEMINI_API_KEY": "b",
            "CEREBRAS_API_KEY": "c",
            "OPENROUTER_API_KEY": "d",
            "DEEPSEEK_API_KEY": "e",
            "OPENAI_API_KEY": "f",
            "TELEGRAM_TOKEN": "1:t",
            "TAVILY_API_KEY": "g",
            "BRAVE_SEARCH_API_KEY": "h",
        }
        motor = MotorIA(entorno, rendimiento=_RendimientoFalso())
        salud = {
            nombre: (True, "activo")
            for nombre in ("groq", "gemini", "cerebras", "openrouter", "deepseek", "openai")
        }
        with patch.object(motor, "comprobar_salud", return_value=salud), patch(
            "telegram_luna.comprobar_busquedas_reales",
            return_value={
                "tavily": (True, "búsqueda real"),
                "brave": (True, "búsqueda real"),
            },
        ):
            estados = comprobar_nueve_conexiones(
                entorno,
                motor,
                telegram_ok=True,
                probar_busquedas=True,
            )
        self.assertEqual(len(estados), 9)
        self.assertTrue(all(ok for ok, _detalle in estados.values()))

    def test_cuota_agotada_pausa_el_proveedor_entre_consultas(self):
        motor = MotorIA(
            {"GROQ_API_KEY": "ficticia", "GEMINI_API_KEY": "ficticia", "LUNA_PROVIDERS": "groq,groq,gemini"},
            rendimiento=_RendimientoFalso(),
        )

        def completar(proveedor, _modelo, _mensajes):
            if proveedor.nombre == "groq":
                raise HttpJsonError(429, "límite")
            return "respuesta"

        self.assertEqual(motor.configurados, ["groq", "gemini"])
        with patch.object(motor, "_listar_modelos", return_value=["modelo"]), patch.object(
            motor, "_completar", side_effect=completar
        ) as llamar:
            with patch("telegram_luna.time.monotonic", return_value=100):
                self.assertEqual(motor.responder([])[1], "gemini")
            with patch("telegram_luna.time.monotonic", return_value=101):
                self.assertEqual(motor.responder([])[1], "gemini")
            with patch("telegram_luna.time.monotonic", return_value=161):
                self.assertEqual(motor.responder([])[1], "gemini")

        self.assertEqual(
            [llamada.args[0].nombre for llamada in llamar.call_args_list],
            ["groq", "gemini", "gemini", "groq", "gemini"],
        )

    def test_busquedas_reales_prueban_tavily_y_brave_una_vez(self):
        entorno = {
            "TAVILY_API_KEY": "tavily",
            "BRAVE_SEARCH_API_KEY": "brave",
        }
        resultado = [{"title": "Python", "url": "https://python.org"}]
        with patch("telegram_luna.tavily_search", return_value=resultado) as tavily, patch(
            "telegram_luna.brave_search", return_value=resultado
        ) as brave:
            estados = comprobar_busquedas_reales(entorno)
        self.assertTrue(estados["tavily"][0])
        self.assertTrue(estados["brave"][0])
        tavily.assert_called_once()
        brave.assert_called_once()

    def test_diagnostico_normal_no_gasta_busquedas(self):
        entorno = {
            "GROQ_API_KEY": "a",
            "TELEGRAM_TOKEN": "1:t",
            "TAVILY_API_KEY": "g",
            "BRAVE_SEARCH_API_KEY": "h",
        }
        motor = MotorIA(entorno, rendimiento=_RendimientoFalso())
        with patch.object(
            motor,
            "comprobar_salud",
            return_value={"groq": (True, "autenticación OK")},
        ), patch("telegram_luna.tavily_search") as tavily, patch(
            "telegram_luna.brave_search"
        ) as brave:
            estados = comprobar_nueve_conexiones(
                entorno,
                motor,
                telegram_ok=True,
            )
        tavily.assert_not_called()
        brave.assert_not_called()
        self.assertIn("no ejecutada", estados["tavily"][1])
        self.assertIn("no ejecutada", estados["brave"][1])

    def test_modelo_estable_mas_nuevo_recibe_mayor_puntuacion(self):
        self.assertGreater(
            _puntuacion_modelo("gemini", "gemini-4.0-flash"),
            _puntuacion_modelo("gemini", "gemini-2.5-flash"),
        )
        self.assertGreater(
            _puntuacion_modelo("openai", "gpt-6-mini"),
            _puntuacion_modelo("openai", "gpt-5-mini"),
        )

    def test_cambia_de_proveedor_si_el_primero_falla(self):
        llamadas = []

        def falso(url, **kwargs):
            llamadas.append(url)
            if url.endswith("/models"):
                return {"data": [{"id": "modelo-chat"}]}
            if "api.groq.com" in url:
                raise HttpJsonError(429, "límite")
            return {"choices": [{"message": {"content": "respuesta real"}}]}

        motor = MotorIA(
            {
                "GROQ_API_KEY": "secreto-a",
                "GEMINI_API_KEY": "secreto-b",
                "LUNA_PROVIDERS": "groq,gemini",
            },
            solicitante=falso,
            rendimiento=_RendimientoFalso(),
        )
        texto, proveedor, _ = motor.responder([{"role": "user", "content": "hola"}])
        self.assertEqual(texto, "respuesta real")
        self.assertEqual(proveedor, "gemini")
        self.assertTrue(any("api.groq.com" in url for url in llamadas))
        self.assertTrue(any("generativelanguage.googleapis.com" in url for url in llamadas))

    def test_adapta_max_tokens_si_api_lo_pide(self):
        cuerpos = []

        def falso(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [{"id": "openrouter/free"}]}
            cuerpos.append(kwargs["cuerpo"].copy())
            if len(cuerpos) == 1:
                raise HttpJsonError(400, "max_completion_tokens no admitido")
            return {"choices": [{"message": {"content": "ok"}}]}

        motor = MotorIA(
            {"OPENROUTER_API_KEY": "secreto", "LUNA_PROVIDERS": "openrouter"},
            solicitante=falso,
            rendimiento=_RendimientoFalso(),
        )
        texto, _, _ = motor.responder([{"role": "user", "content": "hola"}])
        self.assertEqual(texto, "ok")
        self.assertIn("max_completion_tokens", cuerpos[0])
        self.assertIn("max_tokens", cuerpos[1])

    def test_informa_cuando_no_hay_claves(self):
        motor = MotorIA(
            {"LUNA_PROVIDERS": "groq"},
            solicitante=lambda *_a, **_k: {},
            rendimiento=_RendimientoFalso(),
        )
        self.assertEqual(motor.configurados, [])
        with self.assertRaisesRegex(Exception, "no hay proveedores configurados"):
            motor.responder([{"role": "user", "content": "hola"}])

    def test_salud_detecta_api_activa_y_caida_sin_generar(self):
        llamadas = []

        def falso(url, **kwargs):
            llamadas.append((url, kwargs))
            if "api.groq.com" in url:
                return {"data": [{"id": "modelo-chat"}]}
            raise HttpJsonError(503, "temporalmente fuera de servicio")

        motor = MotorIA(
            {
                "GROQ_API_KEY": "secreto-a",
                "GEMINI_API_KEY": "secreto-b",
                "LUNA_PROVIDERS": "groq,gemini",
            },
            solicitante=falso,
            rendimiento=_RendimientoFalso(),
        )
        estados = motor.comprobar_salud()
        self.assertEqual(
            estados["groq"],
            (True, "autenticación OK; 1 modelo(s) visibles"),
        )
        self.assertEqual(estados["gemini"], (False, "HTTP 503"))
        self.assertTrue(all(item[1].get("cuerpo") is None for item in llamadas))

    def test_imagen_solo_usa_proveedor_multimodal(self):
        cuerpos = []

        def falso(url, **kwargs):
            if url.endswith("/models"):
                return {"data": [{"id": "gemini-2.5-flash"}]}
            cuerpos.append(kwargs["cuerpo"])
            return {"choices": [{"message": {"content": "veo una bicicleta"}}]}

        motor = MotorIA(
            {
                "GROQ_API_KEY": "solo-texto",
                "GEMINI_API_KEY": "vision",
                "LUNA_PROVIDERS": "groq,gemini",
            },
            solicitante=falso,
            rendimiento=_RendimientoFalso(),
        )
        texto, proveedor, _ = motor.responder_imagen(
            [{"role": "user", "content": "¿Qué ves?"}],
            b"imagen",
            "image/jpeg",
        )
        self.assertEqual(texto, "veo una bicicleta")
        self.assertEqual(proveedor, "gemini")
        contenido = cuerpos[0]["messages"][0]["content"]
        self.assertEqual(contenido[0]["type"], "text")
        self.assertTrue(contenido[1]["image_url"]["url"].startswith("data:image/jpeg;base64,"))

    def test_audio_se_transcribe_con_groq(self):
        llamadas = []

        def multipart(url, **kwargs):
            llamadas.append((url, kwargs))
            return {"text": "enciende la búsqueda"}

        motor = MotorIA(
            {"GROQ_API_KEY": "secreto"},
            solicitante_multipart=multipart,
            rendimiento=_RendimientoFalso(),
        )
        texto = motor.transcribir_audio(b"audio", "nota.ogg", "audio/ogg")
        self.assertEqual(texto, "enciende la búsqueda")
        self.assertIn("audio/transcriptions", llamadas[0][0])
        self.assertEqual(llamadas[0][1]["campos"]["model"], "whisper-large-v3-turbo")


    def test_audio_rechaza_transcripcion_nula(self):
        motor = MotorIA(
            {"GROQ_API_KEY": "ficticia", "GROQ_TRANSCRIPTION_MODEL": " "},
            solicitante_multipart=lambda *_args, **_kwargs: {"text": None},
            rendimiento=_RendimientoFalso(),
        )
        with self.assertRaisesRegex(LunaError, "transcripción llegó vacía"):
            motor.transcribir_audio(b"audio")


class DocumentosTests(unittest.TestCase):
    def test_extrae_txt_utf16_con_marca_de_codificacion(self):
        self.assertEqual(extraer_texto_documento("Información".encode("utf-16"), "nota.txt"), "Información")

    def test_extrae_txt(self):
        self.assertEqual(
            extraer_texto_documento(b"Hola Luna", "nota.txt", "text/plain"),
            "Hola Luna",
        )

    def test_acepta_archivos_de_codigo_poliglota(self):
        casos = {
            "motor.rs": "fn main() {}",
            "servidor.go": "package main",
            "app.js": "const luna = true;",
            "consulta.sql": "SELECT 1;",
            "Main.kt": "fun main() {}",
        }
        for nombre, contenido in casos.items():
            self.assertEqual(
                extraer_texto_documento(contenido.encode(), nombre), contenido
            )

    def test_extrae_docx_sin_ejecutar_contenido(self):
        xml = b"""<?xml version='1.0'?>
        <w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'>
          <w:body><w:p><w:r><w:t>Primer texto</w:t></w:r></w:p>
          <w:p><w:r><w:t>Segundo texto</w:t></w:r></w:p></w:body>
        </w:document>"""
        salida = io.BytesIO()
        with zipfile.ZipFile(salida, "w") as archivo:
            archivo.writestr("word/document.xml", xml)
        texto = extraer_texto_documento(
            salida.getvalue(),
            "prueba.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(texto, "Primer texto\nSegundo texto")

    def test_rechaza_formato_desconocido(self):
        with self.assertRaisesRegex(Exception, "Formato no admitido"):
            extraer_texto_documento(b"x", "programa.exe")


class MemoriaYPropietarioTests(unittest.TestCase):
    def test_memoria_persiste_y_se_borra(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "hola", "buenas")
            recargada = MemoriaChat(ruta)
            self.assertEqual(len(recargada.obtener(123)), 2)
            self.assertEqual(os.stat(ruta).st_mode & 0o777, 0o600)
            recargada.borrar(123)
            self.assertEqual(recargada.obtener(123), [])

    def test_recupera_turno_antiguo_sin_mezclar_chats_ni_borrar_historial(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "Proyecto molino", "Presupuesto estimado")
            memoria.agregar(456, "Proyecto molino", "Datos de otro chat")
            for indice in range(12):
                memoria.agregar(123, f"Pregunta {indice}", f"Respuesta {indice}")

            recargada = MemoriaChat(ruta)
            historial = recargada.obtener(123, "¿Recuerdas el molino?")
            self.assertEqual(historial[0]["content"], "Proyecto molino")
            self.assertEqual(historial[-1]["content"], "Respuesta 11")
            self.assertNotIn("Datos de otro chat", [m["content"] for m in historial])
            self.assertEqual(len(recargada.datos["123"]), 26)
            self.assertLessEqual(len(historial), 16)

    def test_recuerda_terminos_de_respuestas_antiguas_sin_mezclar_chats(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "¿Cómo llamaremos el proyecto?", "El código propuesto es Ámbar.")
            memoria.agregar(456, "Proyecto", "Ámbar de otro chat")
            for indice in range(12):
                memoria.agregar(123, f"Pregunta {indice}", f"Respuesta {indice}")

            antes = ruta.read_bytes()
            historial = MemoriaChat(ruta).obtener(123, "¿A qué se refería ambar?")
            self.assertEqual(
                [mensaje["content"] for mensaje in historial[:2]],
                ["¿Cómo llamaremos el proyecto?", "El código propuesto es Ámbar."],
            )
            self.assertEqual(historial[-1]["content"], "Respuesta 11")
            self.assertNotIn("Ámbar de otro chat", [mensaje["content"] for mensaje in historial])
            self.assertEqual(ruta.read_bytes(), antes)

    def test_memoria_danada_no_se_reemplaza(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            ruta.write_bytes(b'{"123":')
            with self.assertRaisesRegex(LunaError, "se conservó"):
                MemoriaChat(ruta)
            self.assertEqual(ruta.read_bytes(), b'{"123":')

    def test_memoria_con_claves_duplicadas_se_conserva_al_iniciar(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            for contenido in (
                b'{"123":[{"role":"user","content":"original"}],"123":[]}',
                b'{"123":[{"role":"user","content":"original","content":"otro"}]}',
            ):
                with self.subTest(contenido=contenido):
                    ruta.write_bytes(contenido)
                    with self.assertRaisesRegex(LunaError, "se conservó"):
                        MemoriaChat(ruta)
                    self.assertEqual(ruta.read_bytes(), contenido)

    def test_memoria_unicode_invalida_se_conserva_al_iniciar(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            for contenido in (
                br'{"123":[{"role":"user","content":"\ud800"}]}',
                br'{"123":[{"role":"user","content":"hola","nota":"\udfff"}]}',
            ):
                with self.subTest(contenido=contenido):
                    ruta.write_bytes(contenido)
                    with self.assertRaisesRegex(LunaError, "se conservó"):
                        MemoriaChat(ruta)
                    self.assertEqual(ruta.read_bytes(), contenido)

    def test_memoria_rechaza_un_turno_invalido_y_permite_el_siguiente(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "Inicio", "Guardado")
            antes = ruta.read_bytes()
            with self.assertRaisesRegex(LunaError, "se conservó"):
                memoria.agregar(123, "Turno inválido", "texto " + chr(0xD800))
            self.assertEqual(ruta.read_bytes(), antes)
            self.assertEqual(memoria.obtener(123), MemoriaChat(ruta).obtener(123))
            memoria.agregar(123, "Turno válido", "🌙")
            self.assertEqual([mensaje["content"] for mensaje in MemoriaChat(ruta).obtener(123)],
                             ["Inicio", "Guardado", "Turno válido", "🌙"])

    def test_memoria_unicode_valida_se_puede_volver_a_guardar(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            ruta.write_bytes(br'{"123":[{"role":"user","content":"\ud83c\udf19"}]}')
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "¿Sigues ahí?", "Sí")
            historial = MemoriaChat(ruta).obtener(123)
            self.assertEqual([mensaje["content"] for mensaje in historial], ["🌙", "¿Sigues ahí?", "Sí"])
            self.assertIn("🌙".encode("utf-8"), ruta.read_bytes())

    def test_respuesta_larga_conserva_el_turno_reciente(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            memoria = MemoriaChat(ruta)
            memoria.agregar(123, "pregunta", "x" * (MAX_HISTORY_CHARS + 1))
            historial = MemoriaChat(ruta).obtener(123)
            self.assertEqual([mensaje["role"] for mensaje in historial], ["user", "assistant"])
            self.assertEqual(historial[0]["content"], "pregunta")

    def test_propietario_corrupto_no_permite_volver_a_vincular(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".telegram_owner"
            ruta.write_text("propietario inválido")
            with self.assertRaisesRegex(LunaError, "propietario existente"):
                Propietario(ruta)

    def test_primer_chat_privado_se_vincula_y_otro_no(self):
        with tempfile.TemporaryDirectory() as temporal:
            propietario = Propietario(Path(temporal) / ".telegram_owner")
            self.assertEqual(propietario.autorizar(10, "private"), (True, True))
            self.assertEqual(propietario.autorizar(10, "private"), (True, False))
            self.assertEqual(propietario.autorizar(11, "private"), (False, False))

    def test_grupo_no_puede_reclamar_bot_sin_propietario(self):
        with tempfile.TemporaryDirectory() as temporal:
            propietario = Propietario(Path(temporal) / ".telegram_owner")
            self.assertEqual(propietario.autorizar(-100, "group"), (False, False))

    def test_estado_privado_rechaza_enlaces_y_archivos_no_regulares(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            original = root / "archivo"
            original.write_text("123")
            enlace = root / "enlace"
            enlace.symlink_to(original)
            for cargar in (MemoriaChat, Propietario, cargar_offset):
                with self.subTest(cargar=cargar.__name__):
                    with self.assertRaises(LunaError):
                        cargar(enlace)
            self.assertTrue(enlace.is_symlink())
            self.assertEqual(original.read_text(), "123")

            canal = root / "canal"
            os.mkfifo(canal)
            with self.assertRaisesRegex(LunaError, "cursor"):
                cargar_offset(canal)

    def test_cursor_demasiado_grande_se_conserva(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram_offset.json"
            ruta.write_bytes(b"1" * 65)
            with self.assertRaisesRegex(LunaError, "cursor"):
                cargar_offset(ruta)
            self.assertEqual(ruta.read_bytes(), b"1" * 65)

    def test_cursor_danado_no_se_confunde_con_primera_ejecucion(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram_offset.json"
            self.assertIsNone(cargar_offset(ruta))
            ruta.write_text("estado dañado")
            with self.assertRaisesRegex(LunaError, "cursor"):
                cargar_offset(ruta)
            self.assertEqual(ruta.read_text(), "estado dañado")

    def test_error_de_escritura_del_cursor_conserva_valor_anterior(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram_offset.json"
            guardar_offset(321, ruta)
            with patch("telegram_luna.os.fsync", side_effect=OSError("disco")):
                with self.assertRaisesRegex(LunaError, "guardar el cursor"):
                    guardar_offset(322, ruta)
            self.assertEqual(cargar_offset(ruta), 321)
            self.assertEqual(list(ruta.parent.glob("*.tmp")), [])

    def test_offset_persiste_con_permisos_privados(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram_offset.json"
            guardar_offset(321, ruta)
            self.assertEqual(cargar_offset(ruta), 321)
            self.assertEqual(os.stat(ruta).st_mode & 0o777, 0o600)


class TelegramTests(unittest.TestCase):
    def test_fecha_y_hora_se_resuelven_localmente_en_telegram(self):
        app = _aplicacion_falsa(object())
        instante = datetime(2026, 12, 10, 23, 58, tzinfo=timezone.utc)

        from cerebro_local_luna import responder_local

        with patch("telegram_luna.responder_local", side_effect=lambda texto: responder_local(texto, instante)), patch(
            "telegram_luna.buscar_contexto", side_effect=AssertionError("No se debe usar la web")
        ):
            app.manejar({
                "chat": {"id": 1, "type": "private"}, "text": "Hola, ¿qué día es hoy?"
            })
            app.manejar({
                "chat": {"id": 1, "type": "private"}, "text": "¿Qué hora es ahora, por favor?"
            })

        self.assertEqual(app.telegram.enviados[-2:], [
            (1, "Hoy es jueves 10 de diciembre de 2026."),
            (1, "Son las 23:58 (hora local del dispositivo)."),
        ])

    def test_calcula_expresion_acotada_sin_modelo_ni_busqueda(self):
        app = _aplicacion_falsa(object())
        with patch("telegram_luna.buscar_contexto", side_effect=AssertionError("No usar la web")):
            for pregunta, esperado in (
                ("¿Cuánto es -9 × 7?", "El resultado es -63."),
                ("calcula 18 / 12", "El resultado exacto es 3/2."),
                ("calcula 8÷0", "La división por cero no está definida."),
                ("calcula 3 - -4", "El resultado es 7."),
                ("calcula +12 + 34", "El resultado es 46."),
                ("¿Cuánto es 15 % de 25?", "El resultado exacto es 15/4."),
                ("calcula 0,1 + 0.2", "El resultado exacto es 3/10."),
                ("calcula 2,5 % de 15,5", "El resultado exacto es 31/80."),
                ("calcula 1,5 / 0,5", "El resultado exacto es 3."),
            ):
                with self.subTest(pregunta=pregunta):
                    app.manejar({"chat": {"id": 1, "type": "private"}, "text": pregunta})
                    self.assertEqual(app.telegram.enviados[-1], (1, esperado))
                    self.assertEqual(app.memoria_chat.guardado, (1, pregunta, esperado))

    def test_seguimiento_de_calculo_usa_el_ultimo_turno_del_mismo_chat(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "memoria_telegram.json"
            app = _aplicacion_falsa(object())
            app.memoria_chat = MemoriaChat(ruta)
            with patch("telegram_luna.buscar_contexto", side_effect=AssertionError("No usar la web")):
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "calcula 2 + 5"})
                self.assertEqual(app.telegram.enviados[-1], (1, "El resultado es 7."))
                app.memoria_chat = MemoriaChat(ruta)
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "Al resultado súmale 3"})
                self.assertEqual(app.telegram.enviados[-1], (1, "El resultado exacto es 10."))

                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "calcula 3/2"})
                app.manejar({"chat": {"id": 2, "type": "private"}, "text": "al resultado réstale 1"})
                self.assertIn("No encuentro", app.telegram.enviados[-1][1])
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "al resultado réstale 1"})
                self.assertEqual(app.telegram.enviados[-1], (1, "El resultado exacto es 1/2."))
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "calcula 15% de 25"})
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "al resultado súmale 1"})
                self.assertEqual(app.telegram.enviados[-1], (1, "El resultado exacto es 19/4."))
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "calcula 0,1 + 0,2"})
                app.manejar({"chat": {"id": 1, "type": "private"}, "text": "al resultado réstale 0,05"})
                self.assertEqual(app.telegram.enviados[-1], (1, "El resultado exacto es 1/4."))

    def test_calculo_local_no_interpreta_fragmentos_ni_entrada_no_admitida(self):
        from cerebro_local_luna import responder_local

        for pregunta in (
            "Busca vuelos del 8/12", "8/12", "calcula 1000000000 + 2", "calcula 2+2+1",
            "calcula 2 ** 8", "calcula 3.1415927 * 2", "calcula 5/2; otra cosa", "calcula llama(2+2)",
            "calcula 15 % de 25 y descuenta el IVA", "calcula 15 % 25",
        ):
            with self.subTest(pregunta=pregunta):
                self.assertIsNone(responder_local(pregunta))

    def test_hora_de_otro_lugar_no_se_confunde_con_hora_local(self):
        from cerebro_local_luna import responder_local

        self.assertIsNone(responder_local("¿Qué hora es ahora en Tokio?"))
        self.assertIsNone(responder_local("¿Qué fecha es hoy en Nueva York?"))


    def test_busqueda_concreta_sin_precio_no_llama_modelo(self):
        class MotorFalso:
            def responder(self, _mensajes):
                raise AssertionError("no debe inventar una respuesta sin precio")

        resultado = {
            "title": "Portal general de coches en Albania",
            "url": "https://coches.test/albania",
            "snippet": "Compra y venta de vehículos",
            "source": "brave",
            "evidencia": {
                "exacta": False,
                "relevancia": 0.4,
                "faltan": ["precio"],
            },
        }
        app = _aplicacion_falsa(MotorFalso())
        with patch(
            "telegram_luna.buscar_contexto",
            return_value=(
                "coche en venta en Laç Kurbin por 1000 euros",
                [resultado],
                [],
            ),
        ):
            app.manejar(
                {
                    "chat": {"id": 1, "type": "private"},
                    "text": "/busca coche en venta en Laç Kurbin por 1000 euros",
                }
            )
        respuesta = app.telegram.enviados[-1][1]
        self.assertIn("no encontró un resultado verificable", respuesta)
        self.assertIn("NO exactos", respuesta)

    def test_get_me_no_expone_token_en_cuerpo(self):
        llamadas = []

        def falso(url, **kwargs):
            llamadas.append((url, kwargs))
            return {"ok": True, "result": {"username": "LunaBot", "is_bot": True, "id": 123}}

        bot = TelegramBot("123:secreto", solicitante=falso)
        self.assertEqual(bot.get_me()["username"], "LunaBot")
        self.assertNotIn("123:secreto", str(llamadas[0][1]))

    def test_get_me_rechaza_exito_sin_identidad_de_bot(self):
        for resultado in (
            None, {},
            {"username": "LunaBot", "is_bot": False, "id": 123},
            {"username": "LunaBot", "is_bot": True, "id": True},
            {"username": " ", "is_bot": True, "id": 123},
        ):
            with self.subTest(resultado=resultado):
                bot = TelegramBot("123:fixture", solicitante=lambda *_a, **_k: {
                    "ok": True, "result": resultado,
                })
                with self.assertRaisesRegex(LunaError, "identidad de bot verificable"):
                    bot.get_me()

    def test_sondeo_rechaza_respuestas_incompletas_sin_confundirlas_con_cola_vacia(self):
        for respuesta in ([], {"ok": "true"}, {"ok": True}, {"ok": True, "result": [None]}):
            with self.subTest(respuesta=respuesta):
                bot = TelegramBot("123:fixture", solicitante=lambda *_a, **_k: respuesta)
                with self.assertRaisesRegex(LunaError, "verificable"):
                    bot.actualizaciones(42)
        bot = TelegramBot("123:fixture", solicitante=lambda *_a, **_k: {"ok": True, "result": []})
        self.assertEqual(bot.actualizaciones(42), [])

    def test_comando_automejora_devuelve_estado_sin_llamar_modelo(self):
        class MotorFalso:
            def responder(self, _mensajes):
                raise AssertionError("no debe llamar al modelo")

        app = _aplicacion_falsa(MotorFalso())
        app._estado_automejora = lambda: "🧠 siete agentes activos"
        app.manejar(
            {"chat": {"id": 1, "type": "private"}, "text": "/automejora"}
        )
        self.assertIn("siete agentes", app.telegram.enviados[-1][1])

    def test_comando_reparar_fuerza_ciclo_seguro(self):
        class MotorFalso:
            pass

        app = _aplicacion_falsa(MotorFalso())
        app._forzar_automejora = lambda actualizar=False: (
            "actualización comprobada" if actualizar else "reparación comprobada"
        )
        app.manejar(
            {"chat": {"id": 1, "type": "private"}, "text": "/reparar"}
        )
        self.assertIn("reparación comprobada", app.telegram.enviados[-1][1])

    def test_comando_lenguajes_no_llama_al_modelo(self):
        class MotorFalso:
            def responder(self, _mensajes):
                raise AssertionError("no debe llamar al modelo")

        app = _aplicacion_falsa(MotorFalso())
        with patch("telegram_luna.resumen_poliglota", return_value="🌐 38 lenguajes"):
            app.manejar(
                {"chat": {"id": 1, "type": "private"}, "text": "/lenguajes"}
            )
        self.assertIn("lenguajes", app.telegram.enviados[-1][1])

    def test_no_llama_al_modelo_si_toda_busqueda_falla(self):
        class MotorFalso:
            def responder(self, _mensajes):
                raise AssertionError("no debe llamarse")

        app = _aplicacion_falsa(MotorFalso())
        with patch(
            "telegram_luna.buscar_contexto",
            return_value=("Albania", [], ["fuentes sin respuesta"]),
        ):
            app.manejar(
                {"chat": {"id": 1, "type": "private"}, "text": "/buscar Albania"}
            )
        self.assertIn("no voy a inventar", app.telegram.enviados[-1][1])

    def test_vuelo_usa_motor_estructurado_y_no_modelo(self):
        class MotorFalso:
            entorno = {"SERPAPI_API_KEY": "secreta"}

            def responder(self, _mensajes):
                raise AssertionError("un vuelo estructurado no debe llamar al modelo")

        app = _aplicacion_falsa(MotorFalso())
        respuesta = "✈️ Entendí TIA → MXP; falta la fecha exacta."
        with patch(
            "telegram_luna.responder_consulta_vuelo",
            return_value=respuesta,
        ) as resolver:
            app.manejar(
                {
                    "chat": {"id": 1, "type": "private"},
                    "text": "/busca primer bilieto Albania a Milano Malpense",
                }
            )
        resolver.assert_called_once()
        self.assertEqual(app.telegram.enviados[-1][1], respuesta)
        self.assertEqual(app.memoria_chat.guardado[2], respuesta)

    def test_vuelo_con_clave_no_envia_solicitudes_de_inventario(self):
        app = _aplicacion_falsa(SimpleNamespace(entorno={"SERPAPI_API_KEY": "sintetica"}))
        with patch("viajes_luna.urllib.request.urlopen") as red:
            app.manejar({
                "chat": {"id": 1, "type": "private"},
                "text": "/busca vuelo TIA a MXP el 27/09/2099",
            })
        red.assert_not_called()
        self.assertIn("coste cero", app.telegram.enviados[-1][1])

    def test_diagnosticos_con_clave_no_consultan_la_cuenta_serpapi(self):
        entorno = {"SERPAPI_API_KEY": "sintetica"}
        motor = SimpleNamespace(
            entorno=entorno, configurados=["groq"], rendimiento=SimpleNamespace(datos={}),
        )
        estados = dict.fromkeys(telegram_luna.ORDEN_CONEXIONES, (True, "fixture"))
        salida = io.StringIO()
        with (
            patch("telegram_luna.cargar_env", return_value=entorno),
            patch("telegram_luna.TelegramBot"),
            patch("telegram_luna.MotorIA", return_value=motor),
            patch("telegram_luna.comprobar_nueve_conexiones", return_value=estados),
            patch("telegram_luna.comprobar_respuestas_ia_reales", return_value={"groq": (True, "fixture")}),
            patch("telegram_luna.comprobar_nube"),
            patch("telegram_luna.formatear_estado_nube", return_value="Nube simulada"),
            patch("viajes_luna.urllib.request.urlopen") as red,
            redirect_stdout(salida),
        ):
            self.assertIn("coste cero", _aplicacion_falsa(motor)._diagnostico())
            self.assertEqual(telegram_luna.ejecutar(check_only=True), 0)
            self.assertEqual(telegram_luna.ejecutar(check_real=True), 0)
        self.assertEqual(salida.getvalue().count("coste cero"), 2)
        red.assert_not_called()

    def test_sustituye_negacion_del_modelo_por_resultados(self):
        class MotorFalso:
            def responder(self, _mensajes):
                return "No tengo acceso a Internet.", "groq", "modelo"

        resultado = {
            "title": "Titular comprobado",
            "url": "https://medio.test/noticia",
            "snippet": "Resumen comprobado",
            "source": "gdelt",
        }
        app = _aplicacion_falsa(MotorFalso())
        with patch(
            "telegram_luna.buscar_contexto",
            return_value=("Albania", [resultado], []),
        ), patch("telegram_luna.cargar_memoria_privada", return_value=({}, [])):
            app.manejar(
                {"chat": {"id": 1, "type": "private"}, "text": "/buscar Albania"}
            )
        respuesta = app.telegram.enviados[-1][1]
        self.assertIn("Titular comprobado", respuesta)
        self.assertIn("https://medio.test/noticia", respuesta)
        self.assertNotIn("No tengo acceso", respuesta)

    def test_memoria_privada_exige_activacion_explicita_para_el_modelo(self):
        class MotorFalso:
            def __init__(self):
                self.entorno = {}
                self.prompt = ""

            def responder(self, mensajes):
                self.prompt = mensajes[0]["content"]
                return "buenas", "groq", "modelo"

        motor = MotorFalso()
        app = _aplicacion_falsa(motor)
        mensaje = {"chat": {"id": 1, "type": "private"}, "text": "Hola"}
        with patch("telegram_luna.cargar_memoria_privada", return_value=({"alias": "privado-ficticio"}, [])) as cargar:
            app.manejar(mensaje)
            cargar.assert_not_called()
            self.assertNotIn("privado-ficticio", motor.prompt)

            motor.entorno["LUNA_SHARE_PRIVATE_MEMORY"] = "1"
            app.manejar(mensaje)
            cargar.assert_called_once()
            self.assertIn("privado-ficticio", motor.prompt)

    def test_foto_llega_al_modelo_de_vision(self):
        class MotorFalso:
            def __init__(self):
                self.recibido = None

            def responder_imagen(self, mensajes, imagen, mime):
                self.recibido = (mensajes, imagen, mime)
                return "Es una bicicleta.", "gemini", "flash"

        motor = MotorFalso()
        app = _aplicacion_falsa(motor)
        app.telegram.descargar_archivo = lambda _file_id: b"foto-real"
        with patch("telegram_luna.cargar_memoria_privada", return_value=({}, [])):
            app.manejar(
                {
                    "chat": {"id": 1, "type": "private"},
                    "caption": "¿Qué hay en esta foto?",
                    "photo": [{"file_id": "abc", "file_size": 100}],
                }
            )
        self.assertEqual(motor.recibido[1:], (b"foto-real", "image/jpeg"))
        self.assertIn("Es una bicicleta", app.telegram.enviados[-1][1])
        self.assertIn("[Imagen]", app.memoria_chat.guardado[1])


class VigilanciaTests(unittest.TestCase):
    def test_avisa_caida_y_recuperacion(self):
        class TelegramFalso:
            def __init__(self):
                self.enviados = []

            def enviar(self, chat_id, texto):
                self.enviados.append((chat_id, texto))

        class MotorFalso:
            configurados = ["groq"]

            def __init__(self):
                self.estados = [
                    {"groq": (True, "activo")},
                    {"groq": (False, "HTTP 503")},
                    {"groq": (True, "activo")},
                ]

            def comprobar_salud(self):
                return self.estados.pop(0)

        telegram = TelegramFalso()
        propietario = Propietario(Path("/ruta/que/no/existe"))
        propietario.chat_id = 77
        vigilante = Vigilante(telegram, MotorFalso(), propietario)
        vigilante.revisar()
        vigilante.revisar()
        vigilante.revisar()
        textos = [texto for _, texto in telegram.enviados]
        self.assertTrue(any("Autenticación" in texto for texto in textos))
        self.assertTrue(any("dejó de autenticar" in texto for texto in textos))
        self.assertTrue(any("volvió a autenticar" in texto for texto in textos))


if __name__ == "__main__":
    unittest.main()
