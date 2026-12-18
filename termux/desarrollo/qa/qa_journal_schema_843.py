"""Offline QA only: strict validation of the synthetic repair journal.
No production paths, writes, service calls or network access.
"""
import json
import re
import unittest
import uuid

NAMES = ('a.py', 'b.py')
PHASES = ('pending', 'committed', 'rolled_back')


def legacy_parse(data):
    # Exact validation logic of Transaction.read, excluding file I/O.
    j = json.loads(data)
    if j.get('phase') not in PHASES or set(j['files']) != set(NAMES):
        raise ValueError('invalid journal')
    if uuid.UUID(j['id']).hex != j['id']:
        raise ValueError('invalid transaction id')
    return j


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate key')
        out[key] = value
    return out


def shape(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError('invalid fields')


def parse(data):
    if not isinstance(data, bytes) or len(data) > 16384:
        raise ValueError('invalid journal size/type')
    j = json.loads(data.decode('utf-8'), object_pairs_hook=unique)
    shape(j, ('id', 'phase', 'files'))
    if type(j['id']) is not str or not re.fullmatch('[0-9a-f]{32}', j['id']):
        raise ValueError('invalid transaction id')
    if j['phase'] not in PHASES:
        raise ValueError('invalid phase')
    shape(j['files'], NAMES)
    for name in NAMES:
        sides = j['files'][name]
        shape(sides, ('old', 'new'))
        for rec in sides.values():
            shape(rec, ('sha', 'mode'))
            if type(rec['sha']) is not str or not re.fullmatch('[0-9a-f]{64}', rec['sha']):
                raise ValueError('invalid digest')
            if type(rec['mode']) is not int or not 0 <= rec['mode'] <= 0o777:
                raise ValueError('invalid permissions')
    return j


def example():
    return {'id': 'a'*32, 'phase': 'pending', 'files': {
        n: {s: {'sha': 'b'*64, 'mode': 0o600} for s in ('old', 'new')}
        for n in NAMES}}


class QA(unittest.TestCase):
    def test_valid_phases(self):
        for phase in PHASES:
            j = example()
            j['phase'] = phase
            self.assertEqual(parse(json.dumps(j).encode()), j)

    def test_legacy_accepts_duplicate_phase(self):
        raw = json.dumps(example()).replace('"phase": "pending"', '"phase": "pending", "phase": "committed"').encode()
        self.assertEqual(legacy_parse(raw)['phase'], 'committed')
        with self.assertRaises(ValueError):
            parse(raw)

    def test_invalid_records(self):
        for field, value in [('sha', 'bad'), ('sha', 7), ('mode', True), ('mode', -1), ('mode', 0o4755), ('mode', '0600')]:
            with self.subTest(field=field, value=value):
                j = example()
                j['files']['b.py']['old'][field] = value
                raw = json.dumps(j).encode()
                self.assertEqual(legacy_parse(raw), j)
                with self.assertRaises(ValueError):
                    parse(raw)

    def test_missing_and_extra(self):
        j = example()
        del j['files']['b.py']['new']
        with self.assertRaises(ValueError):
            parse(json.dumps(j).encode())
        j = example()
        j['files']['a.py']['old']['extra'] = 1
        with self.assertRaises(ValueError):
            parse(json.dumps(j).encode())

    def test_truncated_oversize_and_nonobject(self):
        for raw in (b'{', b' '*16385, b'[]', b'null', b'\xff'):
            with self.subTest(raw=raw[:12]):
                with self.assertRaises(ValueError):
                    parse(raw)

    def test_duplicate_nested_digest(self):
        raw = json.dumps(example()).replace('"sha":', '"sha": "bad", "sha":', 1).encode()
        self.assertEqual(legacy_parse(raw), example())
        with self.assertRaises(ValueError):
            parse(raw)


if __name__ == '__main__':
    unittest.main(verbosity=2)
