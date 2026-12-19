"""Prepare a private QA copy of P1 8.0.43 with the existing lock candidate.
No installer, no network, no release/channel changes. The full offline suite
and runit acceptance must run separately on the printed temporary directory.
"""
import argparse
import ast
import base64
from contextlib import closing
import hashlib
import io
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest

SOURCE_SHA = '2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d'
CANDIDATE_SHA = '7d8f07a57337dbcbc388fa8db1debdc789031f9e531a7014a958635843121b2a'
PINS = {
    'telegram_luna.py': ('TELEGRAM', 'b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808', 'db2fe95f3cb51da4b105562736b12389b74a609bcfb5650fad1577d721f4c5dc'),
    'luna_reparacion_segura.py': ('REPAIR', '245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1', 'e2e77d22744005df8ae111952da67fe1fb877385e1ea69cdca74b5b0b064b5ce'),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exact(data, expected, label):
    if digest(data) != expected:
        raise ValueError(f'{label}: SHA256 mismatch')


def read_archive(data, expected, count, size):
    exact(data, expected, 'archive')
    files = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive:
            name = member.name
            if (not member.isfile() or Path(name).name != name or
                    '\\' in name or not name.endswith('.py') or name in files):
                raise ValueError('unsafe or duplicate archive member')
            total += member.size
            if total > size or len(files) >= count:
                raise ValueError('unexpected archive size/count')
            with archive.extractfile(member) as f:
                files[name] = f.read(member.size + 1)
            if len(files[name]) != member.size:
                raise ValueError('truncated archive member')
    if len(files) != count or total != size:
        raise ValueError('archive inventory mismatch')
    return files


def literals(data, expected):
    exact(data, expected, 'existing QA candidate')
    names = {prefix + '_' + kind for prefix in ('ORIGINAL', 'CANDIDATE')
             for kind in ('TELEGRAM', 'REPAIR')}
    values = {}
    for node in ast.parse(data).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in names:
                if target.id in values:
                    raise ValueError('duplicate candidate literal')
                value = ast.literal_eval(node.value)
                if not isinstance(value, str) or not value:
                    raise ValueError('invalid candidate literal')
                values[target.id] = value.encode('utf-8')
    if values.keys() != names:
        raise ValueError('candidate anchors incomplete')
    return values


def patch(files, values, pins=PINS):
    result = dict(files)
    for name, (kind, before, after) in pins.items():
        data = files[name]
        exact(data, before, name)
        anchor = values['ORIGINAL_' + kind]
        if data.count(anchor) != 1:
            raise ValueError(f'{name}: anchor not unique')
        updated = data.replace(anchor, values['CANDIDATE_' + kind], 1)
        exact(updated, after, name + ' patched')
        result[name] = updated
    if {k for k in files if files[k] != result[k]} != pins.keys():
        raise ValueError('unexpected changed file set')
    for name, data in result.items():
        compile(data, name, 'exec')  # syntax only, never execute archive modules
    return result


def prepare(source, candidate):
    # Bound input lengths before reading; only the pinned archive can be staged.
    if source.stat().st_size > 400_000 or candidate.stat().st_size > 20_000:
        raise ValueError('unexpected input size')
    data = base64.b64decode(b''.join(source.read_bytes().split()), validate=True)
    files = read_archive(data, SOURCE_SHA, 112, 900876)
    updated = patch(files, literals(candidate.read_bytes(), CANDIDATE_SHA))
    # New private directory only; never overwrite any existing installation.
    root = Path(tempfile.mkdtemp(prefix='luna-p1-lock-843-qa-'))
    for name, content in updated.items():
        with (root / name).open('xb') as f:
            f.write(content)
        exact((root / name).read_bytes(), digest(content), name + ' staged')
    print('QA_COPY_ONLY', root)
    print('112 Python sources compiled; 2 changed; 110 unchanged.')
    for name in PINS:
        print(name, digest(updated[name]))
    print('Full offline suite, updater verification and installation rehearsal NOT run.')
    return root


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.files = {'telegram_luna.py': b'x=1\n', 'luna_reparacion_segura.py': b'y=1\n', 'test_keep.py': b'z=1\n'}
        self.values = {'ORIGINAL_TELEGRAM': b'x=1', 'CANDIDATE_TELEGRAM': b'x=2',
                       'ORIGINAL_REPAIR': b'y=1', 'CANDIDATE_REPAIR': b'y=2'}
        self.pins = {name: (kind, digest(self.files[name]), digest(self.files[name].replace(self.values['ORIGINAL_'+kind], self.values['CANDIDATE_'+kind])))
                     for name, kind in [('telegram_luna.py', 'TELEGRAM'), ('luna_reparacion_segura.py', 'REPAIR')]}

    def archive(self, entries):
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode='w:gz') as t:
            for name, data, kind in entries:
                info = tarfile.TarInfo(name); info.type = kind; info.size = len(data)
                t.addfile(info, io.BytesIO(data))
        return out.getvalue()

    def test_exact_two_changes(self):
        result = patch(self.files, self.values, self.pins)
        self.assertEqual(result['telegram_luna.py'], b'x=2\n')
        self.assertEqual(result['luna_reparacion_segura.py'], b'y=2\n')
        self.assertEqual(result['test_keep.py'], self.files['test_keep.py'])
        self.assertEqual(self.files['telegram_luna.py'], b'x=1\n')

    def test_reject_modified_input_and_output(self):
        files = dict(self.files, **{'telegram_luna.py': b'x=3\n'})
        with self.assertRaises(ValueError): patch(files, self.values, self.pins)
        values = dict(self.values, CANDIDATE_TELEGRAM=b'x=3')
        with self.assertRaises(ValueError): patch(self.files, values, self.pins)

    def test_reject_duplicate_anchor(self):
        files = dict(self.files, **{'telegram_luna.py': b'x=1\nx=1\n'})
        pins = dict(self.pins); kind, _, after = pins['telegram_luna.py']
        pins['telegram_luna.py'] = (kind, digest(files['telegram_luna.py']), after)
        with self.assertRaisesRegex(ValueError, 'anchor not unique'): patch(files, self.values, pins)

    def test_reject_bad_python(self):
        values = dict(self.values, CANDIDATE_TELEGRAM=b'x=')
        pins = dict(self.pins); kind, before, _ = pins['telegram_luna.py']
        pins['telegram_luna.py'] = (kind, before, digest(b'x=\n'))
        with self.assertRaises(SyntaxError): patch(self.files, values, pins)

    def test_archive_roundtrip_and_digest(self):
        entries = [(k,v,tarfile.REGTYPE) for k,v in self.files.items()]
        data = self.archive(entries)
        self.assertEqual(read_archive(data, digest(data), 3, 12), self.files)
        with self.assertRaises(ValueError): read_archive(data, '0'*64, 3, 12)
        with self.assertRaises(ValueError): read_archive(data, digest(data), 4, 12)

    def test_reject_unsafe_members(self):
        for name, kind in [('../x.py', tarfile.REGTYPE), ('/x.py', tarfile.REGTYPE), ('x.py', tarfile.SYMTYPE), ('x.py', tarfile.LNKTYPE)]:
            with self.subTest(name=name, kind=kind):
                data = self.archive([(name,b'',kind)])
                with self.assertRaises(ValueError): read_archive(data,digest(data),1,0)
        data = self.archive([('x.py',b'',tarfile.REGTYPE)]*2)
        with self.assertRaises(ValueError): read_archive(data,digest(data),2,0)

    def test_candidate_parsed_not_executed(self):
        data = ('\n'.join(k+' = '+repr(v.decode()) for k,v in self.values.items())+'\nraise RuntimeError("never execute")\n').encode()
        self.assertEqual(literals(data,digest(data)), self.values)
        with self.assertRaises(ValueError): literals(data,'0'*64)
        duplicate = data+b'ORIGINAL_TELEGRAM = "x=1"\n'
        with self.assertRaises(ValueError): literals(duplicate,digest(duplicate))


