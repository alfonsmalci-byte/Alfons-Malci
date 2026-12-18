"""QA only: accent-sensitive WER alongside legacy accent-folded WER."""
import re
import unicodedata
import unittest


def words(text, *, strict=True):
    text = unicodedata.normalize('NFC', text.casefold())
    if not strict:
        text = ''.join(c for c in unicodedata.normalize('NFKD', text)
                       if not unicodedata.combining(c))
    return re.findall(r'[^\W_]+', text)


def wer(reference, hypothesis, *, strict=True):
    a, b = words(reference, strict=strict), words(hypothesis, strict=strict)
    if not a:
        raise ValueError('empty reference: assess false activations separately')
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(new[-1]+1, row[j]+1, row[j-1]+(x != y)))
        row = new
    return row[-1], len(a)


class MetricsQA(unittest.TestCase):
    def test_spanish_negation(self):
        self.assertEqual(wer('Sí', 'si'), (1, 1))
        self.assertEqual(wer('Sí', 'si', strict=False), (0, 1))

    def test_albanian(self):
        self.assertEqual(wer('shtëpia', 'shtepia'), (1, 1))

    def test_romanian(self):
        self.assertEqual(wer('fată', 'fata'), (1, 1))

    def test_italian(self):
        self.assertEqual(wer('è', 'e'), (1, 1))

    def test_canonical_unicode(self):
        self.assertEqual(wer('sí', 'SI\u0301!'), (0, 1))

    def test_insertions_above_one(self):
        self.assertEqual(wer('a', 'b c d'), (3, 1))

    def test_missing_transcript(self):
        self.assertEqual(wer('hola mundo', ''), (2, 2))

    def test_empty_reference(self):
        with self.assertRaises(ValueError):
            wer('', 'hola')


if __name__ == '__main__':
    unittest.main()
