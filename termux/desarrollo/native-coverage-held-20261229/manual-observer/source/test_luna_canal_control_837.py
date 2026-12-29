import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from test_telegram_luna import _aplicacion_falsa

class CanalControlTests(unittest.TestCase):
    def test_pausa_reanuda_propietario(self):
        app=_aplicacion_falsa(Mock())
        with tempfile.TemporaryDirectory() as t,patch("telegram_luna.ROOT",Path(t)):
            for comando in ("/pausar_actualizaciones","/reanudar_actualizaciones"):
                app.manejar({"chat":{"id":1,"type":"private"},"text":comando})
                self.assertEqual((Path(t)/".luna_pausar_actualizaciones").exists(),comando.startswith("/pausar"))
                reply=app.telegram.enviados[-1][1]
                self.assertIn("Revisiones",reply)
                self.assertNotIn("Actualizaciones automáticas reanudadas",reply)
                if comando.startswith("/reanudar"):self.assertIn("requiere al propietario",reply)
                else:self.assertIn("después de comprobarla",reply)
        app.motor.responder.assert_not_called()
    def test_estado_no_confirma_servicio_inexistente(self):
        app=_aplicacion_falsa(Mock())
        with tempfile.TemporaryDirectory() as t,patch("telegram_luna.ROOT",Path(t)),patch("telegram_luna.subprocess.run",side_effect=OSError):
            app.manejar({"chat":{"id":1,"type":"private"},"text":"/actualizaciones"})
        self.assertIn("Servicio supervisor: no confirmado",app.telegram.enviados[-1][1])
        from sabiduria_luna import NUCLEO_VERSION
        self.assertIn(NUCLEO_VERSION,app.telegram.enviados[-1][1])