REPAIR_BYTES = b""

class RepairIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        name = "luna_reparacion_segura.py"
        self.module=self.root/name;self.module.write_bytes(REPAIR_BYTES)
        self.ns={};exec(compile(REPAIR_BYTES,name,'exec'),self.ns)
        self.base=self.root/'baseline';self.base.mkdir()
        self.live=self.root/'live';self.live.mkdir()
        self.lock=self.live/'.luna_telegram.lock'
    def test_interprocess_consumer_and_repair_same_inode(self):
        with self.ns['abrir_lock_telegram'](self.lock,crear=True) as f:
            f.write('123');f.flush();ino=self.lock.stat().st_ino
            script='from pathlib import Path; import sys; from luna_reparacion_segura import lock_obsoleto; print(lock_obsoleto(Path(sys.argv[1]),limpiar=True)[0])'
            args=[sys.executable,'-c',script,str(self.lock)]
            self.assertEqual(subprocess.check_output(args,cwd=self.root,timeout=3).strip(),b'False')
            self.assertEqual(self.lock.read_text(),'123')
        self.assertEqual(subprocess.check_output(args,cwd=self.root,timeout=3).strip(),b'True')
        self.assertEqual(self.lock.stat().st_ino,ino);self.assertEqual(self.lock.read_text(),'')
    def test_hardlink_rejected_and_target_kept(self):
        target=self.root/'outside';target.write_text('keep');os.link(target,self.lock)
        self.assertFalse(self.ns['lock_obsoleto'](self.lock,limpiar=True)[0]);self.assertEqual(target.read_text(),'keep')
        with self.assertRaises(OSError):self.ns['abrir_lock_telegram'](self.lock,crear=True)
    def test_invalid_utf8_not_cleared(self):
        self.lock.write_bytes(b'\xff');self.lock.chmod(0o600)
        self.assertFalse(self.ns['lock_obsoleto'](self.lock,limpiar=True)[0]);self.assertEqual(self.lock.read_bytes(),b'\xff')
    def test_sqlite_valid_and_corrupt(self):
        p=self.live/'test.sqlite3'
        with closing(sqlite3.connect(p)) as c:
            c.execute('create table a(x)');c.execute('insert into a values(1)');c.commit()
        self.assertEqual(self.ns['revisar_sqlite'](p)[0],'ok')
        p.write_bytes(b'X'*4096);self.assertEqual(self.ns['revisar_sqlite'](p)[0],'corrupto');self.assertEqual(p.read_bytes(),b'X'*4096)
    def test_restore_failure_preserves_old_and_new(self):
        (self.base/'a.py').write_text('new');(self.base/'b.py').write_text('other');(self.live/'a.py').write_text('old')
        ok,_=self.ns['aplicar_restauracion'](self.live,self.base,['a.py','b.py'],self.root/'backups',lambda:(False,'failed'))
        self.assertFalse(ok);self.assertEqual((self.live/'a.py').read_text(),'old');self.assertFalse((self.live/'b.py').exists())
        self.assertEqual(next((self.root/'backups').glob('*/revertido/b.py')).read_text(),'other')
    def test_successful_restore_keeps_memory(self):
        (self.base/'a.py').write_text('new');(self.live/'a.py').write_text('old');(self.live/'memory.json').write_text('synthetic')
        ok,_=self.ns['aplicar_restauracion'](self.live,self.base,['a.py'],self.root/'backups',lambda:(True,'ok'))
        self.assertTrue(ok);self.assertEqual((self.live/'a.py').read_text(),'new');self.assertEqual((self.live/'memory.json').read_text(),'synthetic')
        self.assertEqual(next((self.root/'backups').glob('*/original/a.py')).read_text(),'old')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--selftest', action='store_true')
    mode.add_argument('--source', type=Path)
    mode.add_argument('--check-repair', type=Path, help='test only the exact patched full repair module')
    parser.add_argument('--candidate', type=Path, default=Path(__file__).with_name('qa_product_lock_843.py'))
    args = parser.parse_args()
    if args.selftest:
        unittest.main(argv=[__file__, 'PreparationTests'], verbosity=2)
    elif args.source:
        prepare(args.source, args.candidate)
    elif args.check_repair:
        REPAIR_BYTES = args.check_repair.read_bytes()
        exact(REPAIR_BYTES, PINS['luna_reparacion_segura.py'][2], 'patched full repair module')
        print('Exact full repair module SHA256 verified; synthetic state, no Telegram.', flush=True)
        unittest.main(argv=[__file__, 'RepairIntegrationTests'], verbosity=2)
