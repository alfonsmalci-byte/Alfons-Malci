import contextlib
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import instalar_puente_luna8 as instalador


BASE = b"""def ejecutar():
    offset = cargar_offset()
    espera = 2
    try:
        pass
    finally:
        vigilante.detener()
        bloqueo.close()
"""


class InstaladorPuenteTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.root = Path(temporal.name) / "actual"
        self.source = Path(temporal.name) / "candidato"
        self.root.mkdir()
        self.source.mkdir()
        (self.root / "telegram_luna.py").write_bytes(BASE)
        (self.source / "puente_luna.py").write_text("def iniciar_puente(): pass\n")
        self.env = self.root / ".env"
        self.env.touch(mode=0o600)

    def test_ejecucion_sin_opcion_no_toca_servicio_ni_lee_configuracion(self):
        salida = io.StringIO()
        with patch.multiple(instalador, root=self.root, source=self.source, BASE_SHA256=hashlib.sha256(BASE).hexdigest()):
            with patch.object(instalador, "instalar") as aplicar, patch.object(
                instalador, "sv"
            ) as sv, patch.object(Path, "read_text", side_effect=AssertionError("Lectura de configuración")), (
                contextlib.redirect_stdout(salida)
            ):
                self.assertEqual(instalador.main([]), 0)
            aplicar.assert_not_called()
            sv.assert_not_called()
        self.assertIn("LUNA-INSTALL-PREFLIGHT", salida.getvalue())
        self.assertEqual(self.env.stat().st_size, 0)
        self.assertFalse((self.root / "puente_luna.py").exists())

    def test_rechaza_revision_distinta_y_configuracion_publica(self):
        with self.assertRaisesRegex(RuntimeError, "revisión"):
            instalador.preflight(self.root, self.source)
        self.env.chmod(0o644)
        with patch.object(instalador, "BASE_SHA256", hashlib.sha256(BASE).hexdigest()):
            with self.assertRaisesRegex(RuntimeError, "privado"):
                instalador.preflight(self.root, self.source)

    def test_rechaza_pausa_preexistente_y_estado_ambiguo(self):
        (self.root / ".luna_en_oracle").touch()
        with self.assertRaisesRegex(RuntimeError, "pausa"):
            instalador.preflight(self.root, self.source)
        with patch.object(instalador, "sv", return_value="run: luna-telegram: (pid 5) 10s, want down"):
            with self.assertRaisesRegex(RuntimeError, "supervisor"):
                instalador.status("luna-telegram")
