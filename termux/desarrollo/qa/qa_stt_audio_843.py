"""QA aislada de entrada de voz STT; no descarga ni ejecuta modelos.
Solo genera frases sinteticas propias en directorios temporales.
"""
import array
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path


PHRASES = {
    "es": "La prueba de voz funciona.",
    "en": "The voice test is working.",
    "it": "La prova vocale funziona.",
    "sq": "Prova e zerit funksionon.",
    "ro": "Testul vocal functioneaza.",
}


def run(args):
    return subprocess.run(args, check=True, timeout=30, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def normalize(source, target):
    # Solo archivos sinteticos de esta QA, no entrada de usuario.
    run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-protocol_whitelist",
         "file,pipe", "-i", str(source), "-t", "15", "-vn", "-ac", "1",
         "-ar", "16000", "-c:a", "pcm_s16le", str(target)])


def verify_pcm(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(),
                wav.getcomptype()) != (1, 2, 16000, "NONE"):
            raise ValueError("format")
        frames = wav.getnframes()
        if not 0 < frames <= 15 * 16000:
            raise ValueError("duration")
        samples = array.array("h", wav.readframes(frames))
        if len(samples) != frames or not any(samples):
            raise ValueError("empty or silent")
        return frames


class AudioQA(unittest.TestCase):
    def test_synthetic_languages(self):
        for lang, phrase in PHRASES.items():
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                original, opus, pcm = (root / n for n in ("original.wav", "voice.ogg", "input.wav"))
                run(["espeak", "-v", lang, "-w", str(original), phrase])
                run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", str(original),
                     "-ac", "1", "-c:a", "libopus", "-ar", "48000", str(opus)])
                before = opus.read_bytes()
                normalize(opus, pcm)
                frames = verify_pcm(pcm)
                self.assertEqual(opus.read_bytes(), before)
                print(f"QA_AUDIO {lang} frames={frames} bytes={pcm.stat().st_size}", flush=True)

    def test_invalid_input_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "bad.ogg", Path(tmp) / "input.wav"
            src.write_bytes(b"not an audio file")
            with self.assertRaises(subprocess.CalledProcessError):
                normalize(src, dst)
            self.assertFalse(dst.exists())

    def test_silence_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "input.wav"
            with wave.open(str(dst), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                w.writeframes(b"\0" * 32000)
            with self.assertRaisesRegex(ValueError, "silent"):
                verify_pcm(dst)


if __name__ == "__main__":
    if not all(shutil.which(x) for x in ("espeak", "ffmpeg")):
        raise SystemExit("QA_AUDIO_PENDING: missing local dependencies")
    unittest.main(verbosity=2)
