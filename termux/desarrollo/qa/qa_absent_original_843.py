"""P1 QA: extend the existing bound disk transaction to an initially absent file.

Stages exact prior fixtures in a temporary directory, never modifies production
or the previous QA blobs. Absence is explicit old-side metadata, not an empty
file or permission failure. Rollback moves introduced bytes into the operation
archive instead of deleting them. Cooperative gate/lock assumed.
"""
import hashlib
import pathlib
import subprocess
import sys
import tempfile

FIXED = {
    "qa_repair_journal_843.py": "9d204dd969128a1e9d2111a68b699ec90ca8ab3d",
    "qa_journal_schema_843.py": "dbf52f83f59dac48e0f54508493bcafc164eeb4b",
    "qa_journal_integrated_843.py": "861b745ee5641b52cdf9e47f07438eef6f824f45",
    "qa_operation_binding_843.py": "19f4cb2debcb51a2a9ba4e6369c51e18b86e888f",
    "qa_service_gate_843.py": "a08ae61eb796658adbbc6d5a5136ad5cec9f530e",
    "qa_bound_disk_843.py": "ab0fb7b08a912be76cdbbfcce4283a6688038f31",
}
HERE = pathlib.Path(__file__).resolve().parent


def change(folder, name, old, new):
    p = folder / name
    s = p.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise ValueError("unexpected source: " + name + " " + repr(old[:80]))
    s = s.replace(old, new, 1)
    compile(s, name, "exec")
    p.write_text(s, encoding="utf-8")


