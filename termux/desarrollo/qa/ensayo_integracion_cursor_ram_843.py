"""QA de dos correcciones P1 sobre la fuente .43 fija, sin instalar ni publicar."""
import base64
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parent
SHA = '2769f0af1c51bc2c2afb2ed004d0bcf670c3637387f211a33c4c8f4513e4665d'
QA = '''
import socket, unittest

def sin_red(*a, **k): raise OSError('Red desactivada durante QA')
socket.socket.connect = sin_red
socket.socket.connect_ex = sin_red
socket.create_connection = sin_red
socket.getaddrinfo = sin_red
result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover('.'))
if result.testsRun < 554 or not result.wasSuccessful(): raise SystemExit(1)
print('QA_INTEGRACION_CURSOR_RAM_PASS', result.testsRun)
'''

def main():
    raw = base64.b64decode(b''.join((ROOT.parent/'fuente-8.0.43.tar.gz.b64').read_bytes().split()), validate=True)
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Fuente 8.0.43 distinta de la fijada')
    with tempfile.TemporaryDirectory(prefix='luna-integracion-843-') as tmp:
        d = Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
            members = archive.getmembers()
            if len(members) != 112 or any(not m.isfile() or Path(m.name).name != m.name or not m.name.endswith('.py') for m in members):
                raise ValueError('Inventario de fuente inesperado')
            archive.extractall(d, members=members, filter='data')
        env = {k: os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
        env.update(HOME=str(d), TMPDIR=str(d), PYTHONDONTWRITEBYTECODE='1')
        for name in ('log_cursor_843.patch','ram_fallback_843.patch'):
            subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(ROOT/name)],cwd=d,env=env,check=True,timeout=30)
        subprocess.run([sys.executable,'-c',QA],cwd=d,env=env,check=True,timeout=240)

if __name__ == '__main__':
    main()
