"""QA de OCR: ejecutar con PYTHONPATH apuntando a fuente 8.0.43.
Solo imágenes sintéticas, sin red ni archivos del propietario.
La muestra original no se sustituye ni se oculta si falla.
Pillow y fuentes DejaVu son dependencias opcionales del laboratorio.
"""
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

import luna_auditoria_capacidades as audit
import luna_ocr

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

def reconocer(data, modo):
    return luna_ocr.ocr_imagen(data, modo=modo).partition("\n")[2].strip()

class OCRDiagnostico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        binary = shutil.which("tesseract")
        if not binary:
            raise unittest.SkipTest("Tesseract no instalado")
        for args in (["--version"], ["--list-langs"]):
            result = subprocess.run([binary, *args], capture_output=True,
                                    text=True, timeout=10, check=True)
            print(result.stdout.strip())

    def test_estimulo_original(self):
        for modo in ("auto", "linea", "bloque"):
            with self.subTest(modo=modo):
                self.assertEqual(reconocer(audit.imagen_ocr_prueba(), modo).upper(), "LUNA")

    @unittest.skipIf(Image is None, "Pillow no instalado")
    def test_tipografias_normales(self):
        for filename in ("DejaVuSans.ttf", "DejaVuSerif.ttf", "DejaVuSansMono.ttf"):
            with self.subTest(font=filename):
                path = FONT_DIR / filename
                if not path.is_file():
                    self.fail("Fuente de laboratorio no disponible: " + filename)
                im = Image.new("L", (600, 150), 255)
                ImageDraw.Draw(im).text((25, 25), "Texto real 2026",
                    font=ImageFont.truetype(str(path), 48), fill=0)
                data = io.BytesIO()
                im.save(data, format="PNG")
                for modo in ("auto", "linea"):
                    with self.subTest(modo=modo):
                        self.assertEqual(reconocer(data.getvalue(), modo), "Texto real 2026")

if __name__ == "__main__":
    unittest.main(verbosity=2)
