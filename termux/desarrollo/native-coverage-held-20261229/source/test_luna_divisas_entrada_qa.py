"""Replay the owner's previously tested wording through actual handler.
Synthetic reference table only, not a live/retail quote."""
from datetime import datetime,timezone
from decimal import Decimal
import unittest
from unittest.mock import Mock,patch
import luna_divisas as d
import telegram_luna as tl
from test_telegram_luna import _aplicacion_falsa
NOW=int(datetime(2026,12,24,15,0,tzinfo=timezone.utc).timestamp())
STAMP=int(datetime(2026,12,24,12,0,tzinfo=timezone.utc).timestamp())
DATA={"result":"success","base_code":"EUR","time_last_update_unix":STAMP,"rates":{"EUR":1,"ALL":Decimal("89.52")}}
class Test(unittest.TestCase):
    def invoke(self,question,data=DATA,*,failure=False,mode="nube"):
        motor=Mock(modo_motor=mode)
        app=_aplicacion_falsa(motor)
        # Each synthetic app invocation is independent, not another turn of one process.
        # Reset and restore both cotizacion state variables with all other fixture mocks.
        with patch.object(d,"_CACHE",None),patch.object(d,"_PROXIMO_INTENTO",None),patch.object(d.time,"time",return_value=NOW), \
             patch.object(d,"descargar",side_effect=OSError("synthetic outage") if failure else None,return_value=data) as fetch, \
             patch.object(tl,"buscar_contexto",side_effect=AssertionError("irrelevant search")) as search:
            app.manejar({"chat":{"id":1,"type":"private"},"text":question})
            search.assert_not_called();motor.responder.assert_not_called();motor.responder_imagen.assert_not_called()
            return app.telegram.enviados[-1][1],fetch.call_count
    def test_owner_wording_and_source(self):
        out,n=self.invoke("Me puedes decir cómo está el cambio dela valuta desde lek a euro")
        self.assertEqual(n,1);self.assertIn("1 ALL",out);self.assertIn("1 EUR ≈ 89,52 ALL",out)
        self.assertIn("24/12/2026 12:00 UTC",out);self.assertIn("ExchangeRate-API",out)
        self.assertIn("no cotización instantánea",out)
    def test_two_directions_and_arithmetic(self):
        out,n=self.invoke("cuántos euros son 5000 lek")
        self.assertEqual(n,1)
        self.assertIn("5000 ALL ≈ ",out)
        value=out.splitlines()[0].split("≈")[1].strip().split()[0]
        self.assertEqual(Decimal(value.replace(",",".")).quantize(Decimal(".01")),Decimal("55.85"))
        out,n=self.invoke("convertir 10 euros a lek")
        self.assertEqual(n,1);self.assertIn("10 EUR ≈ 895,2 ALL",out)
    def test_stale_and_failure_no_guess(self):
        out,n=self.invoke("cambio lek a euro",dict(DATA,time_last_update_unix=NOW-49*3600))
        self.assertEqual(n,1);self.assertIn("No pude obtener",out);self.assertNotIn("≈",out)
        out,n=self.invoke("cambio lek a euro",failure=True)
        self.assertEqual(n,1);self.assertIn("No pude obtener",out);self.assertNotIn("≈",out)
    def test_local_mode_no_fetch(self):
        out,n=self.invoke("cuántos euros son 5000 lek",mode="local")
        self.assertEqual(n,0);self.assertIn("Modo local",out);self.assertNotIn("≈",out)
    def test_ambiguous_and_historical_no_network(self):
        for question in ("cambio lek a euro ayer","cuantos euros son 5.000 lek"):
            with self.subTest(question=question):
                out,n=self.invoke(question);self.assertEqual(n,0);self.assertIn("Solo puedo",out);self.assertNotIn("≈",out)
if __name__=="__main__":unittest.main(verbosity=2)
