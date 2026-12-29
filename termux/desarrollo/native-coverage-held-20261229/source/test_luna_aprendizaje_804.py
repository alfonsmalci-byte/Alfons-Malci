import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from memoria_avanzada_luna import Recuerdos, MemoriaError
from test_telegram_luna import _aplicacion_falsa

class AprendizajeTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.root = Path(self.temporal.name)
        self.ruta = self.root / "recuerdos_luna.json"
        self.m = Recuerdos(self.ruta)

    def test_persistencia(self):
        self.assertEqual(self.m.aprender("¿Código de prueba?", "Alfa"), "guardado")
        self.assertEqual(Recuerdos(self.ruta).consultar("código de prueba")["respuesta"], "Alfa")
        self.assertIsNone(self.m.consultar("codigo de prueba"))
        self.assertTrue(any("Alfa" in x for x in self.m.buscar("codigo de prueba")))
        self.assertIsNone(self.m.consultar("código de otro proyecto"))

    def test_correccion_y_duplicado(self):
        self.m.aprender("Código", "Alfa")
        self.assertEqual(self.m.aprender("Código", "Alfa"), "ya existe")
        self.assertEqual(self.m.aprender("Código", "Beta"), "corregido")
        item = self.m.consultar("Código")
        self.assertEqual(item["respuesta"], "Beta")
        self.assertEqual([h["respuesta"] for h in item["historial"]], ["Alfa"])

    def test_preservar_recuerdos_y_campos(self):
        self.ruta.write_text(json.dumps({"version":1,"recuerdos":["Antiguo"],"extra":42}))
        self.m.aprender("Código", "Alfa")
        self.m.recordar("Nuevo")
        self.m.olvidar(2)
        self.assertEqual(self.m.listar(), ["Antiguo"])
        self.assertEqual(self.m.contar_aprendizajes(), 1)
        self.assertEqual(json.loads(self.ruta.read_text())["extra"],42)

    def test_busqueda(self):
        self.m.recordar("Cita médica lunes")
        self.m.recordar("Cita médica martes")
        self.m.recordar("Viaje tren")
        self.m.aprender("Cita médica horario", "lunes")
        resultados = self.m.buscar("cita médica lunes")
        self.assertEqual(len(resultados), 3)
        self.assertIn("lunes", resultados[0])
        self.assertEqual(self.m.buscar("elefante"), [])

    def test_corrupcion(self):
        self.ruta.write_text('{"recuerdos": [], "aprendizajes": 12}')
        original = self.ruta.read_bytes()
        with self.assertRaises(MemoriaError):
            self.m.aprender("Código", "Alfa")
        with self.assertRaises(MemoriaError):
            self.m.recordar("Nuevo")
        self.assertEqual(original, self.ruta.read_bytes())

    def test_secretos(self):
        with self.assertRaises(MemoriaError):
            self.m.aprender("Código", "sk-" + "x"*30)
        self.assertFalse(self.ruta.exists())

    def test_bot_sin_motor(self):
        motor = Mock()
        app = _aplicacion_falsa(motor)
        with patch("telegram_luna.ROOT",self.root):
            for texto in ("/aprender Código de prueba => Alfa", "/aprender Código de prueba => Beta",
                          "/consultar_recuerdo Código de prueba", "/historial_aprendizaje Código de prueba",
                          "/buscar_recuerdo Código", "/aprendizajes", "Código de prueba"):
                app.manejar({"chat":{"id":1,"type":"private"},"from":{"id":1,"is_bot":False},"text":texto})
        motor.responder.assert_not_called()
        mensajes = [t for _, t in app.telegram.enviados]
        self.assertIn("guardado", mensajes[0])
        self.assertIn("corregido", mensajes[1])
        self.assertIn("Beta", mensajes[2])
        self.assertIn("Alfa", mensajes[3])
        self.assertIn("Beta", mensajes[4])
        self.assertIn("1", mensajes[5])
        self.assertIn("Beta", mensajes[6])
        self.assertEqual(self.m.consultar("Código de prueba")["respuesta"],"Beta")
        self.assertEqual(self.m.contar_aprendizajes(),1)

    def test_permiso_privado(self):
        self.m.aprender("Código", "Alfa")
        self.assertEqual(self.ruta.stat().st_mode & 0o777, 0o600)
