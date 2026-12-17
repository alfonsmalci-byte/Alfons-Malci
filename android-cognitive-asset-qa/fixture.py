import hashlib
import pathlib
import shutil
import struct
import sys
import zipfile

src, dst = map(pathlib.Path, sys.argv[1:])
entry = "assets/luna-cognitive/qwen2.5-0.5b-instruct-q4_k_m.gguf"
offset = 4096
pad = offset - 30 - len(entry.encode("ascii")) - 4
zi = zipfile.ZipInfo(entry)
zi.extra = struct.pack("<HH", 0xD935, pad) + b"\x00" * pad
zi.compress_type = zipfile.ZIP_STORED
zi.file_size = src.stat().st_size
assert zi.file_size == 491400032
with zipfile.ZipFile(dst, "w") as archive, src.open("rb") as model:
    with archive.open(zi, "w") as asset:
        shutil.copyfileobj(model, asset, 1024 * 1024)
    archive.writestr("trailer.txt", "ZIP directory follows this synthetic non-model payload")
with dst.open("rb") as apk:
    apk.seek(offset)
    assert apk.read(4) == b"GGUF"
with zipfile.ZipFile(dst) as archive, archive.open(entry) as asset:
    assert archive.getinfo(entry).compress_type == zipfile.ZIP_STORED
    assert hashlib.file_digest(asset, "sha256").hexdigest() == "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
print(offset)
