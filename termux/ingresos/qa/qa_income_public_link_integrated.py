"""Independent offline QA for Remotive links; no production modification."""
import ast, pathlib, re, sqlite3, sys, unittest
from urllib.parse import urlsplit

def original(value):
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.hostname == "remotive.com" and not u.username and not u.password and u.port in (None, 443) and u.path.startswith("/remote-jobs/")
    except (ValueError, TypeError):
        return False

def previous_joint(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 2048 or any(ord(c) < 33 or ord(c) > 126 or c == chr(92) for c in value):
        return False
    try:
        u = urlsplit(value)
        return u.scheme == "https" and u.hostname == "remotive.com" and not u.username and not u.password and u.port in (None, 443) and u.path.startswith("/remote-jobs/")
    except (ValueError, TypeError):
        return False

def candidate(value):
    # Conservative direct-link policy. Reject raw whitespace/control/Unicode; never normalize untrusted input.
    if type(value) is not str or len(value) > 2048 or not re.fullmatch(r"[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+", value):
        return False
    if re.search(r"%(?![0-9A-Fa-f]{2})", value):
        return False
    try:
        u = urlsplit(value)
        return (u.scheme == 'https' and u.netloc.lower() in ('remotive.com','remotive.com:443')
                and u.path.startswith('/remote-jobs/') and bool(u.path[len('/remote-jobs/'):])
                and not any(s in ('.','..') for s in u.path.split('/'))
                and not re.search(r'%(?:2e|2f|5c|25|0[0-9a-f]|1[0-9a-f]|7f)',u.path,re.I))
    except (ValueError, TypeError):
        return False

BASE='https://remotive.com/remote-jobs/writing/test-1'
class LinkQA(unittest.TestCase):
    def test_original_normalizes_raw_control(self):
        for v in (BASE+'\n', BASE+'\t', '\x01'+BASE, BASE+'\nhttps://example.invalid'):
            self.assertTrue(original(v)); self.assertFalse(candidate(v))
    def test_original_allows_surrogate_and_breaks_storage(self):
        v=BASE+'\ud800'; self.assertTrue(original(v)); self.assertFalse(candidate(v))
        with sqlite3.connect(':memory:') as db:
            db.execute('create table jobs(url text)')
            with self.assertRaises(UnicodeEncodeError):
                with db: db.executemany('insert into jobs values(?)',[(BASE,),(v,)])
            self.assertEqual(db.execute('select count(*) from jobs').fetchone()[0],0)
            with db: db.executemany('insert into jobs values(?)',[(x,) for x in (BASE,v) if candidate(x)])
            self.assertEqual(db.execute('select url from jobs').fetchall(),[(BASE,)])
    def test_previous_joint_guard(self):
        for v in (BASE+'\n', BASE+'\t', BASE+'\ud800'):
            self.assertFalse(previous_joint(v))
        self.assertTrue(previous_joint(BASE.replace('remotive.com','@remotive.com')))
        self.assertTrue(previous_joint(BASE+'/../other'))

    def test_original_accepts_empty_userinfo(self):
        v=BASE.replace('remotive.com','@remotive.com'); self.assertTrue(original(v)); self.assertFalse(candidate(v))
    def test_reject_ambiguous_path(self):
        for v in (BASE+'/../other',BASE+'/%2E%2e',BASE+'/%2f',BASE+'/%zz',BASE+'\\other',BASE+'\u202e',BASE+' '+BASE):
            self.assertFalse(candidate(v))
    def test_valid_urls(self):
        for v in (BASE,BASE+'?source=foo&campaign=2',BASE+'#description',BASE.replace('remotive.com','REMOTIVE.COM:443'),BASE+'-%C3%A9'):
            self.assertTrue(original(v));self.assertTrue(candidate(v))
    def test_reject_untrusted_hosts_and_types(self):
        for v in (None,1,{},b'abc',BASE.replace('remotive.com','remotive.com.example.invalid'),BASE.replace('https:','http:'),BASE.replace('remotive.com','remotive.com:444'),BASE+'x'*2048):
            self.assertFalse(candidate(v))

if __name__=='__main__':
    if len(sys.argv)==2:
        # AST identity against the installed lab module, without importing it.
        node=next(n for n in ast.parse(pathlib.Path(sys.argv.pop(1)).read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='public_link')
        node.name='candidate'
        reference=next(n for n in ast.parse(pathlib.Path(__file__).read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='candidate')
        assert ast.dump(node)==ast.dump(reference), 'Unexpected installed hardened public_link source'
    unittest.main(verbosity=2)
