"""QA only: conservative transcription check for manually marked critical text.

This is not a semantic parser or a production action gate. A match means only
that the reference and hypothesis have the same visible text after NFC and
outer-space trimming. Ambiguity must be annotated independently by a reviewer.
"""
import unicodedata
import unittest
from qa_stt_metricas_843 import wer


def critical_text(reference, hypothesis, *, reference_unambiguous):
    if type(reference_unambiguous) is not bool:
        raise ValueError('explicit independent ambiguity annotation required')
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise TypeError('expected text')
    a, b = (unicodedata.normalize('NFC', s).strip(' ') for s in (reference, hypothesis))
    if not a:
        raise ValueError('empty reference: assess false activations separately')
    if not reference_unambiguous or not b:
        return 'REVIEW'
    if any(unicodedata.category(c).startswith('C') for s in (a, b) for c in s):
        return 'REVIEW'
    return 'EXACT' if a == b else 'REVIEW'


class CriticalQA(unittest.TestCase):
    def check_wer_blind_spot(self, a, b):
        errors, _ = wer(a, b)
        self.assertEqual(errors, 0)
        self.assertEqual(critical_text(a, b, reference_unambiguous=True), 'REVIEW')

    def test_currency(self):
        self.check_wer_blind_spot('80 €', '80 $')

    def test_separator(self):
        self.check_wer_blind_spot('1.200 euros', '1,200 euros')

    def test_negation_scope(self):
        self.check_wer_blind_spot('Mañana, no hoy', 'Mañana no, hoy')

    def test_sign(self):
        self.check_wer_blind_spot('-5 °C', '5 °C')

    def test_unit_case(self):
        self.check_wer_blind_spot('5 mW', '5 MW')

    def test_exact_unicode(self):
        self.assertEqual(critical_text('  sí, 80 €', 'si\u0301, 80 € ',
                                       reference_unambiguous=True), 'EXACT')

    def test_reference_ambiguity_even_if_identical(self):
        self.assertEqual(critical_text('1,200', '1,200',
                                       reference_unambiguous=False), 'REVIEW')

    def test_empty_hypothesis(self):
        self.assertEqual(critical_text('80 €', '', reference_unambiguous=True), 'REVIEW')

    def test_empty_reference(self):
        with self.assertRaises(ValueError):
            critical_text(' ', '80 €', reference_unambiguous=True)

    def test_no_implicit_annotation(self):
        with self.assertRaises(ValueError):
            critical_text('80 €', '80 €', reference_unambiguous=None)

    def test_invisible_character(self):
        self.assertEqual(critical_text('80 €\u202e', '80 €\u202e',
                                       reference_unambiguous=True), 'REVIEW')

    def test_conservative_false_negative(self):
        # A harmless punctuation change still requires review, not semantic rejection.
        self.assertEqual(critical_text('80 €.', '80 €', reference_unambiguous=True), 'REVIEW')


if __name__ == '__main__':
    unittest.main()
