"""Isolated QA only; no Luna installation or actual user files are used.
Original functions from donor 55b0e144, with ctypes import correction from
CI ff99b8df. Candidate wrapper is not a distributable update.
"""
import errno, os, stat, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

def _renombrar_exclusivo(tmp,destino):
    # Linux/Android: publicar el temporal completo sin sustituir el destino.
    # Si el kernel/libc no admite RENAME_NOREPLACE, fallar cerrado; no usar
    # os.replace ni una comprobación exists() seguida de rename().
    import errno
    try:
        import ctypes
        rename=ctypes.CDLL(None,use_errno=True).renameat2
    except (AttributeError,ImportError,OSError) as exc:
        raise OSError(errno.ENOTSUP,'Publicación exclusiva no disponible') from exc
    rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    rename.restype=ctypes.c_int
    if rename(-100,os.fsencode(tmp),-100,os.fsencode(destino),1)==0:return True
    codigo=ctypes.get_errno()
    if codigo==errno.EEXIST:return False
    raise OSError(codigo,os.strerror(codigo))

def _enlazar(tmp,destino):
    import errno
    os.chmod(tmp,0o600)
    with open(tmp,'rb') as f:os.fsync(f.fileno())
    # No sustituir una copia existente, incluso si otra tarea concurre.
    enlace=getattr(os,'link',None)
    if enlace is not None:
        try:enlace(tmp,destino);return True
        except FileExistsError:return False
        except OSError as exc:
            if exc.errno not in (errno.ENOSYS,errno.ENOTSUP,errno.EPERM,errno.EACCES):raise
    return _renombrar_exclusivo(tmp,destino)

class DurabilityUnconfirmed(OSError):
    """Complete visible backup may exist, but directory sync failed."""

def candidate(tmp,destino):
    # Scope: parent already exists, trusted private directory, same-filesystem staging.
    # Caller must surface DurabilityUnconfirmed; do not delete the visible backup.
    if tmp.parent != destino.parent:
        raise ValueError('Staging must share the destination directory')
    fd=os.open(destino.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        if not _enlazar(tmp,destino):return False
        try:os.fsync(fd)
        except OSError as exc:
            raise DurabilityUnconfirmed(exc.errno,'Published, directory sync unconfirmed') from exc
        return True
    finally:os.close(fd)

class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name);self.tmp=self.root/'tmp';self.dst=self.root/'backup'
        self.tmp.write_bytes(b'complete synthetic backup')
        self.events=[];self.real_fsync=os.fsync
    def trace(self,fd):
        isdir=stat.S_ISDIR(os.fstat(fd).st_mode)
        self.events.append(('directory' if isdir else 'file',self.dst.exists()))
        return self.real_fsync(fd)
    def test_existing_defect_native_link(self):
        with patch.object(os,'fsync',side_effect=self.trace):self.assertTrue(_enlazar(self.tmp,self.dst))
        self.assertEqual(self.events,[('file',False)])
    def test_existing_defect_native_rename(self):
        with patch.object(os,'link',None),patch.object(os,'fsync',side_effect=self.trace):self.assertTrue(_enlazar(self.tmp,self.dst))
        self.assertEqual(self.events,[('file',False)])
    def test_candidate_syncs_directory_link(self):
        with patch.object(os,'fsync',side_effect=self.trace):self.assertTrue(candidate(self.tmp,self.dst))
        self.assertEqual(self.events,[('file',False),('directory',True)])
        self.assertEqual(self.dst.read_bytes(),b'complete synthetic backup')
    def test_candidate_syncs_directory_rename(self):
        with patch.object(os,'link',None),patch.object(os,'fsync',side_effect=self.trace):self.assertTrue(candidate(self.tmp,self.dst))
        self.assertEqual(self.events,[('file',False),('directory',True)])
        self.assertEqual(self.dst.read_bytes(),b'complete synthetic backup')
    def test_dir_sync_failure_is_not_success_and_retains_complete_file(self):
        def fail(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):raise OSError(errno.EIO,'synthetic dir sync fault')
            self.real_fsync(fd)
        with patch.object(os,'link',None),patch.object(os,'fsync',side_effect=fail):
            with self.assertRaises(DurabilityUnconfirmed):candidate(self.tmp,self.dst)
        self.assertEqual(self.dst.read_bytes(),b'complete synthetic backup')
    def test_file_sync_failure_does_not_publish(self):
        with patch.object(os,'fsync',side_effect=OSError(errno.EIO,'synthetic file sync fault')):
            with self.assertRaises(OSError):candidate(self.tmp,self.dst)
        self.assertFalse(self.dst.exists());self.assertEqual(self.tmp.read_bytes(),b'complete synthetic backup')
    def test_existing_destination_never_replaced(self):
        self.dst.write_bytes(b'previous')
        with patch.object(os,'link',None),patch.object(os,'fsync',side_effect=self.trace):self.assertFalse(candidate(self.tmp,self.dst))
        self.assertEqual(self.dst.read_bytes(),b'previous')
        self.assertEqual(self.events,[('file',True)])
    def test_dangling_symlink_never_replaced(self):
        self.dst.symlink_to(self.root/'nonexistent')
        with patch.object(os,'link',None):self.assertFalse(candidate(self.tmp,self.dst))
        self.assertTrue(self.dst.is_symlink())

if __name__=='__main__':unittest.main(verbosity=2)
