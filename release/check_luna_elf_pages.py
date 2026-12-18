#!/usr/bin/env python3
"""Read-only Android 15 native-library check, independent of APK ZIP alignment."""
import argparse
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

PAGE = 16384
MAX_APK = 512 * 1024 * 1024
MAX_SO = 128 * 1024 * 1024
MAX_LIBS = 32
NATIVE = re.compile(r"lib/arm64-v8a/[A-Za-z0-9_+.-]+[.]so\Z")
GGUF_CORE = "lib/arm64-v8a/libluna_gguf_jni.so"


def inspect_segments(readelf, path):
    with path.open("rb") as f:
        h = f.read(20)
    # ELF64, little endian, current version, ET_DYN, EM_AARCH64.
    if len(h) != 20 or h[:7] != b"\x7fELF\x02\x01\x01" or h[16:] != b"\x03\x00\xb7\x00":
        raise ValueError("not a shared ARM64 ELF")
    run = subprocess.run([readelf, "-lW", str(path)], env={**os.environ, "LC_ALL": "C"},
                         capture_output=True, text=True, timeout=30)
    if run.returncode or run.stderr:
        raise ValueError("invalid or unreadable ELF program headers")
    loads = 0
    for line in run.stdout.splitlines():
        parts = line.split()
        if not parts or parts[0] != "LOAD":
            continue
        if len(parts) < 8:
            raise ValueError("missing ELF LOAD segment fields")
        offset, vaddr, _, filesz, memsz = (int(value, 16) for value in parts[1:6])
        alignment = int(parts[-1], 16)
        if (alignment < PAGE or alignment & (alignment - 1)
                or offset % PAGE != vaddr % PAGE
                or filesz > memsz or offset + filesz > path.stat().st_size):
            raise ValueError("ELF LOAD segment incompatible with 16 KiB pages")
        loads += 1
    if not loads:
        raise ValueError("ELF has no LOAD segments")
    return loads


def verify(apk, readelf, required=GGUF_CORE):
    if not 0 < apk.stat().st_size <= MAX_APK or not apk.is_file():
        raise ValueError("expected a bounded APK")
    result = []
    with zipfile.ZipFile(apk) as z, tempfile.TemporaryDirectory(prefix="luna-elf-") as work:
        native = [entry for entry in z.infolist()
                  if entry.filename.startswith("lib/") and entry.filename.endswith(".so")]
        names = {entry.filename for entry in native}
        if (not 0 < len(native) <= MAX_LIBS or len(names) != len(native)
                or required not in names or not all(NATIVE.fullmatch(name) for name in names)):
            raise ValueError("expected distinct ARM64 libraries and the required engine")
        for entry in native:
            mode = (entry.external_attr >> 16) & 0xFFFF
            if (not 0 < entry.file_size <= MAX_SO
                    or entry.flag_bits & 1 or stat.S_ISLNK(mode)):
                raise ValueError("invalid library entry metadata")
            # Never extract using a ZIP-provided path.
            candidate = pathlib.Path(work) / "current.so"
            with z.open(entry) as src, candidate.open("wb") as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            try:
                result.append((entry.filename, inspect_segments(readelf, candidate)))
            except ValueError as exc:
                raise ValueError(f"{entry.filename}: {exc}") from exc
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=pathlib.Path)
    parser.add_argument("--readelf", default="readelf", help="GNU readelf or llvm-readelf")
    args = parser.parse_args()
    try:
        rows = verify(args.apk, args.readelf)
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print(f"Luna ELF preflight: {exc}", file=sys.stderr)
        return 1
    print(f"luna_elf_16k=PASS libraries={len(rows)} load_segments={sum(n for _, n in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
