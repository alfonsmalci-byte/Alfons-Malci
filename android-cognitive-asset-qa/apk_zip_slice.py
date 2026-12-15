#!/usr/bin/env python3
"""Locate one known STORED model in a local QA APK using its ZIP local header."""
import hashlib
import pathlib
import struct
import sys
import zipfile

MODEL = "assets/luna-cognitive/qwen2.5-0.5b-instruct-q4_k_m.gguf"
SIZE = 491400032
SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
apk = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(apk) as archive, apk.open("rb") as raw:
    if archive.namelist().count(MODEL) != 1:
        raise SystemExit("Expected one reviewed model in APK")
    entry = archive.getinfo(MODEL)
    if entry.file_size != SIZE or entry.compress_size != SIZE or entry.compress_type != zipfile.ZIP_STORED:
        raise SystemExit("Unexpected model size or compression")
    raw.seek(entry.header_offset)
    signature, _, flags, method, _, _, _, _, _, nlen, xlen = struct.unpack("<I5H3I2H", raw.read(30))
    if signature != 0x04034B50 or method != 0 or flags & 1 or raw.read(nlen) != MODEL.encode("ascii"):
        raise SystemExit("Inconsistent local ZIP header")
    start = entry.header_offset + 30 + nlen + xlen
    if start <= 0 or start + SIZE > apk.stat().st_size:
        raise SystemExit("Invalid model slice")
    raw.seek(start)
    if raw.read(4) != b"GGUF":
        raise SystemExit("Model offset does not point at GGUF")
    with archive.open(entry) as model:
        if hashlib.file_digest(model, "sha256").hexdigest() != SHA:
            raise SystemExit("Unexpected model digest")
print(start)
