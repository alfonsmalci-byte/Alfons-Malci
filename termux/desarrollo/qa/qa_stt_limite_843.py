"""QA local de duracion STT; solo fixtures sinteticos, no adaptador productivo."""
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path


RATE = 16000
LIMIT = 15 * RATE


def decode(src, dst, seconds):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                    "-protocol_whitelist", "file,pipe", "-i", str(src),
                    "-map", "0:a:0", "-t", seconds, "-vn", "-ac", "1",
                    "-ar", str(RATE), "-c:a", "pcm_s16le", str(dst)],
                   check=True, timeout=30, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def samples(path):
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()) != (1, 2, RATE, "NONE"):
            raise ValueError("format")
        n = w.getnframes()
        if not 0 < n <= LIMIT:
            raise ValueError("duration")
        data = w.readframes(n)
        if len(data) != 2 * n or not any(data):
            raise ValueError("empty or silent")
        return n


def strict_probe(src):
    # Decode a bounded extra interval; never pass a truncated clip as complete.
    # Synthetic local WAV only. This is not a decoder sandbox or an STT engine.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "probe.wav"
        decode(src, target, "15.1")
        return samples(target)


def fixture(path, frames, silent=False):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes((b"\0\0" if silent else b"\x01\x00") * frames)


class DurationQA(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.src = self.root / "voice.wav"

    def test_old_truncation_false_accept(self):
        fixture(self.src, 16 * RATE)
        dst = self.root / "old.wav"
        decode(self.src, dst, "15")
        self.assertEqual(samples(dst), LIMIT)

    def test_exact_limit(self):
        fixture(self.src, LIMIT)
        self.assertEqual(strict_probe(self.src), LIMIT)

    def test_short(self):
        fixture(self.src, RATE)
        self.assertEqual(strict_probe(self.src), RATE)

    def test_over_limit(self):
        for count in (LIMIT + 1, LIMIT + 160, 16 * RATE, 60 * RATE):
            with self.subTest(count=count):
                fixture(self.src, count)
                original = self.src.read_bytes()
                with self.assertRaisesRegex(ValueError, "duration"):
                    strict_probe(self.src)
                self.assertEqual(self.src.read_bytes(), original)

    def test_silence(self):
        fixture(self.src, RATE, silent=True)
        with self.assertRaisesRegex(ValueError, "silent"):
            strict_probe(self.src)

    def test_invalid(self):
        self.src.write_bytes(b"not audio")
        with self.assertRaises(subprocess.CalledProcessError):
            strict_probe(self.src)
        self.assertEqual(self.src.read_bytes(), b"not audio")


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        raise SystemExit("QA_PENDING: ffmpeg missing")
    unittest.main(verbosity=2)
