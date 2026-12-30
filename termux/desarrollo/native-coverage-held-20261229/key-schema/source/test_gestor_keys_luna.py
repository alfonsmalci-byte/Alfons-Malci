import io
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import gestor_keys_luna as gestor


class RespuestaFalsa:
    def __init__(self, codigo=200, cuerpo=b"{}"):
        self.status = codigo
        self.cuerpo = cuerpo

    def getcode(self):
        return self.status

    def read(self, _limite=-1):
        return self.cuerpo

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class ArchivoEnvTests(unittest.TestCase):
    def test_actualiza_env_sin_borrar_otros_valores(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text("GROQ_API_KEY=antigua\nOTRA=cosa\n", encoding="utf-8")
            gestor.actualizar_env(
                {"GROQ_API_KEY": "nueva-segura", "GEMINI_API_KEY": "gemini-nueva"},
                ruta,
            )
            valores = gestor.leer_env(ruta)
            self.assertEqual(valores["GROQ_API_KEY"], "nueva-segura")
            self.assertEqual(valores["GEMINI_API_KEY"], "gemini-nueva")
            self.assertEqual(valores["OTRA"], "cosa")
            self.assertEqual(os.stat(ruta).st_mode & 0o777, 0o600)
            self.assertEqual(
                gestor.leer_env(ruta.with_name(".env.antes_de_rotar"))["GROQ_API_KEY"],
                "antigua",
            )

    def test_rechaza_salto_de_linea_en_una_clave(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text("A=uno\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "caracteres"):
                gestor.actualizar_env({"A": "valor\nINYECCION=si"}, ruta)

    def test_correo_se_guarda_fuera_del_repo_con_permiso_privado(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "cuenta.json"
            gestor.guardar_correo("alfons@example.com", ruta)
            self.assertEqual(gestor.cargar_correo(ruta), "alfons@example.com")
            self.assertEqual(os.stat(ruta).st_mode & 0o777, 0o600)


class ValidacionTests(unittest.TestCase):
    def test_clave_activa_no_se_muestra(self):
        clave = "secreto-super-privado"
        resultado = gestor.validar_clave(
            gestor.PROVEEDORES["groq"],
            clave,
            abridor=lambda *_a, **_k: RespuestaFalsa(200),
        )
        self.assertEqual(resultado.estado, "activa")
        texto = gestor.texto_estado({
            nombre: resultado if nombre == "groq" else gestor.Resultado(nombre, "no_configurada", "falta", False)
            for nombre in gestor.ORDEN
        })
        self.assertNotIn(clave, texto)
        self.assertIn(gestor.huella(clave), texto)

    def test_http_401_es_rechazada(self):
        def rechaza(peticion, **_kwargs):
            raise urllib.error.HTTPError(peticion.full_url, 401, "no", {}, None)

        resultado = gestor.validar_clave(
            gestor.PROVEEDORES["openai"], "clave-falsa", abridor=rechaza
        )
        self.assertEqual(resultado.estado, "rechazada")
        self.assertFalse(resultado.utilizable)

    def test_http_429_conserva_clave_como_autenticada(self):
        def limita(peticion, **_kwargs):
            raise urllib.error.HTTPError(peticion.full_url, 429, "límite", {}, None)

        resultado = gestor.validar_clave(
            gestor.PROVEEDORES["groq"], "clave-limitada", abridor=limita
        )
        self.assertEqual(resultado.estado, "limitada")
        self.assertTrue(resultado.utilizable)

    def test_gemini_envia_clave_en_cabecera_no_en_url(self):
        peticion = gestor._peticion(gestor.PROVEEDORES["gemini"], "gemini-secreta")
        self.assertNotIn("gemini-secreta", peticion.full_url)
        self.assertEqual(peticion.get_header("X-goog-api-key"), "gemini-secreta")

    def test_tavily_comprueba_uso_sin_consumir_busqueda(self):
        peticion = gestor._peticion(
            gestor.PROVEEDORES["tavily"], "tavily-secreta"
        )
        self.assertEqual(peticion.full_url, "https://api.tavily.com/usage")
        self.assertEqual(
            peticion.get_header("Authorization"), "Bearer tavily-secreta"
        )

    def test_brave_hace_busqueda_minima_con_cabecera_privada(self):
        peticion = gestor._peticion(
            gestor.PROVEEDORES["brave"], "brave-secreta"
        )
        self.assertNotIn("brave-secreta", peticion.full_url)
        self.assertIn("count=1", peticion.full_url)
        self.assertEqual(
            peticion.get_header("X-subscription-token"), "brave-secreta"
        )

    def test_serpapi_comprueba_cuenta_sin_hacer_busqueda(self):
        peticion = gestor._peticion(
            gestor.PROVEEDORES["serpapi"], "serpapi-secreta"
        )
        self.assertIn("serpapi.com/account.json", peticion.full_url)
        self.assertIn("api_key=serpapi-secreta", peticion.full_url)
        self.assertNotIn("search.json", peticion.full_url)

    def test_serpapi_no_acepta_un_200_sin_cuenta_verificable(self):
        resultado = gestor.validar_clave(
            gestor.PROVEEDORES["serpapi"],
            "serpapi-secreta",
            abridor=lambda *_a, **_k: RespuestaFalsa(200, b'{}'),
        )
        self.assertEqual(resultado.estado, "rechazada")
        self.assertFalse(resultado.utilizable)

    def test_serpapi_acepta_cuenta_activa(self):
        resultado = gestor.validar_clave(
            gestor.PROVEEDORES["serpapi"],
            "serpapi-secreta",
            abridor=lambda *_a, **_k: RespuestaFalsa(
                200,
                b'{"account_status":"Active","total_searches_left":9}',
            ),
        )
        self.assertEqual(resultado.estado, "activa")
        self.assertTrue(resultado.utilizable)

    def test_validacion_paralela_incluye_faltantes(self):
        resultados = gestor.validar_todas(
            {"GROQ_API_KEY": "groq-secreta"},
            abridor=lambda *_a, **_k: RespuestaFalsa(200),
        )
        self.assertEqual(resultados["groq"].estado, "activa")
        self.assertEqual(resultados["gemini"].estado, "no_configurada")
        self.assertEqual(resultados["tavily"].estado, "no_configurada")
        self.assertEqual(resultados["brave"].estado, "no_configurada")
        self.assertEqual(resultados["serpapi"].estado, "no_configurada")


class RotacionYVigilanciaTests(unittest.TestCase):
    def test_no_reemplaza_clave_si_la_nueva_falla(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text("GROQ_API_KEY=antigua\n", encoding="utf-8")
            fallo = gestor.Resultado("groq", "rechazada", "HTTP 401", True, "abc")
            with patch("gestor_keys_luna.abrir_url"), patch(
                "gestor_keys_luna.getpass.getpass", return_value="nueva-invalida"
            ), patch("gestor_keys_luna.validar_clave", return_value=fallo), redirect_stdout(io.StringIO()):
                self.assertFalse(gestor.rotar("groq", ruta_env=ruta))
            self.assertEqual(gestor.leer_env(ruta)["GROQ_API_KEY"], "antigua")

    def test_reemplaza_solo_despues_de_validar(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text("GROQ_API_KEY=antigua\n", encoding="utf-8")
            activa = gestor.Resultado("groq", "activa", "HTTP 200", True, "abc")
            with patch("gestor_keys_luna.abrir_url"), patch(
                "gestor_keys_luna.getpass.getpass", return_value="nueva-valida"
            ), patch("gestor_keys_luna.validar_clave", return_value=activa), patch(
                "gestor_keys_luna._reiniciar_luna"
            ), redirect_stdout(io.StringIO()):
                self.assertTrue(gestor.rotar("groq", ruta_env=ruta))
            self.assertEqual(gestor.leer_env(ruta)["GROQ_API_KEY"], "nueva-valida")

    def test_avisa_caida_y_recuperacion(self):
        actual_caida = {
            "groq": gestor.Resultado("groq", "rechazada", "HTTP 401", True)
        }
        avisos = gestor.cambios_estado(
            {"groq": {"estado": "activa"}}, actual_caida
        )
        self.assertIn("dejó de autenticar", avisos[0])
        actual_vuelta = {
            "groq": gestor.Resultado("groq", "activa", "HTTP 200", True)
        }
        avisos = gestor.cambios_estado(
            {"groq": {"estado": "rechazada"}}, actual_vuelta
        )
        self.assertIn("volvió a autenticar", avisos[0])

    def test_initial_healthy_watcher_is_quiet_but_keeps_failure_alert(self):
        activa = gestor.Resultado("groq","activa","HTTP 200",True)
        rechazada = gestor.Resultado("gemini","rechazada","HTTP 401",True)
        no_verificada = gestor.Resultado("brave","coste_no_verificado","sin consulta",True)
        self.assertEqual(gestor.cambios_estado({},{"groq":activa,"brave":no_verificada}),[])
        avisos=gestor.cambios_estado({},{"groq":activa,"gemini":rechazada,"brave":no_verificada})
        self.assertEqual(len(avisos),1)
        self.assertIn("gemini",avisos[0]);self.assertIn("rechazada",avisos[0])
        self.assertNotIn("iniciada",avisos[0])

    def test_cost_not_verified_is_not_a_previous_authentication_failure(self):
        activa=gestor.Resultado("brave","activa","HTTP 200",True)
        self.assertEqual(gestor.cambios_estado({"brave":{"estado":"coste_no_verificado"}},{"brave":activa}),[])
        rechazada=gestor.Resultado("brave","rechazada","HTTP 401",True)
        avisos=gestor.cambios_estado({"brave":{"estado":"coste_no_verificado"}},{"brave":rechazada})
        self.assertEqual(len(avisos),1)
        self.assertIn("rechazada",avisos[0])

    def test_actual_vigilar_initial_health_does_not_send_routine_message(self):
        actuales={n:gestor.Resultado(n,"no_configurada","falta",False) for n in gestor.ORDEN}
        actuales.update({"groq":gestor.Resultado("groq","activa","HTTP 200",True),
                         "brave":gestor.Resultado("brave","coste_no_verificado","sin consulta",True)})
        with patch.object(gestor,"leer_env",return_value={}),patch.object(gestor,"validar_todas",return_value=actuales),patch.object(gestor,"_capturar_estado",return_value=({}, "fixture_receipt")),patch.object(gestor,"_confirmar_estado",return_value=True) as guardar,patch.object(gestor,"enviar_telegram") as enviar,redirect_stdout(io.StringIO()):
            self.assertEqual(gestor.vigilar(notificar=True),actuales)
        guardar.assert_called_once_with(actuales, "fixture_receipt")
        enviar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
