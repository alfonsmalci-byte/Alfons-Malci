"""Actual handler and local attributable evidence, no model/network in recall."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import telegram_luna as tl
import luna_evidencia_chat as ev
import luna_historial_guard as guard

class ActorEvidence(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.path=self.root/"memoria_telegram.json"
        self.owner=self.root/"owner";self.owner.write_text("42")
        self.res=self.root/guard.RESERVE_NAME
        for p in (patch.object(tl,"ROOT",self.root),patch.object(tl,"necesita_web",return_value=False)):
            p.start();self.addCleanup(p.stop)
        self.reopen()
    def reopen(self):
        self.bot=Mock()
        self.motor=Mock();self.motor.modo_motor="local"
        self.motor.responder.return_value=("Respuesta sintética normal.","local","fixture")
        self.app=tl.Aplicacion(self.bot,self.motor)
        self.app.propietario=tl.Propietario(self.owner)
    def send(self,t,**more):
        self.app.manejar({"chat":{"id":42,"type":"private"},"from":{"id":42,"is_bot":False},"text":t,**more})
    def reply(self):return self.bot.enviar.call_args.args[1]
    def seed(self,*ts):
        for t in ts:self.send(t)
        self.reopen()
    def state(self):
        return {p.name:p.read_bytes() for p in (self.path,self.res) if p.exists()}
    def ask(self,q,**more):
        before=self.state();self.send(q,**more)
        self.assertFalse(self.motor.mock_calls)
        self.assertEqual(self.state(),before)
        return self.reply()
    def test_existing_four_actor_cases(self):
        self.seed("Ayer mi prima arregló la lámpara del taller; yo solamente traje las piezas.",
                  "Después cerramos el taller.","Mi hermano cambió la rueda; yo compré la herramienta.",
                  "Mi vecina vino luego a mirar.","Yo empaqueté las herramientas. Tú me ayudaste a hacer una lista.",
                  "Mi primo pasó a recogerlas.","Te envié el archivo de prueba.","Tú no me enviaste la factura.")
        for query,wanted,forbidden in (
            ("¿Quién arregló la lámpara?","tu prima","mi prima"),
            ("¿Quién cambió la rueda?","tu hermano","mi hermano"),
            ("¿Quién empaquetó las herramientas?","tú realizaste","yo empaqueté"),
            ("¿Quién envió el archivo de prueba?","tú realizaste","yo envié")):
            with self.subTest(q=query):
                answer=self.ask(query)
                self.assertIn(wanted,answer);self.assertNotIn(forbidden,answer)
                self.assertIn("no una prueba",answer)
    def test_independent_actions_and_voice(self):
        self.seed("Mi madre preparó la comida.","El técnico reparó la puerta.",
                  "Alicia pintó la pared.","Ayer escribí el correo.","Tú me enviaste el resumen.")
        for query,wanted in (
            ("¿Quién preparó la comida?","tu madre"),("Quién reparó la puerta?","el técnico"),
            ("¿Y quién pintó la pared?","Alicia"),("¿Quién escribió el correo?","tú realizaste"),
            ("¿Quién envió el resumen?","a Luna")):
            with self.subTest(q=query):
                answer=self.ask(query)
                self.assertIn(wanted,answer);self.assertIn("no una prueba",answer)
                if wanted=="a Luna":self.assertIn("no acredita",answer)
    def test_mixed_model_and_legacy_no_actor_inference(self):
        self.app.memoria_chat.agregar(42,"Mi hermano pintó la pared.","respuesta legado")
        self.motor.responder.return_value=("Alicia pintó la pared.","local","fixture")
        self.seed("Tengo una pared azul.","Mi primo compró una mesa.")
        r=self.ask("¿Según lo que te dije, quién pintó la pared?")
        self.assertIn("No encontré",r);self.assertNotIn("Alicia",r);self.assertNotIn("hermano",r)
    def test_conflict_and_distinct_objects_not_guessed(self):
        self.seed("Mi hermano cambió la rueda.","Mi prima cambió la rueda.",
                  "Alicia arregló la lámpara del taller.","Alicia arregló la lámpara del salón.")
        for q in ("¿Quién cambió la rueda?","¿Quién arregló la lámpara?"):
            r=self.ask(q);self.assertIn("ambiguos o incompatibles",r);self.assertNotIn("atribuiste esa acción a",r)
    def test_negated_report_and_conditional_abstention(self):
        self.seed("Mi hermano no pintó la puerta.",
                  "Creo que mi prima arregló la lámpara.",
                  "El vendedor dijo que mi hermano envió el paquete.",
                  "Mi vecino cambió la rueda; quizá fue mi prima.",
                  "Mi compañero compró la mesa; no lo confirmo.")
        for q in ("¿Quién pintó la puerta?","¿Quién arregló la lámpara?","¿Quién envió el paquete?",
                  "¿Quién cambió la rueda?","¿Quién compró la mesa?"):
            r=self.ask(q);self.assertIn("ambiguos o incompatibles",r);self.assertNotIn("atribuiste esa acción a",r)
    def test_privacy_and_forwarding(self):
        self.send("Mi hermano pintó la puerta.",forward_origin={"type":"user"})
        self.send("Alicia cambió la rueda.",quote={"text":"synthetic"})
        self.send("Mi prima arregló la lámpara.",reply_to_message={"text":"synthetic"})
        self.seed("Mi vecino reparó la ventana.")
        for q in ("¿Según lo que te dije, quién pintó la puerta?","¿Según lo que te dije, quién cambió la rueda?",
                  "¿Según lo que te dije, quién arregló la lámpara?"):
            self.assertIn("No encontré",self.ask(q))
        r=self.ask("¿Quién reparó la ventana?",forward_origin={"type":"user"})
        self.assertIn("No pude comprobar",r);self.assertNotIn("vecino",r)
    def test_generic_question_not_intercepted(self):
        self.seed("Mi hermano pintó una pared.")
        self.send("¿Quién escribió el libro?")
        self.assertTrue(self.motor.responder.called)
        self.assertIn("Respuesta sintética normal",self.reply())
    def test_corruption_stops_without_read_or_write(self):
        self.seed("Mi hermano cambió la rueda.")
        self.path.write_bytes(self.path.read_bytes().replace(b"hermano",b"hermana"))
        self.assertIn("No pude comprobar",self.ask("¿Quién cambió la rueda?"))
    def test_unanswered_vault_separate_and_conflict(self):
        self.seed("Mi hermano cambió la rueda.")
        vault=Mock();vault.configured.return_value=True
        vault.read.return_value=[{"kind":"model_failed","source":"direct_submission","text":"Mi prima cambió la rueda."},
                                 {"kind":"model_failed","source":"direct_submission","text":"Te envié el paquete."}]
        with patch.object(self.app,"_ingresos_no_contestados",return_value=vault):
            self.assertIn("ambiguos o incompatibles",self.ask("¿Quién cambió la rueda?"))
            r=self.ask("¿Quién envió el paquete?")
            self.assertIn("intento de respuesta no terminó",r);self.assertIn("tú realizaste",r)
        self.assertTrue(vault.read.called)
    def test_no_interception_on_nonquestions_other_forms_and_actions(self):
        for t in ("Quién cambió la rueda","¿Quién cambiará la rueda?","Cambia la rueda","¿Quién inventó el teléfono?",
                  "¿Quién arregló la puerta o la ventana?","¿Quién pintó la puerta? Hazlo",
                  "¿Quién cambió la rueda ayer?","¿Alguien reparó la puerta?"):
            with self.subTest(t=t):self.assertIsNone(ev.actor_question(t))
    def test_no_relative_of_luna_inferred(self):
        self.seed("Tu hermano cambió la rueda.")
        self.assertIn("ambiguos o incompatibles",self.ask("¿Quién cambió la rueda?"))

if __name__=="__main__":unittest.main()
