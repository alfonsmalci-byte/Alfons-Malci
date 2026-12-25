"""Actual handler and local exact arithmetic, not a model simulation."""
import tempfile,unittest,json
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
import luna_historial_guard as guard

FIRST="En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?"
FOLLOW="¿Y cuánto me falta?"
CORRECT="Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?"

class BudgetDialogue(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"memoria_telegram.json";self.owner=self.root/"owner";self.owner.write_text("42")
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
    def test_correct_after_reopen_exact_operands(self):
        self.saved(FIRST,("7 cajas","56 €","Faltan 6 €","No he comprado nada"))
        self.saved(FOLLOW,("último cálculo guardado","Faltan 6 €","56 €"))
        self.saved(CORRECT,("6 cajas","48 €","sobran 2 €"))
        self.saved("¿Y cuánto me sobra?",("6 cajas","48 €","sobran 2 €"))
    def test_numeric_new_anchor_overrides_old_and_decimal(self):
        self.saved(FIRST,("56 €",))
        self.saved("Tengo 10 euros y compro 3 unidades a 2,35 euros cada una",("7.05 €","sobran 2.95 €"))
        self.saved("¿Y cuánto me sobra?",("3 unidades","sobran 2.95 €"))
    def test_unknown_unit_not_substituted(self):
        self.saved(FIRST,("56 €",))
        r=self.saved("Perdona, eran seis botellas. ¿Me alcanza?",("Confírmame","cajas"))
        self.assertNotIn("48 €",r);self.assertNotIn("sobran",r)
    def test_ambiguous_euros_do_not_claim_result(self):
        r=self.saved("Tengo 1.200 euros y compro 7 cajas a 8 euros cada una",("Importe ambiguo",))
        self.assertNotIn("Coste:",r);self.assertNotIn("Saldo:",r)
        self.saved(FOLLOW,("Importe ambiguo",))
    def test_unrelated_context_keeps_normal_router_and_new_anchor(self):
        self.saved(FIRST,("56 €",))
        self.reopen(normal=True);self.send("Cuéntame algo interesante.")
        self.assertTrue(self.motor.responder.called)
        self.reopen(normal=True);self.send(FOLLOW)
        self.assertTrue(self.motor.responder.called);self.assertIn("Respuesta sintética normal",self.response())
        self.reopen();self.saved(FIRST,("56 €",))
        self.saved(FOLLOW,("Faltan 6 €",))
    def test_forwarded_and_corrupt_context_do_not_compute(self):
        self.saved(FIRST,("56 €",))
        before=self.path.read_bytes();self.send(FOLLOW,forward_origin={"type":"user"})
        self.assertIn("No pude comprobar",self.response());self.assertEqual(before,self.path.read_bytes());self.assertFalse(self.motor.mock_calls)
        self.path.write_bytes(before.replace(b"56",b"55"));damaged=self.path.read_bytes()
        self.send(FOLLOW);self.assertIn("No pude comprobar",self.response());self.assertEqual(damaged,self.path.read_bytes());self.assertFalse(self.motor.mock_calls)
    def test_no_interception_of_conditional_or_action(self):
        import luna_presupuesto_dialogo as dg
        for text in ("Compra 6 cajas por 48 euros","Si tengo 50 euros y compro 7 cajas a 8 euros, ¿cuánto me falta?","Tengo 50 euros y compro 7 cajas a 8 euros y contrata el plan","Mi amigo tiene 50 euros y compra 7 cajas a 8 euros"):
            self.assertIsNone(dg.intent(text))
        self.assertIsNone(dg.reply(self.root,FOLLOW,["Cuéntame otra cosa"],lambda x:x))
if __name__=="__main__":unittest.main()
