import contextlib
import hashlib
import io
import os
import stat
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


    def test_fallo_del_canario_restaura_codigo_configuracion_y_servicios(self):
        self._probar_instalacion(salud=False)

    def test_canario_exitoso_conserva_estado_y_mantiene_actualizador_pausado(self):
        self._probar_instalacion(salud=True)

    def _probar_instalacion(self, salud):
        estados = {"luna-telegram": True, "luna-automejora": True}
        acciones = []
        codigo = self.root / "telegram_luna.py"
        codigo.chmod(0o755)
        self.env.write_bytes(b"LUNA_TEST=1\n")
        privados = {
            ".telegram_owner": b"123\n",
            "memoria_telegram.json": b'{"123":[]}',
            "memoria_telegram_offset.json": b"56\n",
        }
        for nombre, datos in privados.items():
            (self.root / nombre).write_bytes(datos)

        def supervisor(*args):
            if args[0] == "status":
                return "run:" if estados[args[1]] else "down:"
            accion, servicio = args[-2:]
            acciones.append((accion, servicio))
            estados[servicio] = accion == "up"
            return ""

        def solicitar(req, timeout):
            self.assertEqual(req.full_url, "http://127.0.0.1:8765/health")
            self.assertTrue(estados["luna-telegram"])
            if not salud:
                return io.StringIO('{"ready":false,"chat_enabled":false}')
            return io.StringIO('{"ready":true,"chat_enabled":false}')

        salida = io.StringIO()
        with patch.multiple(
            instalador, root=self.root, source=self.source, BASE_SHA256=hashlib.sha256(BASE).hexdigest()
        ), patch.dict(os.environ, {"PREFIX": str(self.root / "termux")}), patch.object(
            instalador.pathlib.Path, "home", return_value=self.root.parent
        ), patch.object(instalador, "sv", side_effect=supervisor), patch.object(
            instalador.urllib.request, "build_opener"
        ) as opener, patch.object(instalador.time, "sleep"), patch.object(
            instalador.os, "umask"
        ), contextlib.redirect_stdout(salida):
            opener.return_value.open.side_effect = solicitar
            self.assertEqual(instalador.main(["--aplicar"]), 0 if salud else 1)

        self.assertTrue(estados["luna-telegram"])
        self.assertEqual(acciones[:3], [
            ("down", "luna-automejora"), ("down", "luna-telegram"), ("up", "luna-telegram"),
        ])
        for nombre, datos in privados.items():
            self.assertEqual((self.root / nombre).read_bytes(), datos)
        respaldo, = self.root.parent.glob("luna-android-backup-*")
        self.assertEqual(stat.S_IMODE(respaldo.stat().st_mode), 0o700)
        self.assertEqual((respaldo / "telegram_luna.py").read_bytes(), BASE)
        if salud:
            self.assertFalse(estados["luna-automejora"])
            self.assertTrue((self.root / "puente_luna.py").is_file())
            token = self.env.read_text().split("LUNA_ANDROID_TOKEN=")[1].strip()
            self.assertNotIn(token, salida.getvalue())
            self.assertIn("HEALTH OK", salida.getvalue())
        else:
            self.assertTrue(estados["luna-automejora"])
            self.assertFalse((self.root / "puente_luna.py").exists())
            self.assertEqual(codigo.read_bytes(), BASE)
            self.assertEqual(stat.S_IMODE(codigo.stat().st_mode), 0o755)
            self.assertEqual(self.env.read_bytes(), b"LUNA_TEST=1\n")
            self.assertEqual(acciones[-3:], [
                ("down", "luna-telegram"), ("up", "luna-telegram"), ("up", "luna-automejora"),
            ])
