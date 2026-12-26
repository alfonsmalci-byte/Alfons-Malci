"""Synthetic receipt and printed-line OCR on exact Termux 8.0.43, no Telegram network."""
import hashlib
import io
import re
import socket
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont
import luna_ocr
import telegram_luna as bot

FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
RECEIPT = (
    "Referencia LUNA-4827",
    "Cantidad 3",
    "Precio unitario 4 EUR",
    "Total 12 EUR",
    "Estado pendiente de pago",
)
LINE = ("Total 12 EUR",)
SOURCE = {
    luna_ocr: "2a7cb8330d674007b8847f319fbedbcb0a872e28fb9f56e6d97d1736de32d2a7",
    bot: "b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808",
}


def image(lines):
    canvas = Image.new("L", (920, 70 + 90 * max(1, len(lines))), 255)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(FONT), 52)
    for i, line in enumerate(lines):
        draw.text((49, 35 + i * 90), line, font=font, fill=0)
    with io.BytesIO() as data:
        canvas.save(data, format="PNG")
        return data.getvalue()


def blocked(*args, **kwargs):
    raise AssertionError("Unexpected network or model call")


class Response(io.BytesIO):
    def __init__(self, content):
        super().__init__(content)
        self.headers = {"Content-Length": str(len(content))}


class UsefulOcr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for module, digest in SOURCE.items():
            assert hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() == digest
        cls.receipt, cls.line, cls.blank = image(RECEIPT), image(LINE), image(())

    def setUp(self):
        for target in ("create_connection", "getaddrinfo", "gethostbyname"):
            p = patch.object(socket, target, blocked)
            p.start()
            self.addCleanup(p.stop)
        for target in ("connect", "connect_ex"):
            p = patch.object(socket.socket, target, blocked)
            p.start()
            self.addCleanup(p.stop)
        p = patch("urllib.request.urlopen", blocked)
        p.start()
        self.addCleanup(p.stop)

    def raw(self, reply, expected):
        head, _, plain = reply.partition("\n")
        self.assertIn("puede contener errores", head)
        observed = tuple(re.sub(r"[ \t]+", " ", line.strip()) for line in plain.splitlines()
                         if line.strip())
        self.assertEqual(observed, expected)
        self.assertNotIn("pagado", plain.lower())

    def through_handler(self, attachment, caption):
        sequence, responses = [], []
        payload = {"file_id": "receipt-fixture", "file_name": "fixture.png", "mime_type": "image/png",
                   "file_size": len(attachment)}
        token = "0:synthetic-token"
        def post(url, *, metodo, cuerpo, timeout):
            self.assertEqual(metodo, "POST")
            name = url.rsplit("/", 1)[-1]
            self.assertEqual(url, "https://api.telegram.org/bot" + token + "/" + name)
            sequence.append(name)
            if name == "sendChatAction":
                self.assertEqual(cuerpo, {"chat_id": 41, "action": "typing"})
                return {"ok": True}
            if name == "getFile":
                self.assertEqual(cuerpo, {"file_id": payload["file_id"]})
                return {"ok": True, "result": {"file_path": "fixtures/fixture.png"}}
            if name == "sendMessage":
                self.assertEqual(cuerpo["chat_id"], 41)
                responses.append(cuerpo["text"])
                return {"ok": True, "result": {}}
            self.fail("Unexpected Telegram API method")
        def fetch(req, *, timeout):
            self.assertEqual(req.full_url, "https://api.telegram.org/file/bot" + token + "/fixtures/fixture.png")
            self.assertEqual(timeout, 60)
            sequence.append("fetch")
            return Response(attachment)
        class NoFallback:
            __getattr__ = blocked
        # Exact message handler, downloader, and send path; only authentication
        # and network transport are synthetic. No persistent owner or chat files.
        app = bot.Aplicacion.__new__(bot.Aplicacion)
        app.telegram = bot.TelegramBot(token, solicitante=post)
        app.propietario = SimpleNamespace(autorizar=lambda cid, kind: (cid == 41 and kind == "private", False))
        app.motor = app.memoria_chat = NoFallback()
        with patch("urllib.request.urlopen", fetch):
            app.manejar({"chat": {"id": 41, "type": "private"}, "document": payload, "caption": caption})
        self.assertEqual(sequence, ["sendChatAction", "getFile", "fetch", "sendMessage"])
        self.assertEqual(len(responses), 1)
        return responses[0]

    def test_receipt_default_reads_all_raw_fields(self):
        self.raw(luna_ocr.ocr_imagen(self.receipt), RECEIPT)

    def test_printed_line_mode(self):
        self.raw(luna_ocr.ocr_imagen(self.line, modo="linea"), LINE)

    def test_same_bytes_fake_telegram(self):
        for data, caption, mode, expected in ((self.receipt, "/ocr", "auto", RECEIPT),
                                              (self.line, "/ocr_linea", "linea", LINE)):
            with self.subTest(caption=caption):
                delivered = self.through_handler(data, caption)
                self.assertEqual(delivered, luna_ocr.ocr_imagen(data, modo=mode))
                self.raw(delivered, expected)

    def test_blank_does_not_invent_text_or_call_model(self):
        with self.assertRaisesRegex(ValueError, "no encontró texto legible"):
            luna_ocr.ocr_imagen(self.blank)
        reply = self.through_handler(self.blank, "/ocr")
        self.assertIn("OCR no completado", reply)
        self.assertIn("no encontró texto legible", reply)
        self.assertNotIn("EUR", reply)

if __name__ == "__main__":
    unittest.main(verbosity=2)
