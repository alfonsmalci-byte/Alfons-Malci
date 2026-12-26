"""QA isolated: exact source calculator + independent verifier, no APIs."""
import unittest
from decimal import Decimal
from luna_herramientas_v10 import calcular
from luna_verificador import verificar_resultado_decimal

class RoundingQA(unittest.TestCase):
    def test_intermediate_rounding(self):
        for expr, expected in {
            '1/3*3':'1',
            '2/3-1/3':'0.3333333333333333333333333333',
            '(100/3)*3':'100',
            '(1/3+1/3+1/3)':'1',
            '123456789012345678901234*1000000+1-123456789012345678901234*1000000':'1',
            '-1/3*3':'-1',
        }.items():
            with self.subTest(expr=expr):
                actual=calcular(expr)
                self.assertEqual(Decimal(actual),Decimal(expected))
                self.assertTrue(verificar_resultado_decimal(expr, actual, True).startswith("Correcto."))

    def test_legacy_and_display(self):
        for expr, expected in {
            '0.10+0.20':'0.30', '0.1+0.2':'0.3', '25*18':'450',
            '(200-35)/3':'55', '1/2':'0.5',
            '1/3':'0.3333333333333333333333333333', '-5%3':'-2',
            '5%3':'2', '1e2+2':'102', '1,5+2':'3.5',
        }.items():
            with self.subTest(expr=expr):
                self.assertEqual(calcular(expr),expected)

    def test_invalid_still_rejected(self):
        for expr in ('2**999999','__import__("os")','1//2','1/0','9'*55+'*'+'9'*55,'1+'*101+'1'):
            with self.subTest(expr=expr):
                with self.assertRaises((ValueError,ArithmeticError,SyntaxError)):
                    calcular(expr)

    def test_verifier_still_blocks_approx_nonterminal_and_incorrect(self):
        for expr, actual in (('1/3','0.3333333333333333333333333333'),('1/3*3','0.9999999999999999999999999999'),('2/3-1/3','0.3333333333333333333333333334')):
            with self.subTest(expr=expr):
                self.assertFalse(verificar_resultado_decimal(expr,actual,False).startswith("Correcto."))

if __name__ == '__main__': unittest.main()