def prepare(folder):
    for name, blob in FIXED.items():
        raw = (HERE / name).read_bytes()
        if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != blob:
            raise ValueError("fixture blob changed: " + name)
        (folder / name).write_bytes(raw)
    change(folder, "qa_journal_schema_843.py",
           "for rec in sides.values():\n            shape(rec, ('sha', 'mode'))",
           "for side, rec in sides.items():\n"
           "            if side == 'old' and type(rec) is dict and set(rec) == {'absent'} and rec['absent'] is True:\n"
           "                continue\n"
           "            shape(rec, ('sha', 'mode'))")
    change(folder, "qa_operation_binding_843.py",
           "for value in records.values():\n        if (type(value)",
           "for value in records.values():\n"
           "        if type(value) is dict and set(value) == {'absent'} and value['absent'] is True:\n"
           "            continue\n"
           "        if (type(value)")
    change(folder, "qa_repair_journal_843.py",
           "atomic(self.live / n, *old[n])\n                hook('rollback-' + str(i))",
           "self.restore_old(j, n, old[n])\n                hook('rollback-' + str(i))")
    change(folder, "qa_repair_journal_843.py",
           "    def recover_locked(self, hook=lambda _: None):",
           "    def restore_old(self, j, name, payload):\n"
           "        atomic(self.live / name, *payload)\n\n"
           "    def recover_locked(self, hook=lambda _: None):")
    change(folder, "qa_bound_disk_843.py", '''def measure(folder):
    out = {}
    for name in journal.NAMES:
        data, mode = journal.regular(folder / name)
        out[name] = dict(sha=journal.digest(data), mode=mode)
    return out''', '''def measure_one(path, allow_absent=True):
    try:
        path.lstat()
    except FileNotFoundError:
        # The parent must still exist as a real directory.
        if not allow_absent or not stat.S_ISDIR(path.parent.lstat().st_mode):
            raise
        return {'absent': True}
    data, mode = journal.regular(path)
    return dict(sha=journal.digest(data), mode=mode)


def measure(folder, allow_absent=True):
    return {name: measure_one(folder / name, allow_absent)
            for name in journal.NAMES}''')
    change(folder, "qa_bound_disk_843.py",
           "manifest(measure(self.base)) != new:",
           "manifest(measure(self.base, False)) != new:")
    change(folder, "qa_bound_disk_843.py", '''                    data, mode = journal.regular(source / name)
                    journal.atomic(target / name, data, mode)
                    j['files'][name][side] = dict(sha=journal.digest(data), mode=mode)''', '''                    rec = measure_one(source / name, side == 'old')
                    if rec != {'absent': True}:
                        data, mode = journal.regular(source / name)
                        journal.atomic(target / name, data, mode)
                        if rec != dict(sha=journal.digest(data), mode=mode):
                            raise Blocked('snapshot changed during read')
                    j['files'][name][side] = rec''')
    change(folder, "qa_bound_disk_843.py", "    def resume(self, requested):", '''    def archive(self, j, side):
        folder = self.store / j['id'] / side
        if not stat.S_ISDIR(folder.lstat().st_mode) or not stat.S_ISDIR(folder.parent.lstat().st_mode):
            raise ValueError('invalid snapshot path')
        out = {}
        for n in journal.NAMES:
            rec = j['files'][n][side]
            if rec == {'absent': True}:
                if side != 'old' or measure_one(folder / n) != rec:
                    raise ValueError('snapshot not verified: ' + n)
                out[n] = None
            else:
                data, mode = journal.regular(folder / n)
                if rec != dict(sha=journal.digest(data), mode=mode):
                    raise ValueError('snapshot not verified: ' + n)
                out[n] = (data, mode)
        return out

    def matches(self, n, rec):
        return measure_one(self.live / n) == rec

    def restore_old(self, j, name, payload):
        if payload is not None:
            return super().restore_old(j, name, payload)
        # Existing operation, same filesystem, cooperative exclusive gate.
        # Never unlink a newly introduced file. Move it out of the live tree
        # and retain the independent verified new snapshot as well.
        new = j['files'][name]['new']
        if not self.matches(name, new):
            raise Blocked('introduced file changed')
        self.archive(j, 'new')
        folder = self.store / j['id'] / 'rolled_back_new'
        try:
            folder.mkdir(mode=0o700)
            journal.syncdir(folder.parent)
        except FileExistsError:
            if not stat.S_ISDIR(folder.lstat().st_mode):
                raise Blocked('unsafe rollback archive')
        dest = folder / name
        if os.path.lexists(dest):
            raise Blocked('rollback archive occupied')
        os.rename(self.live / name, dest)
        journal.syncdir(folder)
        journal.syncdir(self.live)
        if measure_one(dest, False) != new:
            raise Blocked('moved file not verified')

    def validate_live(self, j):
        super().validate_live(j)
        # Verify the full new snapshot before ANY rollback write when absence
        # is involved, including when a later path needs to be moved.
        if any(j['files'][n]['old'] == {'absent': True} for n in journal.NAMES):
            self.archive(j, 'new')
        folder = self.store / j['id'] / 'rolled_back_new'
        if os.path.lexists(folder):
            if not stat.S_ISDIR(folder.lstat().st_mode):
                raise Blocked('unsafe rollback archive')
            for n in journal.NAMES:
                dest = folder / n
                if os.path.lexists(dest):
                    if (j['files'][n]['old'] != {'absent': True}
                            or measure_one(dest, False) != j['files'][n]['new']
                            or not self.matches(n, {'absent': True})):
                        raise Blocked('ambiguous rollback archive')
            # Covers reentry after a process died following a rename.
            journal.syncdir(folder)
            journal.syncdir(self.live)

    def resume(self, requested):''')
    change(folder, "qa_bound_disk_843.py", "    def test_failed_verifier_not_success(self):", '''    def missing_original(self):
        # Synthetic fixture only: create the initial absent condition.
        (self.tx.live / 'a.py').rename(self.root / 'initial-a')
        return manifest(measure(self.tx.live)), manifest(measure(self.tx.base))

    def test_absence_rollback_preserves_introduced_bytes(self):
        old, new = self.missing_original()
        self.crash('replace-0')
        self.assertEqual(self.tx.read()['files']['a.py']['old'], {'absent': True})
        self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        self.assertFalse((self.tx.live / 'a.py').exists())
        self.assertEqual((self.tx.store / ('a'*32) / 'rolled_back_new' / 'a.py').read_bytes(), journal.NEW[0])
        self.assertEqual((self.tx.live / 'b.py').read_bytes(), journal.OLD[1])
        self.assertEqual(manifest(measure(self.tx.live)), old)
        self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        self.assertEqual((self.tx.live / journal.CURSOR).read_bytes(), b'125\\n')

    def test_absent_original_commits_and_admits(self):
        old, new = self.missing_original()
        self.setup_gate()
        self.assertEqual(self.tx.start('a'*32, old, new, lambda: True), 'restart_required')
        with self.tx.service_lease('a'*32, new):
            self.assertEqual(self.state(), journal.NEW)
        self.assertEqual(self.tx.resume('a'*32), 'restart_required')

    def test_missing_new_is_not_an_authorized_repair(self):
        old, new = self.missing_original()
        (self.tx.base / 'a.py').rename(self.root / 'initial-new-a')
        with self.assertRaises(FileNotFoundError):
            self.tx.start('a'*32, old, new, lambda: True)
        self.assertFalse(self.tx.intent_path().exists())

    def test_dangling_symlink_is_not_absence(self):
        old, new = self.missing_original()
        (self.tx.live / 'a.py').symlink_to(self.root / 'missing')
        with self.assertRaises(OSError):
            self.tx.start('a'*32, old, new, lambda: True)
        self.assertFalse(self.tx.intent_path().exists())

    def test_occupied_archive_blocks_without_overwriting(self):
        old, new = self.missing_original()
        self.crash('replace-0')
        folder = self.tx.store / ('a'*32) / 'rolled_back_new'
        folder.mkdir()
        (folder / 'a.py').write_bytes(b'keep')
        with self.assertRaises(Blocked):
            self.tx.resume('a'*32)
        self.assertEqual((folder / 'a.py').read_bytes(), b'keep')
        self.assertEqual((self.tx.live / 'a.py').read_bytes(), journal.NEW[0])
        self.assertEqual(self.tx.read()['phase'], 'pending')

    def test_restart_after_move_before_terminal_journal(self):
        old, new = self.missing_original()
        self.crash('replace-0')
        # Execute actual restore primitive, then emulate abrupt stop before
        # terminal journal write. Separate SIGKILL case remains to be added.
        j = self.tx.read()
        with self.tx.lock():
            self.tx.restore_old(j, 'a.py', None)
        self.assertEqual(self.tx.read()['phase'], 'pending')
        self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        self.assertEqual(manifest(measure(self.tx.live)), old)
        self.assertEqual((self.tx.store / ('a'*32) / 'rolled_back_new' / 'a.py').read_bytes(), journal.NEW[0])

    def test_corrupt_new_snapshot_blocks_before_first_rollback_write(self):
        (self.tx.live / 'b.py').rename(self.root / 'initial-b')
        self.crash('replace-1')
        (self.tx.store / ('a'*32) / 'new' / 'b.py').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'snapshot not verified'):
            self.tx.resume('a'*32)
        self.assertEqual(self.state(), journal.NEW)
        self.assertEqual(self.tx.read()['phase'], 'pending')

    def test_sigkill_after_rollback_move_before_terminal_journal(self):
        old, new = self.missing_original()
        self.setup_gate()
        self.crash('replace-0')
        child = (
            "import os, signal, sys; "
            "from qa_bound_disk_843 import BoundDisk; "
            "from qa_service_gate_843 import lease; "
            "tx=BoundDisk(sys.argv[1]); "
            "gate=lease(tx.root, repair=True); gate.__enter__(); "
            "tx.recover(lambda p: os.kill(os.getpid(),signal.SIGKILL) if p=='rollback-0' else None)"
        )
        p = subprocess.run([sys.executable, '-c', child, str(self.root)],
                           cwd=Path(__file__).parent, timeout=10)
        self.assertEqual(p.returncode, -signal.SIGKILL)
        self.assertEqual(self.tx.read()['phase'], 'pending')
        self.assertFalse((self.tx.live / 'a.py').exists())
        with self.assertRaises(Blocked):
            with self.tx.service_lease('a'*32, old, side='old'):
                self.fail('pending journal admitted')
        with lease(self.root, repair=True):
            self.assertEqual(self.tx.resume('a'*32), 'rolled_back_blocked')
        with self.tx.service_lease('a'*32, old, side='old'):
            self.assertEqual(manifest(measure(self.tx.live)), old)
            self.assertEqual((self.tx.live / journal.CURSOR).read_bytes(), b'125\\n')
        self.assertEqual((self.tx.store / ('a'*32) / 'rolled_back_new' / 'a.py').read_bytes(), journal.NEW[0])

    def test_absence_schema_strict_old_side_only(self):
        from qa_journal_schema_843 import example, parse
        for side, rec, accepted in (
            ('old', {'absent': True}, True),
            ('new', {'absent': True}, False),
            ('old', {'absent': 1}, False),
            ('old', {'absent': False}, False),
            ('old', {'absent': True, 'mode': 0}, False),
        ):
            with self.subTest(side=side, rec=rec):
                j = example()
                j['files']['a.py'][side] = rec
                raw = json.dumps(j).encode()
                if accepted:
                    self.assertEqual(parse(raw), j)
                else:
                    with self.assertRaises(ValueError):
                        parse(raw)

    def test_failed_verifier_not_success(self):''')


def main():
    with tempfile.TemporaryDirectory(prefix="luna-absent-qa-") as tmp:
        folder = pathlib.Path(tmp)
        prepare(folder)
        for name in ("qa_journal_integrated_843.py", "qa_operation_binding_843.py",
                     "qa_bound_disk_843.py"):
            subprocess.run([sys.executable, "-W", "error::ResourceWarning",
                            str(folder / name)], cwd=folder, check=True, timeout=100)
        print("QA_ABSENT_ORIGINAL_PASS", flush=True)


if __name__ == "__main__":
    main()
