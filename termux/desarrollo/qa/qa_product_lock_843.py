"""P1 8.0.43: candidate and offline regression, not an installer.
Run tests with --baseline to reproduce old defects, default tests candidate.
With --check-source PATH, verify exact release source hashes and anchors only.
No writes outside synthetic TemporaryDirectory; no network or Telegram.
"""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ORIGINAL_TELEGRAM = '''def adquirir_bloqueo():
    archivo = LOCK_FILE.open("a+", encoding="utf-8")
    try:
        fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        archivo.close()
        raise LunaError("Ya hay otra copia de telegram_luna.py ejecutándose") from None
    archivo.seek(0)
    archivo.truncate()
    archivo.write(str(os.getpid()))
    archivo.flush()
    return archivo'''
ORIGINAL_REPAIR = '''def lock_obsoleto(ruta,*,limpiar=False):
    """El PID es orientativo: flock decide. Nunca se elimina el inode."""
    try:
        fd=os.open(ruta,os.O_RDWR|os.O_NOFOLLOW)
    except FileNotFoundError:return False,"sin lock"
    except OSError:return False,"lock no accesible"
    try:
        with os.fdopen(fd,"r+") as f:
            try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:return False,"lock en uso"
            if not f.read(128).strip():return False,"lock libre"
            if limpiar:
                f.seek(0);f.truncate();f.flush()
            return True,"lock libre; registro de PID limpiado" if limpiar else "lock libre con PID antiguo"
    except OSError:return False,"no se pudo comprobar el lock"'''
CANDIDATE_REPAIR = '''def abrir_lock_telegram(ruta, *, crear=False):
    """Un inode estable; exclusivo durante toda la vida del descriptor.
    Requiere directorio Luna privado y confiable y escritores cooperativos.
    No elimina, reemplaza ni sigue el archivo del cerrojo.
    """
    import stat
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    if crear:
        flags |= os.O_CREAT
    fd = os.open(ruta, flags, 0o600)
    try:
        def comprobar():
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_nlink != 1 or info.st_mode & 0o022):
                raise OSError("lock inseguro")
            actual = os.stat(ruta, follow_symlinks=False)
            if (actual.st_dev, actual.st_ino) != (info.st_dev, info.st_ino):
                raise OSError("lock reemplazado")
            return info
        comprobar()
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        comprobar()
        archivo = os.fdopen(fd, "r+", encoding="utf-8")
    except BaseException:
        os.close(fd)
        raise
    return archivo

def lock_obsoleto(ruta,*,limpiar=False):
    """El PID es orientativo: flock decide. Nunca se elimina el inode."""
    try:
        with abrir_lock_telegram(ruta) as f:
            if not f.read(128).strip():return False,"lock libre"
            if limpiar:
                f.seek(0);f.truncate();f.flush()
            return True,"lock libre; registro de PID limpiado" if limpiar else "lock libre con PID antiguo"
    except FileNotFoundError:return False,"sin lock"
    except BlockingIOError:return False,"lock en uso"
    except (OSError, UnicodeError):return False,"no se pudo comprobar el lock"'''
CANDIDATE_TELEGRAM = '''def adquirir_bloqueo():
    from luna_reparacion_segura import abrir_lock_telegram
    try:
        archivo = abrir_lock_telegram(LOCK_FILE, crear=True)
    except BlockingIOError:
        raise LunaError("Ya hay otra copia de telegram_luna.py ejecutándose") from None
    except OSError:
        raise LunaError("No se pudo adquirir un bloqueo Telegram seguro") from None
    try:
        os.fchmod(archivo.fileno(), 0o600)
        archivo.seek(0)
        archivo.truncate()
        archivo.write(str(os.getpid()))
        archivo.flush()
    except BaseException:
        archivo.close()
        raise
    return archivo'''

# Test only the exact extracted old functions and proposed replacements, not the whole app.
class LunaError(Exception):
    pass

def namespace(path, baseline=False):
    import types
    from unittest.mock import patch
    ns = dict(os=os, fcntl=fcntl, LOCK_FILE=path, LunaError=LunaError)
    module = types.ModuleType('luna_reparacion_segura')
    module.__dict__.update(os=os, fcntl=fcntl)
    exec(ORIGINAL_REPAIR if baseline else CANDIDATE_REPAIR, module.__dict__)
    exec(ORIGINAL_TELEGRAM if baseline else CANDIDATE_TELEGRAM, ns)
    return ns, module

