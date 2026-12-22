"""Inert P1 regression: public_link from fixed 8.0.44 candidate 9cbfbcc.
No network, no Telegram, no production data. Proposed limits are QA only.
"""
import unittest
from urllib.parse import urlsplit

ORIGINAL = '''def public_link(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.hostname == "remotive.com" and not u.username and not u.password and u.port in (None, 443) and u.path.startswith("/remote-jobs/")
    except (ValueError, TypeError):
        return False
'''

# Reject malformed/untrusted display URLs before Python's parser normalizes
# them. ASCII visible URLs and 2048 characters are conservative QA limits.
GUARD = '''    if type(value) is not str or not 1 <= len(value) <= 2048:
        return False
    if any(not 33 <= ord(c) <= 126 or c == chr(92) for c in value):
        return False
'''

def candidate(source):
    anchor = 'def public_link(value):\n'
    if source.count(anchor) != 1:
        raise ValueError('Unexpected source; review before integration')
    return source.replace(anchor, anchor + GUARD, 1)


def load(source):
    ns = {'urlsplit': urlsplit}
    exec(compile(source, '<isolated public_link>', 'exec'), ns)
    return ns['public_link']


class LinkQA(unittest.TestCase):
    def setUp(self):
        self.old = load(ORIGINAL)
        self.new = load(candidate(ORIGINAL))
        self.url = 'https://remotive.com/remote-jobs/software-dev/test-123'

    def test_reproduce_bad_metadata_type(self):
        for value in (123, True):
            with self.assertRaises(AttributeError):
                self.old(value)

    def test_reproduce_parser_normalization(self):
        for value in ('\n' + self.url, self.url + '\nnotice: synthetic', self.url.replace('remotive', 'remo\ttive')):
            self.assertTrue(self.old(value))
            self.assertFalse(self.new(value))

    def test_candidate_accepts_normal_links(self):
        for value in (self.url, self.url + '?ref=test', self.url.replace('remotive.com', 'remotive.com:443'), self.url + '-caf%C3%A9'):
            self.assertTrue(self.new(value))

    def test_candidate_keeps_original_origin_checks(self):
        for value in (self.url.replace('https:', 'http:'), self.url.replace('remotive.com', 'example.invalid'), self.url.replace('remotive.com', 'remotive.com.example.invalid'), self.url.replace('remotive.com', 'user@remotive.com'), self.url.replace('remotive.com', 'remotive.com:444'), 'https://remotive.com/other'):
            self.assertFalse(self.new(value))

    def test_candidate_rejects_malformed_types(self):
        for value in (None, False, 123, [], {}, [self.url], {'url': self.url}, self.url.encode(), ''):
            self.assertFalse(self.new(value))

    def test_candidate_rejects_ambiguous_raw_text(self):
        for tail in ('\r', '\t', ' ', '\x00', '\x7f', '\u202e', '\u200b', chr(92), 'é'):
            self.assertFalse(self.new(self.url + tail))

    def test_candidate_length_bound(self):
        self.assertTrue(self.new(self.url + 'x' * (2048 - len(self.url))))
        self.assertFalse(self.new(self.url + 'x' * (2049 - len(self.url))))

    def test_candidate_mixed_batch_does_not_abort(self):
        rows = [self.url, {'url': self.url}, self.url + '\nnotice', 15, self.url + '-2']
        with self.assertRaises(AttributeError):
            [value for value in rows if self.old(value)]
        self.assertEqual([value for value in rows if self.new(value)], [self.url, self.url + '-2'])


if __name__ == '__main__':
    unittest.main()
