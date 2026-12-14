#!/usr/bin/env python3
"""Check embedded GGUF bytes in the audited unsigned APK before test signing."""
import hashlib
import pathlib
import sys
import zipfile


def audit(apk, expected_hash, size):
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(set(names)) != len(names):
            raise SystemExit("Duplicated APK entry names")
        variants = [n for n in names if n.startswith("assets/") and n.endswith(".gguf")]
        if len(variants) != 1:
            raise SystemExit("Expected exactly one GGUF in APK assets, not an external file")
        model = z.getinfo(variants[0])
        if model.file_size != size or model.compress_type != zipfile.ZIP_STORED:
            raise SystemExit("Unexpected GGUF size or compressed APK model payload")
        sha = hashlib.sha256()
        with z.open(model) as f:
            start = f.read(4)
            if start != b"GGUF":
                raise SystemExit("The pinned asset has no real GGUF magic")
            sha.update(start)
            for block in iter(lambda: f.read(1024 * 1024), b""):
                sha.update(block)
        if sha.hexdigest() != expected_hash:
            raise SystemExit("Embedded GGUF SHA-256 does not match the reviewed model")
        print(f"luna_cognitive_apk_embedded_gguf=PASS asset={model.filename} model_bytes={size} apk_bytes={apk.stat().st_size}")


if __name__ == "__main__":
    audit(pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))
