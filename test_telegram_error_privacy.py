"""Regresión de privacidad en diagnósticos; ningún proveedor o dato real."""
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from telegram_luna import (
    _detalle_seguro, HttpJsonError, LunaError, MotorIA, PROVEEDORES,
    TelegramBot, pedir_json, pedir_json_multipart,
)

GENERIC = "Error remoto; detalle omitido por privacidad"
MARKER = "Error remoto (max_completion_tokens)"


class ErrorPrivacyTests(unittest.TestCase):
    def test_800_formatos(self):
        forms = (
            lambda s: json.dumps({"error": {"api_key": s}}),
            lambda s: json.dumps({"error": {"credential": s}}),
            lambda s: json.dumps({"error": {"Authorization": s}}),
            lambda s: "https://example.invalid/?access_key=" + s,
            lambda s: "diagnostic " + s,
            lambda s: "Bearer " + s,
            lambda s: "token=" + s,
            lambda s: json.dumps({"error": {"secret": s}}).encode(),
        )
        for i in range(100):
            fixture = f"QA_CREDENTIAL_FIXTURE_{i:04d}_NOT_A_REAL_SECRET"
            for j, form in enumerate(forms):
                with self.subTest(fixture=i, format=j):
                    self.assertEqual(_detalle_seguro(form(fixture)), GENERIC)

    def test_senal_acotada(self):
        for raw, expected in (
            (b"\xff", GENERIC), ("", GENERIC),
            ("xmax_completion_tokens", GENERIC),
            ("max_completion_tokens_extra", GENERIC),
            (b"max_completion_tokens", MARKER),
            (json.dumps({"error": "unsupported max_completion_tokens"}), MARKER),
            ("x" * 4096 + "max_completion_tokens", GENERIC),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(_detalle_seguro(raw), expected)

    @staticmethod
    def error(code, body):
        return HTTPError("https://example.invalid/", code, "fixture", {},
                         io.BytesIO(body.encode()))

    def test_http_json_y_multipart(self):
        fake = "QA_REMOTE_DETAIL_NOT_REAL"
        for code in (400, 401, 403, 429, 500, 504):
            for call in (
                lambda: pedir_json("https://example.invalid/"),
                lambda: pedir_json_multipart("https://example.invalid/", campos={},
                    nombre_campo="file", nombre_archivo="fixture.wav",
                    contenido=b"x", mime="audio/wav"),
            ):
                with self.subTest(code=code):
                    with patch("telegram_luna.urllib.request.urlopen",
                               side_effect=self.error(code, json.dumps({"error": {"secret": fake}}))):
                        with self.assertRaises(HttpJsonError) as ctx:
                            call()
                    self.assertEqual(ctx.exception.status, code)
                    self.assertEqual(ctx.exception.detail, GENERIC)
                    self.assertNotIn(fake, str(ctx.exception))

    def test_compatibilidad_motor_fallback_real(self):
        requests = []
        def transport(req, **kwargs):
            requests.append(json.loads(req.data))
            if len(requests) == 1:
                raise self.error(400, '{"error":"unsupported max_completion_tokens QA_SECRET"}')
            return io.BytesIO(b'{"choices":[{"message":{"content":"fixture ok"}}]}')
        motor = MotorIA({"GROQ_API_KEY": "QA_NOT_REAL"}, rendimiento=object())
        with patch("telegram_luna.urllib.request.urlopen", side_effect=transport):
            self.assertEqual(motor._completar(PROVEEDORES["groq"], "fixture", []), "fixture ok")
        self.assertEqual(len(requests), 2)
        self.assertIn("max_completion_tokens", requests[0])
        self.assertNotIn("max_completion_tokens", requests[1])
        self.assertIn("max_tokens", requests[1])

    def test_motor_no_reintenta_sin_senal_ni_con_429(self):
        for code, body in [(400, "other QA_SECRET"), (429, "max_completion_tokens QA_SECRET")]:
            with self.subTest(code=code):
                motor = MotorIA({"GROQ_API_KEY": "QA_NOT_REAL"}, rendimiento=object())
                with patch("telegram_luna.urllib.request.urlopen",
                           side_effect=self.error(code, body)) as transport:
                    with self.assertRaises(HttpJsonError) as ctx:
                        motor._completar(PROVEEDORES["groq"], "fixture", [])
                self.assertEqual(transport.call_count, 1)
                self.assertEqual(ctx.exception.status, code)
                self.assertNotIn("QA_SECRET", str(ctx.exception))

    def test_telegram_error_y_descarga(self):
        fake = "QA_REMOTE_DETAIL_NOT_REAL"
        bot = TelegramBot("12345:QA_NOT_REAL", solicitante=lambda *a, **k:
                          {"ok": False, "description": fake})
        with self.assertRaises(LunaError) as ctx:
            bot.llamar("getMe")
        self.assertNotIn(fake, str(ctx.exception))
        self.assertIn(GENERIC, str(ctx.exception))
        bot = TelegramBot("12345:QA_NOT_REAL", solicitante=lambda *a, **k:
                          {"ok": True, "result": {"file_path": "fixture.wav"}})
        with patch("telegram_luna.urllib.request.urlopen", side_effect=URLError(fake)):
            with self.assertRaises(LunaError) as ctx:
                bot.descargar_archivo("fixture")
        self.assertNotIn(fake, str(ctx.exception))
        self.assertIn(GENERIC, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
