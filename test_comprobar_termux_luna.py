import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

from comprobar_termux_luna import comparar_copia, inspeccionar, leer_acotado


class ComprobacionTermuxTests(unittest.TestCase):
    def test_solo_lectura_sin_valores_privados(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            prefix = root / "prefix"
            for nombre in ("luna-telegram", "luna-automejora", "luna-keys"):
                (prefix / "var/service" / nombre).mkdir(parents=True)
            archivos = {".env": "TELEGRAM_TOKEN=NO-DIVULGAR",
                        ".telegram_owner": "123456789",
                        "memoria_telegram.json": '{"123456789":[{"content":"NO-DIVULGAR"}]}',
                        "memoria_telegram_offset.json": "987654321",
                        ".luna_telegram.lock": "424242",
                        "telegram_luna.py": "# CÓDIGO LOCAL"}
            for nombre, contenido in archivos.items():
                (root / nombre).write_text(contenido, encoding="utf-8")
            estados = {"luna-telegram": b"run: luna-telegram: (pid 424242) 10s; run: log: (pid 12) 12s",
                       "luna-automejora": b"down: luna-automejora: 3s, normally up; run: log: (pid 13) 4s",
                       "luna-keys": b"run: luna-keys: (pid 1314) 1s, want down"}
            llamados = []

            def ejecutar(args, **kw):
                llamados.append(args[:2])
                if args[0] == "sv":
                    return SimpleNamespace(stdout=estados[Path(args[-1]).name], returncode=0)
                return SimpleNamespace(stdout=b"a" * 40 + b"\n", returncode=0)

            result = inspeccionar(root, prefix, ejecutar)
            self.assertEqual(result["revision"], "a" * 40)
            self.assertTrue(result["bloqueo_coincide_con_servicio"])
            self.assertTrue(result["memoria_propietario_legible"])
            self.assertTrue(result["cursor_legible"])
            self.assertEqual(result["servicios"],
                             {"luna-telegram": "activo", "luna-automejora": "detenido",
                              "luna-keys": "en_pausa"})
            self.assertEqual(llamados, [["sv", "status"]] * 3 + [["git", "-C"]])
            for prueba in ("NO-DIVULGAR", "123456789", "987654321", "424242", temporal):
                self.assertNotIn(prueba, json.dumps(result))
            for nombre, contenido in archivos.items():
                self.assertEqual((root / nombre).read_text(encoding="utf-8"), contenido)

    def test_ausencia_y_enlaces_no_simulan_estado_verificado(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            link = root / ".telegram_owner"
            link.symlink_to(root / "privado")
            (root / "privado").write_text("123456789", encoding="utf-8")
            self.assertIsNone(leer_acotado(link, 64))

            def ejecutar(*args, **kwargs):
                raise FileNotFoundError

            result = inspeccionar(root, root / "prefix", ejecutar)
            self.assertIsNone(result["revision"])
            self.assertFalse(result["propietario_validado"])
            self.assertFalse(result["memoria_propietario_legible"])
            self.assertFalse(result["bloqueo_coincide_con_servicio"])
            self.assertEqual(set(result["servicios"].values()), {"ausente"})


    def test_compara_copia_y_detecta_cursor_distinto_sin_leer_env(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            origen, copia = root / "origen", root / "copia"
            for ruta in (origen, copia):
                ruta.mkdir()
                (ruta / ".telegram_owner").write_text("12345")
                (ruta / "memoria_telegram.json").write_text('{"12345":[{"content":"privado"}]}')
                (ruta / "memoria_telegram_offset.json").write_text("54321")
                (ruta / ".env").write_text("clave que no debe leerse")
            with patch("comprobar_termux_luna.leer_acotado", wraps=leer_acotado) as leer:
                resultado = comparar_copia(origen, copia)
                self.assertTrue(resultado["coincide"])
                self.assertNotIn(".env", {llamada.args[0].name for llamada in leer.call_args_list})
                for privado in ("12345", "54321", "privado", temporal):
                    self.assertNotIn(privado, json.dumps(resultado))

            self.assertFalse(comparar_copia(origen, origen)["coincide"])
            (copia / "memoria_telegram_offset.json").write_text("1")
            resultado = comparar_copia(origen, copia)
            self.assertFalse(resultado["coincide"])
            self.assertEqual(resultado["archivos"]["memoria_telegram_offset.json"], "diferente")
            (copia / "memoria_privada.json").symlink_to(origen / ".env")
            self.assertEqual(comparar_copia(origen, copia)["archivos"]["memoria_privada.json"], "no_legible")
