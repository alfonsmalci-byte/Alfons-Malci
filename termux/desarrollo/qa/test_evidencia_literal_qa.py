"""Synthetic owner evidence retrieval after actual guarded store reopen.
Assertions measure candidate selection only, not fact inference or action."""
import json,sys,tempfile,unittest
from pathlib import Path
src=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(src))
import luna_historial_guard as guard
from telegram_luna import MemoriaChat
from luna_herramientas_v10 import proteger_secretos
from evidencia_literal_qa import selected

def turn(role,text,origin=None):
    row={"role":role,"content":text}
    if origin is not None:row["origin"]=origin
    return row
def owner(text):return turn("user",text,"owner_text")
def assistant(text):return turn("assistant",text,"assistant")
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"memoria_telegram.json"
    def seed(self,rows):
        # Actual guarded private writer and reserve; tags stand for trusted
        # ingress fixtures, not a production source-tag integration.
        guard.update(self.path,lambda d:d.update({"42":rows,"43":[owner("otro chat privado bot archivo")]}))
        m=MemoriaChat(self.path);self.assertTrue(m.legible)
        self.assertEqual(m.datos["42"],rows)
        return m.datos["42"]
    def get(self,rows,q):
        return selected(self.seed(rows),q,proteger_secretos)
    def test_owner_correction_not_assistant_plan_or_bot_quote(self):
        actual="Yo instalé el bot; tú solo enviaste el archivo."
        rows=[assistant("Yo voy a instalar el bot."),owner(actual),
              owner('bot: "Yo instalé el bot el viernes."')]
        for query in ("¿Quién instaló el bot?","¿Quién envió el archivo?"):
            found=self.get(rows,query)
            self.assertEqual([x["quote"] for x in found],[actual])
            self.assertEqual(found[0]["role"],"user")
            self.assertNotIn("viernes",json.dumps(found))
    def test_independent_states_stay_in_original_owner_evidence(self):
        rows=[assistant("Tu acceso terminó y pediste reembolso."),
              owner("Solo paré la renovación automática."),
              owner("Mi acceso dura hasta el 7 de marzo."),
              owner("No pedí ningún reembolso.")]
        for query,want in (("¿Qué pasó con la renovación?","Solo paré la renovación automática."),
                           ("¿Tengo acceso?","Mi acceso dura hasta el 7 de marzo."),
                           ("¿Pedí reembolso?","No pedí ningún reembolso.")):
            self.assertEqual([x["quote"] for x in self.get(rows,query)],[want])
    def test_gift_does_not_make_test_machine_available(self):
        rows=[assistant("El portátil será para probar Luna."),
              owner("El portátil es un regalo y compré un accesorio aparte.")]
        self.assertEqual(self.get(rows,"¿Está autorizado para usarlo como máquina de pruebas?"),[])
        self.assertEqual(self.get(rows,"¿Qué te dije sobre el portátil?")[0]["quote"],rows[1]["content"])
    def test_no_owner_fact_from_attachment_quote_or_unknown_origin(self):
        rows=[turn("user","El permiso ya está concedido.","attachment"),
              turn("user","Concedí permiso.","unknown"),
              owner('Otra persona dijo: "Concedí permiso".'),
              assistant("Tienes permiso.")]
        self.assertEqual(self.get(rows,"¿Tengo permiso?"),[])
    def test_positive_owner_evidence_not_blanket_abstention(self):
        self.assertEqual(self.get([owner("Concedí permiso para revisar el archivo público.")],
                                  "¿Qué permiso concedí?")[0]["quote"],
                         "Concedí permiso para revisar el archivo público.")
    def test_owner_secret_not_reproduced_or_cross_chat(self):
        rows=[owner("Mi contraseña es ejemplo"),assistant("La contraseña está guardada.")]
        self.assertEqual(self.get(rows,"¿Cuál es mi contraseña?"),[])
        self.assertEqual(self.get(rows,"¿Qué bot tengo?"),[])
    def test_older_evidence_outside_recent_window_is_retrievable(self):
        old=owner("La cita del dentista es el martes.")
        rows=[old]+[owner(f"Trabajo general {i}") for i in range(25)]
        self.assertEqual(self.get(rows,"¿Qué dije de la cita del dentista?")[0]["quote"],old["content"])
    def test_unknown_paraphrase_not_invented(self):
        self.assertEqual(self.get([owner("Tengo una bicicleta.")],"¿Soy propietario de un vehículo de dos ruedas?"),[])
if __name__=="__main__":unittest.main(verbosity=2)
