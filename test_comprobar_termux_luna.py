import io
import json
import os
import sqlite3
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

from puente_luna import iniciar_puente
from comprobar_termux_luna import comprobar_puente_local, comparar_archivo, comparar_copia, inspeccionar, inventario_trabajo, leer_acotado, validar_archivo
from comprobar_termux_luna import _formato_estado, _leer_archivo_estado
from telegram_luna import MemoriaChat, Propietario, cargar_offset


class ComprobacionTermuxTests(unittest.TestCase):
    def test_solo_lectura_sin_valores_privados(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            prefix = root / "prefix"
            for nombre in ("luna-telegram", "luna-automejora", "luna-keys"):
                (prefix / "var/service" / nombre).mkdir(parents=True)
            archivos = {".env": "TELEGRAM_TOKEN=NO-DIVULGAR",
                        ".telegram_owner": "123456789",
                        "memoria_telegram.json": '{"123456789":[{"role":"user","content":"NO-DIVULGAR"}]}',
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
                (ruta / "memoria_telegram.json").write_text('{"12345":[{"role":"user","content":"privado"}]}')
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

    def test_copia_con_enlace_duro_no_es_un_respaldo_independiente(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            origen, copia = root / "origen", root / "copia"
            for ruta in (origen, copia):
                ruta.mkdir()
                (ruta / ".telegram_owner").write_text("123")
                (ruta / "memoria_telegram.json").write_text('{"123":[]}')
            cursor = origen / "memoria_telegram_offset.json"
            cursor.write_text("42")
            enlace = copia / cursor.name
            os.link(cursor, enlace)

            resultado = comparar_copia(origen, copia)
            self.assertTrue(resultado["formato_valido"])
            self.assertFalse(resultado["coincide"])
            self.assertEqual(resultado["archivos"][cursor.name], "mismo_archivo")
            self.assertEqual(cursor.read_text(), "42")
            self.assertEqual(enlace.read_text(), "42")


class ArchivoTermuxTests(unittest.TestCase):
    def crear(self, root, ruta, extra=None, prefijo="luna/"):
        datos = {".telegram_owner": b"23456",
                 "memoria_telegram.json": b'{"23456":[{"role":"user","content":"NO-DIVULGAR"}]}',
                 "memoria_telegram_offset.json": b"87654"}
        root.mkdir(exist_ok=True)
        for nombre, contenido in datos.items():
            (root / nombre).write_bytes(contenido)
        with tarfile.open(ruta, "w:gz") as respaldo:
            for nombre, contenido in {**datos, ".env": b"NO-LEER-CLAVES"}.items():
                item = tarfile.TarInfo(prefijo + nombre)
                item.size = len(contenido)
                respaldo.addfile(item, io.BytesIO(contenido))
            if extra:
                respaldo.addfile(extra[0], io.BytesIO(extra[1]))

    def test_comparar_directorios_detecta_cambio_del_origen_durante_la_lectura(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            origen, copia = root / "origen", root / "copia"
            self.crear(origen, root / "copia.tar.gz")
            copia.mkdir()
            for ruta in origen.iterdir():
                (copia / ruta.name).write_bytes(ruta.read_bytes())

            def leer(ruta, limite):
                if ruta == copia / "memoria_telegram_offset.json":
                    (origen / ".telegram_owner").write_bytes(b"987")
                return leer_acotado(ruta, limite)

            with patch("comprobar_termux_luna.leer_acotado", side_effect=leer):
                resultado = comparar_copia(origen, copia)
            self.assertEqual(resultado["archivos"][".telegram_owner"], "origen_cambio")
            self.assertFalse(resultado["coincide"])
            self.assertEqual((copia / ".telegram_owner").read_bytes(), b"23456")

    def copiar_estado_para_ensayo(self, archivo, destino):
        datos = _leer_archivo_estado(archivo)
        self.assertTrue(_formato_estado(datos))
        destino.mkdir(mode=0o700)
        for nombre, contenido in datos.items():
            with (destino / nombre).open("xb") as salida:
                salida.write(contenido)

    def test_ensayo_de_restauracion_con_lectores_reales(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            origen, archivo, destino = root / "origen", root / "copia.tar.gz", root / "ensayo"
            self.crear(origen, archivo)
            antes = archivo.read_bytes()
            self.copiar_estado_para_ensayo(archivo, destino)
            self.assertTrue(comparar_archivo(destino, archivo)["coincide"])
            ruta_memoria = destino / "memoria_telegram.json"
            memoria = MemoriaChat(ruta_memoria)
            anteriores = memoria.obtener(23456)
            self.assertEqual(anteriores, [{"role": "user", "content": "NO-DIVULGAR"}])
            memoria.agregar(23456, "Pregunta de prueba", "Respuesta de prueba")
            self.assertEqual(MemoriaChat(ruta_memoria).obtener(23456), anteriores + [
                {"role": "user", "content": "Pregunta de prueba"},
                {"role": "assistant", "content": "Respuesta de prueba"},
            ])
            self.assertEqual(Propietario(destino / ".telegram_owner").chat_id, 23456)
            self.assertEqual(cargar_offset(destino / "memoria_telegram_offset.json"), 87654)
            self.assertFalse((destino / ".env").exists())
            self.assertTrue(comparar_archivo(origen, archivo)["coincide"])
            self.assertEqual(archivo.read_bytes(), antes)

    def test_copias_identicas_con_memoria_privada_invalida_no_aprueban(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            origen, copia, archivo = root / "origen", root / "copia", root / "copia.tar.gz"
            contenido = b"{ \"truncado\":"
            entrada = tarfile.TarInfo("luna/memoria_privada.json")
            entrada.size = len(contenido)
            self.crear(origen, archivo, extra=(entrada, contenido))
            copia.mkdir()
            (origen / "memoria_privada.json").write_bytes(contenido)
            for ruta in origen.iterdir():
                (copia / ruta.name).write_bytes(ruta.read_bytes())

            resultado = comparar_copia(origen, copia)
            self.assertEqual(resultado["archivos"]["memoria_privada.json"], "igual")
            self.assertFalse(resultado["formato_valido"])
            self.assertFalse(resultado["coincide"])
            self.assertFalse(validar_archivo(archivo)["formato_valido"])
            self.assertEqual((copia / "memoria_privada.json").read_bytes(), contenido)

    def test_ensayo_rechaza_destino_existente_sin_escribir(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            archivo, destino = root / "copia.tar.gz", root / "ensayo"
            self.crear(root / "origen", archivo)
            destino.mkdir()
            existente = destino / ".telegram_owner"
            existente.write_bytes(b"123")
            with self.assertRaises(FileExistsError):
                self.copiar_estado_para_ensayo(archivo, destino)
            self.assertEqual(list(destino.iterdir()), [existente])
            self.assertEqual(existente.read_bytes(), b"123")

    def test_valida_un_respaldo_sin_original_ni_credenciales(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal) / "estado"
            archivo = Path(temporal) / "copia.tar.gz"
            self.crear(root, archivo)
            extractfile = tarfile.TarFile.extractfile

            def leer(tar, item):
                self.assertFalse(item.name.endswith(".env"))
                return extractfile(tar, item)

            with patch.object(tarfile.TarFile, "extractfile", leer):
                resultado = validar_archivo(archivo)
            self.assertTrue(resultado["archivo_valido"])
            self.assertTrue(resultado["formato_valido"])
            self.assertTrue(resultado["archivos_presentes"][".telegram_owner"])
            self.assertNotIn("NO-LEER-CLAVES", json.dumps(resultado))
            with tarfile.open(archivo, "w:gz") as respaldo:
                datos = b"123"
                item = tarfile.TarInfo("luna/.telegram_owner")
                item.size = len(datos)
                respaldo.addfile(item, io.BytesIO(datos))
            self.assertFalse(validar_archivo(archivo)["formato_valido"])
            archivo.write_bytes(b"archivo roto")
            self.assertFalse(validar_archivo(archivo)["archivo_valido"])

    def test_historial_inutilizable_no_aprueba_aunque_el_archivo_sea_legible(self):
        for mensaje in ({"content": "sin rol"}, {"role": "user", "content": 12},
                        {"role": "system", "content": "dato"}, {"role": "assistant", "content": "\ud800"}):
            with self.subTest(mensaje=mensaje), tempfile.TemporaryDirectory() as temporal:
                root = Path(temporal) / "estado"
                root.mkdir()
                archivo = Path(temporal) / "copia.tar.gz"
                datos = {".telegram_owner": b"123",
                         "memoria_telegram.json": json.dumps({"123": [mensaje]}).encode(),
                         "memoria_telegram_offset.json": b"42"}
                with tarfile.open(archivo, "w:gz") as respaldo:
                    for nombre, contenido in datos.items():
                        (root / nombre).write_bytes(contenido)
                        item = tarfile.TarInfo("luna/" + nombre)
                        item.size = len(contenido)
                        respaldo.addfile(item, io.BytesIO(contenido))

                resultado = validar_archivo(archivo)
                self.assertTrue(resultado["archivo_valido"])
                self.assertFalse(resultado["formato_valido"])
                self.assertFalse(comparar_archivo(root, archivo)["coincide"])
                self.assertFalse(inspeccionar(root, root / "prefix")["memoria_propietario_legible"])
                self.assertEqual((root / "memoria_telegram.json").read_bytes(), datos["memoria_telegram.json"])

    def test_formato_del_historial_coincide_al_validar_archivo_y_directorio(self):
        for historial, valido in (
            (b'{"123":[{"role":"user","content":"original"}],"123":[]}', False),
            (b'{"123":[{"role":"user","content":"original","content":"otro"}]}', False),
            ('{"123":[]}'.encode("utf-16"), False),
            (br'{"123":[{"role":"user","content":"hola","nota":{"\udfff":1}}]}', False),
            (br'{"123":[{"role":"user","content":"hola","nota":"\udfff"}]}', False),
            (br'{"123":[{"role":"user","content":"hola","nota":"\ud83c\udf19"}]}', True),
        ):
            with self.subTest(historial=historial), tempfile.TemporaryDirectory() as temporal:
                root = Path(temporal)
                archivo = root / "copia.tar.gz"
                with tarfile.open(archivo, "w:gz") as respaldo:
                    for nombre, contenido in {
                        ".telegram_owner": b"123",
                        "memoria_telegram.json": historial,
                        "memoria_telegram_offset.json": b"42",
                    }.items():
                        (root / nombre).write_bytes(contenido)
                        item = tarfile.TarInfo("luna/" + nombre)
                        item.size = len(contenido)
                        respaldo.addfile(item, io.BytesIO(contenido))
                antes = archivo.read_bytes()
                informe = validar_archivo(archivo)
                self.assertTrue(informe["archivo_valido"])
                self.assertEqual(informe["formato_valido"], valido)
                self.assertEqual(comparar_archivo(root, archivo)["coincide"], valido)
                self.assertEqual(inspeccionar(root, root / "prefix")["memoria_propietario_legible"], valido)
                self.assertEqual(archivo.read_bytes(), antes)
                self.assertEqual((root / "memoria_telegram.json").read_bytes(), historial)

    def test_compara_sin_extraer_o_mostrar_archivos(self):
        for prefijo in ("./", "luna/"):
            with self.subTest(prefijo=prefijo), tempfile.TemporaryDirectory() as temporal:
                root = Path(temporal) / "estado"
                ruta = Path(temporal) / "copia.tar.gz"
                self.crear(root, ruta, prefijo=prefijo)
                antes = set(Path(temporal).rglob("*"))
                leer_tar = tarfile.TarFile.extractfile
                def leer(tar, item):
                    self.assertFalse(item.name.endswith(".env"))
                    return leer_tar(tar, item)
                with patch.object(tarfile.TarFile, "extractfile", leer):
                    result = comparar_archivo(root, ruta)
                self.assertTrue(result["coincide"])
                self.assertEqual(set(Path(temporal).rglob("*")), antes)
                self.assertNotIn("NO-DIVULGAR", json.dumps(result))
                self.assertNotIn("23456", json.dumps(result))
                (root / "memoria_telegram_offset.json").write_text("87655")
                result = comparar_archivo(root, ruta)
                self.assertFalse(result["coincide"])
                self.assertEqual(result["archivos"]["memoria_telegram_offset.json"], "diferente")

    def test_rechaza_rutas_duplicadas_enlaces_y_gzip_danado(self):
        for formato in ("duplicado", "ruta", "enlace", "truncado", "crc", "limite"):
            with self.subTest(formato=formato), tempfile.TemporaryDirectory() as temporal:
                root = Path(temporal) / "estado"
                ruta = Path(temporal) / "copia.tar.gz"
                item = None
                if formato == "duplicado":
                    item = tarfile.TarInfo("luna/.telegram_owner")
                elif formato == "ruta":
                    item = tarfile.TarInfo("luna/../otra-ruta")
                elif formato == "enlace":
                    item = tarfile.TarInfo("luna/memoria_privada.json")
                    item.type = tarfile.SYMTYPE
                    item.linkname = ".env"
                self.crear(root, ruta, (item, b"") if item else None)
                if formato == "truncado":
                    ruta.write_bytes(ruta.read_bytes()[:-6])
                elif formato == "crc":
                    data = bytearray(ruta.read_bytes())
                    data[-8] ^= 0x80
                    ruta.write_bytes(data)
                if formato == "limite":
                    with patch("comprobar_termux_luna.LIMITE_TAR", 512):
                        result = comparar_archivo(root, ruta)
                else:
                    result = comparar_archivo(root, ruta)
                self.assertFalse(result["coincide"])
                self.assertFalse(result["archivo_valido"])


    def test_inventario_trabajo_verifica_solo_esquema_y_rechaza_diarios(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            self.assertEqual(inventario_trabajo(root)["base"], "ausente")
            datos = root / "negocio_luna"
            datos.mkdir()
            archivo = datos / "trabajo.sqlite3"
            (datos / "revision_cliente_ficticio.json").write_text("CONTENIDO_PRIVADO")
            (datos / "caja.csv").write_text("importe_privado")
            (datos / "revision_enlace.json").symlink_to(datos / "revision_cliente_ficticio.json")
            conexion = sqlite3.connect(archivo)
            try:
                conexion.executescript("""
                    CREATE TABLE trabajos (contenido TEXT);
                    CREATE TABLE caja (contenido TEXT);
                    CREATE TABLE config (contenido TEXT);
                """)
                self.assertEqual(inventario_trabajo(root)["base"], "esquema_incompleto")
                conexion.executescript("""
                    CREATE TABLE respuestas (contenido TEXT);
                    INSERT INTO config VALUES ('VALOR_PRIVADO');
                """)
            finally:
                conexion.close()

            antes = {ruta.name: ruta.lstat().st_mtime_ns for ruta in datos.iterdir()}
            estado = inventario_trabajo(root)
            self.assertEqual(estado["base"], "esquema_identificado")
            self.assertEqual(estado["revisiones_regulares"], 1)
            self.assertTrue(estado["exportacion_caja_presente"])
            for privado in ("cliente_ficticio", "CONTENIDO_PRIVADO", "VALOR_PRIVADO", temporal):
                self.assertNotIn(privado, json.dumps(estado))
            self.assertEqual({ruta.name: ruta.lstat().st_mtime_ns for ruta in datos.iterdir()}, antes)

            (datos / "trabajo.sqlite3-wal").touch()
            self.assertEqual(inventario_trabajo(root)["base"], "archivos_auxiliares_presentes")

    def test_inventario_trabajo_no_sigue_enlace_ni_acepta_sqlite_corrupta(self):
        with tempfile.TemporaryDirectory() as temporal:
            root = Path(temporal)
            datos = root / "negocio_luna"
            datos.mkdir()
            ajeno = root / "ajeno"
            ajeno.write_bytes(b"x" * 1024)
            archivo = datos / "trabajo.sqlite3"
            archivo.symlink_to(ajeno)
            self.assertEqual(inventario_trabajo(root)["base"], "no_verificable")
            archivo.unlink()
            archivo.write_bytes(b"x" * 1024)
            self.assertEqual(inventario_trabajo(root)["base"], "no_verificable")

    def test_salud_rechaza_json_ambiguo_o_fuera_de_utf8(self):
        for cuerpo in (
            b'{"ready":false,"ready":true,"chat_enabled":true}',
            b'{"ready":true,"chat_enabled":false,"chat_enabled":true}',
            b'{"ready":true,"chat_enabled":false,"local_only":true}',
            b'{"ready":true,"chat_enabled":true,"local_only":"true"}',
            '{"ready":true,"chat_enabled":true}'.encode("utf-16"),
        ):
            with self.subTest(cuerpo=cuerpo), patch("comprobar_termux_luna.HTTPConnection") as conectar:
                respuestas = (
                    SimpleNamespace(status=401, read=lambda _: b""),
                    SimpleNamespace(status=200, read=lambda _: cuerpo),
                )
                conectar.return_value.getresponse.side_effect = respuestas
                self.assertEqual(comprobar_puente_local("a" * 32), {"estado": "respuesta_no_verificada"})

    def test_salud_autenticada_local_sin_modelo_ni_datos_privados(self):
        token = "a" * 32
        listo = False

        def proveedor(_):
            self.fail("La comprobación no debe enviar mensajes")

        servidor = iniciar_puente(token, proveedor, lambda: listo, puerto=0, chat_habilitado=lambda: False)
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        puerto = servidor.server_port
        self.assertEqual(comprobar_puente_local("b" * 32, puerto), {"estado": "token_rechazado"})
        self.assertEqual(comprobar_puente_local(token, puerto), {
            "estado": "autenticado", "propietario_vinculado": False, "chat_configurado": False,
        })
        listo = True
        informe = comprobar_puente_local(token, puerto)
        self.assertEqual(informe, {
            "estado": "autenticado", "propietario_vinculado": True, "chat_configurado": False,
        })
        self.assertNotIn(token, json.dumps(informe))
