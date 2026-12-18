"""QA aislada de Ogg Opus sintetico. No es sandbox ni adaptador productivo."""
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

RATE = 16000
LIMIT = 15 * RATE
MAX_BYTES = 2 * 1024 * 1024  # limite de laboratorio


def pages(data):
    p = 0
    while p < len(data):
        if len(data) - p < 27 or data[p:p+5] != b'OggS\x00':
            raise ValueError('header')
        n = data[p+26]
        start = p + 27 + n
        if start > len(data):
            raise ValueError('lacing')
        end = start + sum(data[p+27:start])
        if end > len(data):
            raise ValueError('partial page')
        yield p, start, end
        p = end


def ogg_crc(page):
    crc = 0
    for i, b in enumerate(page):
        crc ^= (0 if 22 <= i < 26 else b) << 24
        for _ in range(8):
            crc = ((crc << 1) ^ (0x04c11db7 if crc & 0x80000000 else 0)) & 0xffffffff
    return crc


def validate(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError('size')
    serial = None
    count = 0
    ended = False
    continued = False
    for p, start, end in pages(data):
        flags = data[p+5]
        sid = data[p+14:p+18]
        seq = int.from_bytes(data[p+18:p+22], 'little')
        if ended or flags & ~7 or seq != count or bool(flags & 1) != continued:
            raise ValueError('sequence')
        if count == 0:
            if flags != 2 or not data[start:end].startswith(b'OpusHead'):
                raise ValueError('not single Opus stream')
            serial = sid
        elif flags & 2 or sid != serial:
            raise ValueError('multiple streams')
        if ogg_crc(data[p:end]) != int.from_bytes(data[p+22:p+26], 'little'):
            raise ValueError('CRC')
        continued = start > p+27 and data[start-1] == 255
        ended = bool(flags & 4)
        count += 1
    if count < 3 or not ended or continued:
        raise ValueError('missing complete EOS')


def decode(src, dst):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-n',
                    '-protocol_whitelist','file,pipe','-i',str(src),'-map','0:a:0',
                    '-t','15.1','-vn','-ac','1','-ar',str(RATE),'-c:a','pcm_s16le',str(dst)],
                   check=True, timeout=30, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    with wave.open(str(dst),'rb') as w:
        n = w.getnframes()
        if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype()) != (1,2,RATE,'NONE'):
            raise ValueError('format')
        if not 0 < n <= LIMIT:
            raise ValueError('duration')
        pcm = w.readframes(n)
        if len(pcm) != 2*n or not any(pcm):
            raise ValueError('empty or silent')
        return n


def strict_probe(data):
    # Usa los mismos bytes validados, no vuelve a abrir la fuente original.
    validate(data)
    with tempfile.TemporaryDirectory() as tmp:
        src,dst = Path(tmp)/'input.ogg',Path(tmp)/'output.wav'
        src.write_bytes(data)
        return decode(src,dst)


def fixture(root, frames):
    src = root/f'{frames}.wav'
    dst = root/f'{frames}.ogg'
    with wave.open(str(src),'wb') as w:
        w.setparams((1,2,RATE,0,'NONE','not compressed'))
        w.writeframes(b'\x11\x01'*frames)
    subprocess.run(['ffmpeg','-v','error','-n','-i',str(src),'-c:a','libopus',
                    '-ar','48000',str(dst)],check=True,timeout=30)
    return dst.read_bytes()


class OggQA(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.data = fixture(self.root,4*RATE)

    def test_old_truncation_accepted(self):
        p,_,_ = list(pages(self.data))[-1]
        src = self.root/'truncated.ogg'
        src.write_bytes(self.data[:p])
        n = decode(src,self.root/'old.wav')
        self.assertLess(n,4*RATE)
        print(f'QA_OLD_ACCEPTED_TRUNCATION frames={n}',flush=True)
        self.assertEqual(src.read_bytes(),self.data[:p])

    def test_complete(self):
        self.assertEqual(strict_probe(self.data),4*RATE)

    def test_missing_eos(self):
        p,_,_ = list(pages(self.data))[-1]
        with self.assertRaisesRegex(ValueError,'EOS'):
            strict_probe(self.data[:p])

    def test_partial_final_page(self):
        with self.assertRaisesRegex(ValueError,'partial page'):
            strict_probe(self.data[:-1])

    def test_chain_and_trailing(self):
        for extra in (self.data,b'junk'):
            with self.subTest(extra=len(extra)),self.assertRaises(ValueError):
                strict_probe(self.data+extra)

    def test_crc_and_missing_middle_page(self):
        p,start,end = list(pages(self.data))[2]
        changed = bytearray(self.data)
        changed[start] ^= 1
        with self.assertRaisesRegex(ValueError,'CRC'):
            strict_probe(bytes(changed))
        with self.assertRaisesRegex(ValueError,'sequence'):
            strict_probe(self.data[:p]+self.data[end:])

    def test_duration_boundary(self):
        self.assertEqual(strict_probe(fixture(self.root,LIMIT)),LIMIT)
        with self.assertRaisesRegex(ValueError,'duration'):
            strict_probe(fixture(self.root,LIMIT+1))

    def test_invalid_size(self):
        for data in (b'',b'0'*(MAX_BYTES+1)):
            with self.assertRaisesRegex(ValueError,'size'):
                strict_probe(data)


if __name__ == '__main__':
    if not shutil.which('ffmpeg'):
        raise SystemExit('QA_PENDING: ffmpeg missing')
    unittest.main(verbosity=2)
