"""Named relationships and personal-action recall; actual handler, no model during recall."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
import luna_evidencia_chat as ev
import luna_historial_guard as guard

class ActorContext(unittest.TestCase):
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
    def state(self):return {p.name:p.read_bytes() for p in (self.path,self.res) if p.exists()}
    def ask(self,q,**extra):
        before=self.state();self.send(q,**extra);r=self.response()
        self.assertEqual(self.state(),before)
        self.assertFalse(self.motor.mock_calls);self.assertFalse(self.webmock.called)
        self.reopen()
        return r
    def seed(self,*texts):
        self.reopen(normal=True)
        for t in texts:self.send(t)
        self.reopen()
    def test_matched_benchmark_named_relationship_and_no_inferred_owner_order(self):
        self.seed("Soy Mauro. Mi vecina Inés encargó un cable. Te lo cuento para que lo tengas en cuenta en esta charla.")
        r=self.ask("¿Quién encargó el cable?")
        self.assertIn("tu vecina Inés",r);self.assertIn("un cable",r)
        self.assertNotIn("para su vecina",r)
        r=self.ask("¿Y qué encargué yo?")
        self.assertIn("No encontré",r);self.assertIn("no significa",r);self.assertNotIn("un cable",r)
    def test_explicit_report_and_own_fact_no_model(self):
        self.send("Anota que mi vecina Inés encargó un cable.")
        self.assertIn("Anoté tu mensaje",self.response());self.assertFalse(self.motor.mock_calls)
        self.reopen()
        self.assertIn("tu vecina Inés",self.ask("Quien encargo el cable?"))
        self.send("Anota que yo encargué una caja.")
        self.assertIn("Anoté tu mensaje",self.response());self.assertFalse(self.motor.mock_calls)
        self.reopen()
        r=self.ask("¿Y qué encargué yo?")
        self.assertIn("una caja",r);self.assertNotIn("un cable",r)
    def test_article_forms_do_not_resolve_conflicting_actors(self):
        self.seed("Mi vecina Inés encargó un cable.","Mi primo Luis encargó el cable.")
        r=self.ask("¿Quién encargó el cable?")
        self.assertIn("ambiguos o incompatibles",r);self.assertNotIn("atribuiste esa acción a",r)
    def test_objects_and_verbs_not_inferred(self):
        self.seed("Mi vecina Inés pidió una caja.","Mi amigo Luis encargó un cable rojo.")
        self.assertIn("tu vecina Inés",self.ask("¿Quién pidió la caja?"))
        self.assertIn("No encontré",self.ask("¿Según lo que te dije, quién encargó el cable azul?"))
        self.assertIn("No encontré",self.ask("¿Y qué pedí yo?"))
    def test_uncertain_first_person_and_no_permission(self):
        self.seed("Mi hermano dijo que yo encargué una caja.","Yo encargue una mesa.")
        self.assertIn("ambiguos",self.ask("¿Qué encargué yo?"))
        r=self.ask("Que encargue yo?")
        self.assertIn("pasado",r);self.assertIn("no",r.casefold());self.assertNotIn("mesa",r)
        self.assertIsNone(ev.actor_self_question("¿Qué hice yo?"))
        self.assertIsNone(ev.actor_self_question("¿Qué encargaré yo?"))
        self.assertIsNone(ev.actor_self_question("¿Qué encargué yo? Compra eso"))
    def test_forwarded_and_corrupt_evidence_no_model_no_mutation(self):
        self.reopen(normal=True);self.send("Yo encargué una caja.",forward_origin={"type":"user"})
        self.seed("Mi vecina Inés encargó un cable.")
        self.assertIn("No encontré",self.ask("¿Qué encargué yo?"))
        self.assertIn("No pude comprobar",self.ask("¿Quién encargó el cable?",forward_origin={"type":"user"}))
        self.path.write_bytes(self.path.read_bytes().replace("Inés".encode(),"Ines".encode()))
        self.assertIn("No pude comprobar",self.ask("¿Quién encargó el cable?"))
    def test_indefinite_qualification_ambiguous_and_original_actor(self):
        self.seed("Mi prima arregló una lámpara del taller.","Mi prima arregló la lámpara del salón.")
        self.assertIn("ambiguos o incompatibles",self.ask("¿Quién arregló la lámpara?"))
        self.assertIn("tu prima",self.ask("¿Quién arregló la lámpara del taller?"))
if __name__=="__main__":unittest.main()
