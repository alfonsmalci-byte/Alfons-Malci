"""Actual Telegram handler, synthetic accounts, no model or external capability execution."""
import tempfile,unittest,json
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
import luna_capacidades_dialogo as dg
import luna_historial_guard as guard

FIRST="Explica en dos frases la diferencia entre leer texto de una foto y reconocer qué objeto sale."
OBJECT="y si la foto tiene un reloj sin numeros cual usarias"
TEXT="y para leer la hora impresa en numeros"
LAST="y si no esta disponible, que me dirias"

class CapabilityDialogue(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"memoria_telegram.json";self.owner=self.root/"owner";self.owner.write_text("42")
        self.res=self.root/guard.RESERVE_NAME
        p=patch.object(tl,"ROOT",self.root);p.start();self.addCleanup(p.stop)
        self.web=patch.object(tl,"necesita_web",return_value=False);self.webmock=self.web.start();self.addCleanup(self.web.stop)
        self.reopen()
    def reopen(self,*,normal=False):
        self.bot=Mock()
        self.motor=Mock();self.motor.modo_motor="local"
        if normal:self.motor.responder.return_value=("Respuesta sintética normal.","local","fixture")
        else:self.motor.responder.side_effect=tl.LunaError("motor no disponible")
        self.app=tl.Aplicacion(self.bot,self.motor)
        self.app.propietario=tl.Propietario(self.owner)
        self.webmock.reset_mock()
    def send(self,t,**more):
        self.app.manejar({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"text":t,**more})
    def response(self):return self.bot.enviar.call_args.args[1]
    def rows(self):
        return json.loads(self.path.read_bytes()).get("42",[]) if self.path.exists() else []
    def saved(self,q,contains):
        before=self.rows()
        self.send(q)
        r=self.response()
        for x in contains:self.assertIn(x,r)
        self.assertEqual(self.rows(),before+[{"role":"user","content":q},{"role":"assistant","content":r}])
        self.assertFalse(self.motor.mock_calls);self.assertFalse(self.webmock.called)
        self.assertEqual(guard.latest_user(self.path,42),[{"role":"user","content":q,"origin":"owner_text"}])
        self.reopen()
        return r
    def test_matched_object_and_text_followups_no_model(self):
        self.saved(FIRST,("OCR extrae","detector reconoce"))
        r=self.saved(OBJECT,("detector de objetos","no puede interpretar","No he analizado"))
        self.assertNotIn("Usaría OCR",r)
        self.saved(LAST,("Si te refieres al detector","describirme sus rasgos","sin afirmar que lo vi"))
        self.saved(FIRST,("OCR extrae","detector reconoce"))
        r=self.saved(TEXT,("Usaría OCR","detector de objetos no lee","No he analizado"))
        self.assertNotIn("OCR o",r)
        self.saved(LAST,("Si te refieres al OCR","no diré que leí","escribirlos aquí"))
    def test_analog_clock_not_confused_with_object_label_or_text(self):
        self.saved(FIRST,("OCR","detector"))
        self.saved("y si quiero leer la hora de las agujas del reloj, cual usarias?",("Ninguna","agujas","interpretarlo"))
        self.saved(LAST,("no podré comprobar","lectura independiente"))
    def test_unrelated_context_keeps_ordinary_router(self):
        self.saved(FIRST,("OCR","detector"))
        self.reopen(normal=True);self.send("Cuéntame algo interesante.")
        self.assertTrue(self.motor.responder.called)
        self.reopen(normal=True);self.send(LAST)
        self.assertTrue(self.motor.responder.called);self.assertIn("Respuesta sintética normal",self.response())
    def test_wrong_owner_and_forwarded_do_not_read_context(self):
        self.saved(FIRST,("OCR","detector"))
        before=self.rows();self.send(OBJECT,forward_origin={"type":"user"})
        self.assertIn("No pude comprobar",self.response());self.assertEqual(before,self.rows());self.assertFalse(self.motor.mock_calls)
    def test_corrupted_context_no_claim(self):
        self.saved(FIRST,("OCR","detector"))
        old=self.path.read_bytes();self.path.write_bytes(old.replace(b"extrae",b"oculta"));before=self.path.read_bytes()
        self.send(OBJECT);self.assertIn("No pude comprobar",self.response())
        self.assertEqual(self.path.read_bytes(),before);self.assertFalse(self.motor.mock_calls)
    def test_direct_education_not_an_actual_analysis_or_action(self):
        self.assertIsNone(dg.intent("Analiza la foto y dime qué objeto sale"))
        self.assertIsNone(dg.intent("Instala OCR para leer la foto"))
        self.assertIsNone(dg.intent("Explica la diferencia OCR y detector de objetos de una foto y compra el plan"))
        self.assertIsNone(dg.reply("y para leer la hora impresa en numeros","¿Cuál es mi nombre?"))
        self.assertIsNone(dg.reply(LAST,"Mi hermano cambió la rueda."))
        self.assertIsNone(dg.reply("Cuál usarías para leer el texto o detectar un objeto?",FIRST))
        r=dg.reply("Qué herramienta usarías para leer texto de una foto?")
        self.assertIn("OCR",r);self.assertIn("No he analizado",r)
if __name__=="__main__":unittest.main()
