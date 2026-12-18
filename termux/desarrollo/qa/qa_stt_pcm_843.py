"""QA only: attest the actual canonical WAV/PCM bytes used in paired STT tests.
No network, no production changes. The caller must pass the verified immutable
WAV bytes to its runner (or verify the staged copy); this is not inference proof.
"""
import hashlib
import hmac
import re
import struct
import unittest
import io
import wave
import subprocess
import shutil

MAX_PCM = 120 * 16000 * 2
MAX_WAV = MAX_PCM + 65536


def pcm_sha256(wav):
    if not isinstance(wav, bytes) or not 44 <= len(wav) <= MAX_WAV:
        raise ValueError('invalid WAV size/type')
    if wav[:4] != b'RIFF' or wav[8:12] != b'WAVE' or struct.unpack_from('<I', wav, 4)[0] != len(wav)-8:
        raise ValueError('invalid RIFF envelope')
    pos, fmt, pcm = 12, None, None
    while pos < len(wav):
        if pos + 8 > len(wav):
            raise ValueError('incomplete chunk header')
        kind, size = struct.unpack_from('<4sI', wav, pos)
        start = pos + 8
        end = start + size
        pos = end + (size & 1)
        if pos > len(wav):
            raise ValueError('incomplete chunk')
        if kind == b'fmt ':
            if fmt is not None or pcm is not None or size not in (16, 18):
                raise ValueError('invalid fmt')
            fmt = wav[start:end]
            if struct.unpack_from('<HHIIHH', fmt) != (1, 1, 16000, 32000, 2, 16) or fmt[16:] not in (b'', b'\x00\x00'):
                raise ValueError('expected PCM16 mono 16kHz')
        elif kind == b'data':
            if fmt is None or pcm is not None or not 0 < size <= MAX_PCM or size % 2:
                raise ValueError('invalid PCM data')
            pcm = wav[start:end]
        elif kind not in (b'LIST', b'JUNK'):
            raise ValueError('unexpected WAV chunk')
    if pcm is None:
        raise ValueError('missing PCM')
    return hashlib.sha256(pcm).hexdigest()


def verify_pair(reference_wav, candidate_wav, expected):
    if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
        raise ValueError('invalid manifest digest')
    a, b = pcm_sha256(reference_wav), pcm_sha256(candidate_wav)
    if not hmac.compare_digest(a, expected) or not hmac.compare_digest(b, expected):
        raise ValueError('actual PCM differs from manifest')
    return a


def fixture(pcm=b'\x01\x00\x02\x00', rate=16000, channels=1, width=2):
    output = io.BytesIO()
    with wave.open(output, 'wb') as w:
        w.setparams((channels, width, rate, 0, 'NONE', 'not compressed'))
        w.writeframes(pcm)
    return output.getvalue()


class PCMTests(unittest.TestCase):
    def test_digest(self):
        pcm = b'\x01\x00\x02\x00'
        self.assertEqual(pcm_sha256(fixture(pcm)), hashlib.sha256(pcm).hexdigest())

    def test_identical(self):
        w = fixture()
        self.assertEqual(verify_pair(w, w, pcm_sha256(w)), pcm_sha256(w))

    def test_mutated(self):
        w = fixture()
        with self.assertRaises(ValueError):
            verify_pair(w, w[:-1]+b'\xff', pcm_sha256(w))

    def test_wrong_expected(self):
        w = fixture()
        with self.assertRaises(ValueError): verify_pair(w, w, 'a'*64)

    def test_invalid_expected(self):
        with self.assertRaises(ValueError): verify_pair(fixture(), fixture(), 'X')

    def test_wrong_format(self):
        for w in (fixture(rate=8000), fixture(channels=2), fixture(width=1)):
            with self.assertRaises(ValueError): pcm_sha256(w)

    def test_truncated(self):
        w = fixture()
        for cut in (1, 3, 5):
            with self.assertRaises(ValueError): pcm_sha256(w[:-cut])

    def test_trailing(self):
        with self.assertRaises(ValueError): pcm_sha256(fixture()+b'junk')

    def test_empty(self):
        with self.assertRaises(ValueError): pcm_sha256(fixture(b''))

    def test_duplicate_data(self):
        w = fixture()
        body = w[8:]+w[36:]
        with self.assertRaises(ValueError): pcm_sha256(b'RIFF'+struct.pack('<I',len(body))+body)

    @unittest.skipUnless(shutil.which('espeak') and shutil.which('ffmpeg'), 'missing audio tools')
    def test_real_synthetic_audio(self):
        raw = subprocess.check_output(['espeak', '-v', 'es', '--stdout', 'Ochenta euros'], timeout=15)
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'canonical.wav'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-i','pipe:0','-ac','1','-ar','16000','-c:a','pcm_s16le',str(p)], input=raw, check=True, timeout=15)
            w = p.read_bytes()
            with wave.open(io.BytesIO(w), 'rb') as f:
                expected = hashlib.sha256(f.readframes(f.getnframes())).hexdigest()
            self.assertEqual(verify_pair(w, w, expected), expected)
            with self.assertRaises(ValueError): verify_pair(w, w[:-1], expected)


if __name__ == '__main__':
    unittest.main()
