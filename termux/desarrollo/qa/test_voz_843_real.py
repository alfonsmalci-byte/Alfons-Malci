"""QA manual: ejecutar sobre luna_voz_local.py exacto de 8.0.43.
Solo prueba síntesis y decodificación local, no Telegram ni Android.
Uso: python test_voz_843_real.py /ruta/fuente-8.0.43
"""
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import types

source = Path(sys.argv[1]).resolve()
module = source / 'luna_voz_local.py'
assert hashlib.sha256(module.read_bytes()).hexdigest() == '515757a58679c078d3adcadaba1744bb0b279976351e08eea48068aae3180be8'
sys.path.insert(0, str(source))
# Aislar el control de recursos: verificar RAM Linux real en este banco,
# sin afirmar que se probó el módulo de recursos de Termux.
resources = types.ModuleType('luna_recursos')
def gate(mb, operation):
    line = next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
    assert int(line.split()[1]) >= mb * 1024
resources.exigir_ram = gate
sys.modules[resources.__name__] = resources

def deny(*args, **kwargs):
    raise AssertionError('Python network not permitted')
socket.socket = socket.create_connection = socket.getaddrinfo = deny
import luna_voz_local as v
assert Path(v.__file__).resolve() == module
phrases = {'es': 'Hola, soy Luna.', 'en': 'Hello, I am Luna.', 'it': 'Ciao, sono Luna.', 'sq': 'Përshëndetje, unë jam Luna.', 'ro': 'Salut, sunt Luna.'}
with tempfile.TemporaryDirectory(prefix='luna-qa-voz-') as tmp:
    for lang, phrase in phrases.items():
        audio, seconds = v.sintetizar(phrase, lang)
        path = Path(tmp) / (lang + '.ogg')
        path.write_bytes(audio)
        info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,channels:format=duration', '-of', 'json', str(path)]))
        assert info['streams'][0]['codec_name'] == 'opus' and info['streams'][0]['channels'] == 1
        pcm = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-f', 's16le', '-'])
        assert len(pcm) > 1000 and any(pcm)
        print(lang, len(audio), round(seconds, 3), info['format']['duration'], 'decode OK')