BASELINE = False
class QA(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lock = self.root / '.luna_telegram.lock'
        self.ns, self.mod = namespace(self.lock, BASELINE)
        p = patch.dict(sys.modules, {'luna_reparacion_segura':self.mod})
        p.start(); self.addCleanup(p.stop)
    def acquire(self): return self.ns['adquirir_bloqueo']()
    def cleanup(self): return self.mod.lock_obsoleto(self.lock, limpiar=True)
    def test_legacy_and_inode(self):
        self.lock.write_text('123');self.lock.chmod(0o644)
        ino = self.lock.stat().st_ino
        with self.acquire():
            self.assertFalse(self.cleanup()[0]);self.assertEqual(self.lock.read_text(),str(os.getpid()))
        self.assertTrue(self.cleanup()[0]);self.assertEqual(self.lock.read_text(),'')
        self.assertEqual(self.lock.stat().st_ino,ino)
    def test_exclusive_consumer(self):
        with self.acquire():
            with self.assertRaises(LunaError): self.acquire()
        with self.acquire(): pass
    def test_symlink_preserved(self):
        target=self.root/'target';target.write_text('retain');self.lock.symlink_to(target)
        with self.assertRaises((LunaError,OSError)):
            with self.acquire(): pass
        self.assertEqual(target.read_text(),'retain');self.assertFalse(self.cleanup()[0]);self.assertTrue(self.lock.is_symlink())
    def test_dangling_symlink(self):
        target=self.root/'absent';self.lock.symlink_to(target)
        with self.assertRaises((LunaError,OSError)):
            with self.acquire(): pass
        self.assertFalse(target.exists());self.assertTrue(self.lock.is_symlink())
    def test_hardlink_preserved(self):
        target=self.root/'target';target.write_text('retain');os.link(target,self.lock)
        self.assertFalse(self.cleanup()[0]);self.assertEqual(target.read_text(),'retain')
        with self.assertRaises((LunaError,OSError)):
            with self.acquire(): pass
        self.assertEqual(target.read_text(),'retain')
    def test_world_writable(self):
        self.lock.write_text('retain');self.lock.chmod(0o666)
        self.assertFalse(self.cleanup()[0]);self.assertEqual(self.lock.read_text(),'retain')
        with self.assertRaises((LunaError,OSError)):
            with self.acquire(): pass
        self.assertEqual(self.lock.read_text(),'retain')
    def test_private_creation(self):
        before=os.umask(0)
        try:
            with self.acquire():self.assertEqual(stat.S_IMODE(self.lock.stat().st_mode),0o600)
        finally:os.umask(before)
    def test_legacy_permission_repaired_only_on_acquire(self):
        self.lock.write_text('123');self.lock.chmod(0o644)
        self.assertTrue(self.mod.lock_obsoleto(self.lock)[0]);self.assertEqual(stat.S_IMODE(self.lock.stat().st_mode),0o644)
        with self.acquire(): self.assertEqual(stat.S_IMODE(self.lock.stat().st_mode),0o600)
    def test_fifo_bounded_both_paths(self):
        os.mkfifo(self.lock,0o600)
        for action in ('acquire','cleanup'):
            cmd=[sys.executable,__file__,'--probe',str(self.lock),action]+(['--baseline'] if BASELINE else [])
            r=subprocess.run(cmd,capture_output=True,timeout=2)
            self.assertEqual(r.returncode,0,r.stderr.decode())
        self.assertTrue(stat.S_ISFIFO(self.lock.stat().st_mode))
    def test_corrupt_pid_not_touched(self):
        self.lock.write_bytes(b'\xff');self.lock.chmod(0o600)
        self.assertFalse(self.cleanup()[0]);self.assertEqual(self.lock.read_bytes(),b'\xff')

def check_source(root):
    for name,digest,anchor in [('telegram_luna.py','b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808',ORIGINAL_TELEGRAM),('luna_reparacion_segura.py','245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1',ORIGINAL_REPAIR)]:
        data=(root/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest,name
        assert data.decode().count(anchor)==1,name
        print(name,'exact release anchor verified')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',action='store_true');parser.add_argument('--probe',nargs=2);parser.add_argument('--check-source',type=Path);a=parser.parse_args();BASELINE=a.baseline
    if a.check_source:check_source(a.check_source)
    elif a.probe:
        path,action=a.probe;ns,mod=namespace(Path(path),BASELINE);sys.modules['luna_reparacion_segura']=mod
        if action=='acquire':
            try:
                with ns['adquirir_bloqueo'](): pass
            except (LunaError,OSError):sys.exit(0)
            sys.exit(1)
        sys.exit(int(bool(mod.lock_obsoleto(Path(path),limpiar=True)[0])))
    else:unittest.main(argv=[sys.argv[0]],verbosity=2)
