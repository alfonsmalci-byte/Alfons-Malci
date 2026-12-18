"""Offline QA only: complete, paired corpus scoring; no audio or private data.
Caller must independently verify actual PCM hashes and provenance. This module
checks declared hashes, not the audio or inference process itself.
"""
import re
import unittest
from qa_stt_metricas_843 import wer, words


def indexed(rows):
    out = {}
    for row in rows:
        key = row['id']
        if not isinstance(key, str) or not key or key in out:
            raise ValueError('invalid or duplicate clip ID')
        if not re.fullmatch(r'[0-9a-f]{64}', row['pcm_sha256']):
            raise ValueError('invalid PCM digest')
        out[key] = row
    if not out:
        raise ValueError('empty corpus')
    return out


def score(manifest, results):
    expected, actual = indexed(manifest), indexed(results)
    if expected.keys() != actual.keys():
        raise ValueError('missing or unexpected clips')
    if len({r['pcm_sha256'] for r in expected.values()}) != len(expected):
        raise ValueError('duplicate PCM in manifest')
    summary = {}
    for key, ref in expected.items():
        run = actual[key]
        if ref['pcm_sha256'] != run['pcm_sha256']:
            raise ValueError('different PCM')
        if run['status'] != 'ok' or not isinstance(run['text'], str):
            raise ValueError('incomplete inference; no aggregate allowed')
        lang = ref['language']
        if not isinstance(lang, str) or not lang:
            raise ValueError('missing language')
        bucket = summary.setdefault(lang, dict(errors=0, legacy_errors=0,
            reference_words=0, legacy_words=0, speech_clips=0,
            negative_clips=0, false_activations=0))
        if ref['kind'] == 'negative' and ref['reference'] == '':
            bucket['negative_clips'] += 1
            bucket['false_activations'] += bool(run['text'].strip())
        elif ref['kind'] == 'speech' and words(ref['reference']):
            e, n = wer(ref['reference'], run['text'])
            le, ln = wer(ref['reference'], run['text'], strict=False)
            bucket['errors'] += e
            bucket['reference_words'] += n
            bucket['legacy_errors'] += le
            bucket['legacy_words'] += ln
            bucket['speech_clips'] += 1
        else:
            raise ValueError('invalid kind/reference')
    for bucket in summary.values():
        for metric, numerator, denominator in (
                ('wer', 'errors', 'reference_words'),
                ('legacy_wer', 'legacy_errors', 'legacy_words')):
            bucket[metric] = (bucket[numerator] / bucket[denominator]
                              if bucket[denominator] else None)
    return summary


class CorpusQA(unittest.TestCase):
    def setUp(self):
        self.m = [dict(id='a', pcm_sha256='a'*64, language='es',
                       kind='speech', reference='sí'),
                  dict(id='b', pcm_sha256='b'*64, language='es',
                       kind='speech', reference='uno dos tres cuatro cinco seis siete ocho nueve'),
                  dict(id='c', pcm_sha256='c'*64, language='sq',
                       kind='negative', reference='')]
        self.r = [dict(id=m['id'], pcm_sha256=m['pcm_sha256'], status='ok', text=t)
                  for m, t in zip(self.m, ['si', self.m[1]['reference'], '...'])]

    def test_weighted_not_mean(self):
        s = score(self.m, self.r)['es']
        self.assertEqual((s['errors'], s['reference_words'], s['wer']), (1, 10, .1))
        self.assertEqual(s['legacy_wer'], 0)

    def test_negative_separate(self):
        s = score(self.m, self.r)['sq']
        self.assertEqual((s['negative_clips'], s['false_activations'], s['wer']), (1, 1, None))
        self.r[2]['text'] = '  '
        self.assertEqual(score(self.m, self.r)['sq']['false_activations'], 0)

    def test_empty_speech_is_deletion(self):
        self.r[0]['text'] = ''
        self.assertEqual(score(self.m, self.r)['es']['errors'], 1)

    def test_missing(self):
        with self.assertRaises(ValueError): score(self.m, self.r[:-1])

    def test_duplicate(self):
        with self.assertRaises(ValueError): score(self.m, self.r+[self.r[0]])

    def test_extra(self):
        with self.assertRaises(ValueError): score(self.m, self.r+[dict(self.r[0], id='d')])

    def test_wrong_pcm(self):
        self.r[0]['pcm_sha256'] = 'd'*64
        with self.assertRaises(ValueError): score(self.m, self.r)

    def test_failed_inference(self):
        self.r[0]['status'] = 'timeout'
        with self.assertRaises(ValueError): score(self.m, self.r)

    def test_duplicate_audio(self):
        self.m[1]['pcm_sha256'] = self.m[0]['pcm_sha256']
        self.r[1]['pcm_sha256'] = self.m[0]['pcm_sha256']
        with self.assertRaises(ValueError): score(self.m, self.r)

    def test_negative_with_reference(self):
        self.m[2]['reference'] = 'hola'
        with self.assertRaises(ValueError): score(self.m, self.r)

    def test_order_independent(self):
        self.assertEqual(score(self.m, self.r), score(self.m, self.r[::-1]))

    def test_empty_corpus(self):
        with self.assertRaises(ValueError): score([], [])


if __name__ == '__main__':
    unittest.main()
