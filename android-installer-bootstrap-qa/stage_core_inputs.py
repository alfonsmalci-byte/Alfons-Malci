#!/usr/bin/env python3
"""Stage two pinned unsigned Luna test inputs; never reads or uses signing keys."""
import argparse
import hashlib
import pathlib
import shutil
import stat
import struct
import tempfile
import zipfile

MODEL_SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
MODEL_BYTES = 491400032
MODEL_NAME = "assets/luna-cognitive/qwen2.5-0.5b-instruct-q4_k_m.gguf"
PINS = {
    7: (
        "4a034782c882def2f5bc6e67bb971839c635a8f38d4f94ad87ce00329dff7dde", 22067099,
        "f6650db7c2209d4719d5fbb749f1817e35693eeef59daba34f0b8fea3da6ba76", 513466206, 20167552,
    ),
    8: (
        "0163c0bc64360e30d4cca0571aaa77d0595b073e4a86d3b89d8163dc3dbd912c", 22067462,
        "e93f6e405c9b303d66210e9084ea42fe04e967e667bb34b4d867d1340f4fb041", 513466654, 20168000,
    ),
}


def verified(path, size, sha):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != size:
        raise ValueError(f"{path.name}: expected a regular file with {size} bytes")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
            raise ValueError(f"{path.name}: SHA-256 mismatch")


def model_offset(apk):
    """Read the ZIP local header so mmap alignment is measured, not assumed."""
    with zipfile.ZipFile(apk) as z, apk.open("rb") as source:
        entries = [info for info in z.infolist() if info.filename == MODEL_NAME]
        if len(entries) != 1:
            raise ValueError("Expected one embedded model")
        entry = entries[0]
        if entry.compress_type != zipfile.ZIP_STORED or entry.file_size != MODEL_BYTES:
            raise ValueError("Model changed size or is compressed")
        source.seek(entry.header_offset)
        header = source.read(30)
        if len(header) != 30 or header[:4] != b"PK\x03\x04":
            raise ValueError("Invalid local ZIP header")
        name, extra = struct.unpack_from("<HH", header, 26)
        offset = entry.header_offset + 30 + name + extra
        if offset % 64:
            raise ValueError("Model is not 64-byte aligned")
        return offset


def stage(sources, model, destination):
    verified(model, MODEL_BYTES, MODEL_SHA)
    for code, supplied in sources.items():
        archive_sha, archive_bytes, *_ = PINS[code]
        verified(supplied, archive_bytes, archive_sha)
    # No extraction of names from untrusted ZIPs; copy only the pinned slices.
    # Caller supplies a fresh, private disposable lab directory.
    destination.mkdir(mode=0o700, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=destination) as tmp_name:
        tmp = pathlib.Path(tmp_name)
        for code, supplied in sources.items():
            _, _, apk_sha, apk_bytes, offset = PINS[code]
            p = tmp / f"{code}.unsigned.apk"
            with zipfile.ZipFile(supplied) as zp:
                if set(zp.namelist()) != {"luna-prefix.bin", "luna-suffix.bin", "manifest.txt"} or len(zp.namelist()) != 3:
                    raise ValueError("Unexpected slice archive entries")
                if zp.getinfo("luna-prefix.bin").file_size != offset:
                    raise ValueError("Unexpected prefix size")
                if zp.getinfo("luna-suffix.bin").file_size != apk_bytes-offset-MODEL_BYTES:
                    raise ValueError("Unexpected suffix size")
                with p.open("xb") as out:
                    with zp.open("luna-prefix.bin") as prefix:
                        shutil.copyfileobj(prefix, out, length=1024**2)
                    with model.open("rb") as source:
                        shutil.copyfileobj(source, out, length=1024**2)
                    with zp.open("luna-suffix.bin") as suffix:
                        shutil.copyfileobj(suffix, out, length=1024**2)
            verified(p, apk_bytes, apk_sha)
            if model_offset(p) != offset:
                raise ValueError("Embedded model moved")
        # No usable output until both pins and offsets were checked.
        for code in sources:
            name = f"{code}.unsigned.apk"
            (tmp / name).rename(destination / name)
            print(f"luna_bridge_unsigned_input=PASS code={code} bytes={PINS[code][3]} offset={PINS[code][4]}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("code7_zip", "code8_zip", "model", "destination"):
        cli.add_argument(name, type=pathlib.Path)
    args = cli.parse_args()
    stage({7: args.code7_zip, 8: args.code8_zip}, args.model, args.destination)
