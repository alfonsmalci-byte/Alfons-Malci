import unittest
from fidelity import check

class FidelityTest(unittest.TestCase):
    def test_scoped_fixtures(self):
        good="DETECTED_VALUES_PRESERVED"
        cases=[
            ("Bileta kushton 12 €.", "El billete cuesta 12 euros.", good),
            ("Bileta kushton 12 €.", "El boleto cuesta $12.", "REVIEW"),
            ("12 euro", "12 dólares estadounidenses", "MISMATCH"),
            ("USD 12", "12 dólares estadounidenses", "REVIEW"), # no alpha-prefix rule
            ("12 USD", "12 dólares estadounidenses", good),
            ("12 $", "12 dólares estadounidenses", "REVIEW"),
            ("Porosia kushton 1 500 lekë të vjetra.", "El pedido cuesta 1500 lek antiguos.", good),
            ("Porosia kushton 1 500 lekë të vjetra.", "El pedido cuesta 150 ALL.", "MISMATCH"),
            ("Porosia kushton 1 500 lekë të vjetra.", "El pedido cuesta 1500 lek.", "REVIEW"),
            ("1 500 ALL", "1500 ALL", good),
            ("Kushton 1500 lekë.", "Cuesta 1500 lek.", "REVIEW"),
            ("Kushton 1500.", "Cuesta 1500.", "REVIEW"),
            ("1500 lekë të rinj", "1500 lek nuevos", good),
            ("1500 lekë të rinj", "1500 ALL", "MISMATCH"),
            ("1,500 ALL", "1500 ALL", "REVIEW"),
            ("1,5 litra", "1.50 litros", good),
            ("-2 kg", "2 kilos", "MISMATCH"),
            ("12 euro", "12,0 euros", good),
            ("SHBA: 3 dollarë amerikanë", "EEUU: 3 USD", good),
            ("14 €", "14 € y", good), # Not an assertion of overall meaning or grammar.
            ("14 €", "14 EUR y 17", "REVIEW"),
            ("14 €", "14 EUR y 17 USD", "MISMATCH"),
            ("Çmimi: １２ euro", "12 euros", "REVIEW"),
            ("Bileta kushton 12 euro.", "El billete cuesta 12 euros\xad.", "REVIEW"),
            ("Përshëndetje", "Hola", "NOT_APPLICABLE"),
            ("Mos dërgo 12 euro. Dërgo 3 euro nesër.", "No envíes 12 euros; envía tres euros mañana.", good),
            ("Mos dërgo 12 euro. Dërgo 3 euro nesër.", "Envía 12 euros. No envíes 3 euros mañana.", "MISMATCH"),
            ("Mos dërgo 12 euro. Dërgo 3 euro nesër.", "No envíes 3 euros. Envía 12 euros mañana.", "MISMATCH"),
            ("Mos dërgo 12 euro. Dërgo 3 euro nesër.", "No envíes 12 euros. Envía 3 USD mañana.", "MISMATCH"),
            ("Mos merr 2 litra ujë. Merr 3 kilogramë miell.", "No tomes dos litros de agua. Toma tres kilos de harina.", good),
            ("Mos merr 2 litra ujë. Merr 3 kilogramë miell.", "No tome dos litros de agua. Tome tres kilos de harina.", good),
            ("Mos merr 2 litra ujë. Merr 3 kilogramë miell.", "No tome dos litros de agua.", "REVIEW"),
            ("Mos merr 2 litra ujë. Merr 3 kilogramë miell.", "No compres dos litros de agua, toma tres kilos de harina.", "REVIEW"),
            ("Nuk kam 12 euro; kam vetëm 3 euro.", "No tengo 12 euros; solo tengo 3 euros.", good),
            ("No envíes 12 euros. Envía 3 euros mañana.", "Mos dërgo 12 euro. Dërgo 3 euro nesër.", good),
            ("Porosia kushton 1 500 lekë të vjetra.", "El pedido cuesta 1500 lek nuevos.", "MISMATCH"),
        ]
        for idx,(src,dst,want) in enumerate(cases,1):
            with self.subTest(case=idx):
                self.assertEqual(check(src,dst),want)

    def test_unseen_mutations(self):
        src="Mos dërgo 24,50 euro. Dërgo 7 ALL."
        good="No envíes 24.50 euros; envía 7 ALL."
        self.assertEqual(check(src,good),"DETECTED_VALUES_PRESERVED")
        for changed in [
            "Envía 24.50 euros; no envíes 7 ALL.",
            "No envíes 7 ALL; envía 24.50 euros.",
            "No envíes 24.51 euros; envía 7 ALL.",
            "No envíes 24.50 euros; envía 7 EUR.",
            "No envíes 24.50 euros; envía 7 lek.",
            "No envíes 24.50 euros.",
            "No compres 24.50 euros; envía 7 ALL.",
            "Procura no enviar 24.50 euros; envía 7 ALL.",
            "No envíes 24.50 euros; envía -7 ALL.",
            "No envíes 24.50 euros; envía 7₄ ALL.",
            "No envíes 024.500 euros; envía 7 ALL.",
            "No envíes 24.50 euros; envía 7 ALL; envía 7 ALL.",
        ]:
            with self.subTest(output=changed):
                self.assertIn(check(src,changed),{"MISMATCH","REVIEW"})

    def test_recorded_engine_outputs_not_live_inference(self):
        contrast="Mos dërgo 12 euro. Dërgo 3 euro nesër."
        examples=[
            ("Bergamot", contrast, "No envíes $12. Envíe $ 3 mañana.", "REVIEW"),
            ("OPUS merged", contrast, "No envíes 12 euros, envía 3 euros mañana.", "REVIEW"),
            ("OPUS float32", "Bileta kushton 12 €.", "El boleto cuesta $12.", "REVIEW"),
            ("OPUS int8", "Mos merr 2 litra ujë. Merr 3 kilogramë miell.", "No compres dos litros de agua.", "REVIEW"),
            ("OPUS int8 control", "Në depo ka 1,5 litra ujë dhe 2 kilogramë oriz.", "En el almacén hay 1,5 litros de agua y 2 kilos de arroz.", "DETECTED_VALUES_PRESERVED"),
        ]
        for label, src, dst, want in examples:
            with self.subTest(engine=label):
                self.assertEqual(check(src,dst),want)

if __name__=="__main__":
    unittest.main()
