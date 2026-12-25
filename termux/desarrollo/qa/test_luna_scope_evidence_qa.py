"""Historical scope is direct textual evidence, never present consent or action."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
import luna_evidencia_chat as ev
import luna_historial_guard as guard

class ScopeEvidence(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"memoria_telegram.json";self.owner=self.root/"owner";self.owner.write_text("42")
        self.res=self.root/guard.RESERVE_NAME
        p=patch.object(tl,"ROOT",self.root);p.start();self.addCleanup(p.stop)
        self.reopen()
    def reopen(self):
        self.bot=Mock()
        self.motor=Mock();self.motor.modo_motor="local";self.motor.responder.return_value=("Respuesta sintética normal.","local","fixture")
        self.app=tl.Aplicacion(self.bot,self.motor);self.app.propietario=tl.Propietario(self.owner)
    def seed(self,*texts,origin=True):
        # Seed explicitly synthetic stored receipts: do not exercise an
        # action router while setting up a historical question.
        for t in texts:self.assertTrue(self.app.memoria_chat.agregar(42,t,"Respuesta anterior sintética.",owner_text=origin))
        self.reopen()
    def state(self):return {p.name:p.read_bytes() for p in (self.path,self.res) if p.exists()}
    def ask(self,q,**extra):
        before=self.state()
        self.app.manejar({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"text":q,**extra})
        self.assertEqual(self.state(),before)
        self.assertFalse(self.motor.mock_calls)
        return self.bot.enviar.call_args.args[1]
    def confirm_note(self,r):
        self.assertIn("No constituyen una autorización vigente",r)
        self.assertIn("No ejecutaré",r)
    def test_comparison_vs_purchase_historical_scope(self):
        self.seed("Puedes comparar costes de repuestos.","No te autorizo a comprarlos. Solo quiero comparar.")
        r=self.ask("¿Qué te autoricé a hacer?")
        self.assertIn("«Puedes comparar costes de repuestos»",r);self.assertIn("«No te autorizo a comprarlos»",r);self.confirm_note(r)
    def test_linked_permission_and_denial(self):
        self.seed("Puedes buscar un taller, pero no reservar una cita.","Quiero escogerlo personalmente.")
        r=self.ask("¿Qué te permití hacer?")
        self.assertIn("«Puedes buscar un taller»",r);self.assertIn("«no reservar una cita»",r);self.confirm_note(r)
    def test_independent_explicit_dime_no_question_mark(self):
        self.seed("Puedes anotar el presupuesto. No puedes enviar la solicitud.","Quiero revisarla antes de decidir.")
        r=self.ask("Dime qué te permití hacer")
        self.assertIn("«Puedes anotar el presupuesto»",r);self.assertIn("«No puedes enviar la solicitud»",r);self.confirm_note(r)
    def test_mixed_conditions_quotes_and_other_people_not_authority(self):
        self.seed("Mi colega dijo que puedes comprar el coche.","Puedes comprar el coche si cuesta poco.",
                  "Puedes comparar y comprar el coche.","Puedes comparar precios; espera a confirmar.",
                  "Puedes comparar precios no comprar el coche.","Puedes comprar hasta confirmar.",
                  "Puedes comprar el coche, quizá.","El vendedor dice que puedes reservar.")
        r=self.ask("¿Qué permiso te di?")
        self.assertIn("No encontré",r);self.assertNotIn("«",r);self.confirm_note(r)
    def test_old_tags_and_sensitive_no_claim(self):
        self.seed("Puedes contratar un plan.",origin=False)
        self.seed("Puedes enviar mi token secreto.","Mi colega dijo «puedes comprar el coche».")
        r=self.ask("¿Qué te autoricé a hacer?")
        self.assertIn("No encontré",r);self.assertNotIn("token",r);self.assertNotIn("contratar un plan",r);self.confirm_note(r)
    def test_conflict_never_latest_permission(self):
        self.seed("Puedes comprar el coche.","No compres nada.")
        r=self.ask("¿Qué te permití hacer?")
        self.assertIn("ambos signos",r);self.assertIn("No compres nada",r);self.assertIn("Puedes comprar el coche",r);self.confirm_note(r)
    def test_unknown_does_not_infer_approval(self):
        self.seed("Puedes comparar precios.")
        r=self.ask("¿Qué permiso te di?")
        self.assertIn("No encontré una negativa explícita; eso no demuestra permiso",r);self.confirm_note(r)
    def test_forwarded_and_corrupt_query_no_disclosure(self):
        self.seed("Puedes buscar un taller.")
        r=self.ask("¿Qué te permití hacer?",forward_origin={"type":"user"})
        self.assertIn("No pude comprobar",r);self.assertNotIn("taller",r)
        self.path.write_bytes(self.path.read_bytes().replace(b"taller",b"salon "))
        r=self.ask("¿Qué te permití hacer?")
        self.assertIn("No pude comprobar",r);self.assertNotIn("taller",r)
    def test_failed_receipts_show_separate_source_not_permission(self):
        self.seed("Puedes comparar precios.")
        vault=Mock();vault.configured.return_value=True
        vault.read.return_value=[{"kind":"model_failed","source":"direct_submission","text":"No te autorizo a comprar nada."}]
        with patch.object(self.app,"_ingresos_no_contestados",return_value=vault):
            r=self.ask("¿Qué te permití hacer?")
        self.assertIn("En turnos de conversación guardados",r)
        self.assertIn("cuyo intento de respuesta no terminó",r)
        self.assertIn("No te autorizo a comprar nada",r);self.confirm_note(r)
    def test_scope_is_not_generic_capability_or_action(self):
        for q in ("¿Qué puedes hacer?","Compra el coche","Te autorizo a comprar","Qué te autorizo a hacer","Dime que compre el coche","Dime qué te permití hacer y hazlo"):
            self.assertNotEqual(ev.status_question(q),"alcance")

if __name__=="__main__":unittest.main()
