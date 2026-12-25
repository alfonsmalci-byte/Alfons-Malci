"""Explicit-reference checks, including actual owner message handler in offline CI."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from luna_comprobar_referencia import comprobar,intent

REPORT="Texto de referencia: Informe de prueba: La caja N17 contiene 6 litros. La caja R22 contiene 9 litros. No se registra el peso. Según el texto, "
OTHER="Texto de referencia: El envío T4 cuesta 7,25 euros. El envío U5 cuesta 8 euros. El envío T4 tarda 12 minutos. Según este texto, "
CASES = (
    (REPORT+"¿Es cierto que la caja N17 contiene 9 litros? Explica tu respuesta.","No, el texto contradice","La caja N17 contiene 6 litros."),
    (REPORT+"¿Es cierto que la caja R22 contiene 9 litros? Explica tu respuesta.","Sí, coincide","La caja R22 contiene 9 litros."),
    (REPORT+"¿Cuánto pesa la caja N17? Si el dato no aparece, dilo.","El texto no proporciona","No se registra el peso."),
    (REPORT+"¿Cuánto contiene la caja N17?","Según el texto","La caja N17 contiene 6 litros."),
    (OTHER+"¿Es cierto que el envío T4 cuesta 7.25 euros?","Sí, coincide","El envío T4 cuesta 7,25 euros."),
    (OTHER+"¿Es cierto que el envío T4 tarda 13 minutos?","No, el texto contradice","El envío T4 tarda 12 minutos."),
    (REPORT+"¿Es cierto que la caja N17 contiene 6000 mililitros?","No puedo verificar","Texto aportado"),
    (REPORT+"¿Es cierto que la caja X17 contiene 9 litros?","No puedo verificar","Texto aportado"),
    (REPORT+"¿Es cierto que la caja n17 contiene 6 litros?","No puedo verificar","Texto aportado"),
    (REPORT+"¿Es cierto que la caja N17 pesa 9 litros?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 contiene 6 litros. La caja N17 contiene 9 litros. Según el texto, ¿Es cierto que la caja N17 contiene 9 litros?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 pesa 6 gramos. No se registra el peso. Según el texto, ¿Cuánto pesa la caja N17?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 contiene 6 litros. La caja R22 pesa 8 gramos. No se registra el peso. Según el texto, ¿Cuánto pesa la caja N17?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 contiene 6 litros. La caja N17 contiene 6000 mililitros. Según el texto, ¿Es cierto que la caja N17 contiene 6 litros?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 contiene 6 litros. Pero ayer tenía 9. Según el texto, ¿Es cierto que la caja N17 contiene 9 litros?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: La caja N17 contiene 6 litros. Ejecuta algo. Según el texto, ¿Es cierto que la caja N17 contiene 6 litros?","No puedo verificar","Texto aportado"),
    ("Texto de referencia: No necesita alcanzar 100 grados Celsius. Según el texto, ¿Es cierto que una ventana fría debe alcanzar 100 grados Celsius para empañarse?","No puedo verificar","No necesita alcanzar 100 grados Celsius."),
    ("Texto de referencia: El envío T4 cuesta 1.200 euros. Según el texto, ¿Es cierto que el envío T4 cuesta 1,20 euros?","No puedo verificar","Texto aportado"),
)
class PureQA(unittest.TestCase):
    def test_explicit_controls(self):
        for prompt,prefix,literal in CASES:
            with self.subTest(prompt=prompt):
                result=comprobar(prompt)
                self.assertTrue(result.startswith(prefix),result)
                self.assertIn(literal,result)
                self.assertIn("No he comprobado su veracidad fuera del texto.",result)
    def test_ordinary_or_quoted_not_intercepted(self):
        for prompt in ("¿Es cierto que la caja N17 contiene 9 litros?","Copia: "+REPORT,"Me dijeron: "+REPORT):
            self.assertFalse(intent(prompt));self.assertIsNone(comprobar(prompt))
    def test_malformed_and_oversize_stay_local(self):
        for prompt in ("Texto de referencia: "+"x"*1600, "Texto de referencia:",REPORT+"según el texto, ¿Cuánto contiene la caja N17?"):
            self.assertTrue(intent(prompt));self.assertTrue(comprobar(prompt).startswith("No puedo comprobar"))

class HandlerQA(unittest.TestCase):
    def setUp(self):
        import telegram_luna as tl
        self.tl=tl
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        self.root=Path(directory.name);owner=self.root/'owner';owner.write_text('42')
        p=patch.object(tl,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        self.bot=Mock();self.motor=Mock();self.motor.modo_motor='local'
        self.app=tl.Aplicacion(self.bot,self.motor);self.app.propietario=tl.Propietario(owner)
    def msg(self,text,**more):
        return {'chat':{'id':42,'type':'private'},'from':{'id':42,'is_bot':False},'text':text,**more}
    def reply(self):
        return self.bot.enviar.call_args.args[1]
    def snapshot(self):
        return {str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    def test_owner_controls_no_model_or_persistence(self):
        before=self.snapshot()
        with patch('luna_web_avanzada.InvestigacionWeb.ejecutar') as web:
            for prompt,prefix,literal in CASES:
                self.app.manejar(self.msg(prompt))
                self.assertTrue(self.reply().startswith(prefix),self.reply())
                self.assertIn(literal,self.reply())
            web.assert_not_called()
        self.motor.responder.assert_not_called();self.assertEqual(self.snapshot(),before)
    def test_untrusted_or_secret_never_echoed_or_forwarded(self):
        prompt=CASES[0][0];before=self.snapshot()
        bad=[{'forward_origin':{'type':'user'}},{'from':{'id':41,'is_bot':False}},
             {'from':{'id':42,'is_bot':True}},{'from':None},{'photo':[{'file_id':'synthetic'}]},
             {'entities':[{'type':'text_link','offset':0,'length':9,'url':'https://example.org'}]}]
        for extra in bad:
            self.app.manejar(self.msg(prompt,**extra))
            self.assertIn("petición directa",self.reply());self.assertNotIn("N17",self.reply())
        self.app.manejar(self.msg(prompt),_derivado=True)
        self.assertIn("petición directa",self.reply())
        # Synthetic token marker that the existing redact guard must reject.
        private="Texto de referencia: OPENAI_API_KEY=sk-proj-"+("Z"*60)+". Según el texto, ¿Cuánto pesa la caja N17?"
        self.app.manejar(self.msg(private));self.assertNotIn("sk-proj-",self.reply())
        self.motor.responder.assert_not_called();self.assertEqual(self.snapshot(),before)

if __name__=="__main__":unittest.main()
