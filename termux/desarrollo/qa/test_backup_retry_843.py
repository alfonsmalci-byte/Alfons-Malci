"""Isolated acceptance prototype: retry durability of a complete backup.
Trusted existing private root, fixed relative path, expected SHA256 from
validated snapshot (not from the file being rechecked). No production writes.
"""
import errno, hashlib, os, stat, tempfile, unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch


def verify_and_sync(root, parts, expected_sha, expected_size):
    if not parts or any(not p or p in ('.', '..') or '/' in p or '\x00' in p for p in parts):
        raise ValueError('Unsafe relative path')
    if expected_size < 0 or len(expected_sha) != 64:
        raise ValueError('Invalid expected snapshot identity')
    with ExitStack() as stack:
        def opened(path, flags, **kwargs):
            fd = os.open(path, flags, **kwargs)
            stack.callback(os.close, fd)
            return fd
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        dirs = [opened(root, flags)]
        for p in parts[:-1]:
            dirs.append(opened(p, flags, dir_fd=dirs[-1]))
        fd = opened(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dirs[-1])
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size != expected_size:
            raise ValueError('Unexpected backup type or size')
        h = hashlib.sha256()
        left = expected_size
        while left:
            chunk = os.read(fd, min(left, 65536))
            if not chunk:
                raise ValueError('Truncated backup')
            h.update(chunk)
            left -= len(chunk)
        if os.read(fd, 1) or h.hexdigest() != expected_sha:
            raise ValueError('Snapshot identity mismatch')
        # Never turn an uncertain publication into success just because it exists.
        os.fsync(fd)
        for d in reversed(dirs):
            os.fsync(d)
        return True


class RetryTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.parts = ('backups', 'today', 'data.json')
        self.file = self.root.joinpath(*self.parts)
        self.file.parent.mkdir(parents=True)
        self.data = b'{"synthetic":true}'
        self.file.write_bytes(self.data)
        self.digest = hashlib.sha256(self.data).hexdigest()
        self.real_sync = os.fsync
    def run_check(self):
        return verify_and_sync(self.root, self.parts, self.digest, len(self.data))
    def test_existing_backup_revalidated_and_all_ancestors_synced(self):
        events = []
        def trace(fd):
            events.append(os.fstat(fd).st_ino)
            self.real_sync(fd)
        with patch.object(os, 'fsync', side_effect=trace):
            self.assertTrue(self.run_check())
        self.assertEqual(events, [p.stat().st_ino for p in (self.file, self.file.parent, self.file.parent.parent, self.root)])
    def test_sync_failure_then_success_retains_original(self):
        def fail(fd):
            if os.fstat(fd).st_ino == self.file.parent.parent.stat().st_ino:
                raise OSError(errno.EIO, 'synthetic ancestor fault')
            self.real_sync(fd)
        before = self.file.stat().st_ino
        with patch.object(os, 'fsync', side_effect=fail):
            with self.assertRaises(OSError): self.run_check()
        self.assertEqual(self.file.read_bytes(), self.data)
        self.assertTrue(self.run_check())
        self.assertEqual(self.file.stat().st_ino, before)
    def test_wrong_content_same_size_not_accepted(self):
        self.file.write_bytes(b'x' * len(self.data))
        with patch.object(os, 'fsync') as sync:
            with self.assertRaises(ValueError): self.run_check()
            sync.assert_not_called()
        self.assertEqual(self.file.read_bytes(), b'x' * len(self.data))
    def test_symlink_file_not_accepted(self):
        other = self.root / 'other'; other.write_bytes(self.data)
        self.file.unlink(); self.file.symlink_to(other)
        with self.assertRaises(OSError): self.run_check()
        self.assertEqual(other.read_bytes(), self.data)
    def test_symlink_directory_not_accepted(self):
        old = self.file.parent; target = old.with_name('moved'); old.rename(target); old.symlink_to(target)
        with self.assertRaises(OSError): self.run_check()
        self.assertEqual((target / self.file.name).read_bytes(), self.data)
    def test_missing_and_traversal_rejected(self):
        self.file.unlink()
        with self.assertRaises(FileNotFoundError): self.run_check()
        with self.assertRaises(ValueError): verify_and_sync(self.root, ('..', 'data'), self.digest, len(self.data))

if __name__ == '__main__': unittest.main(verbosity=2)
