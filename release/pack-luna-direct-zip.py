#!/usr/bin/env python3
"""Locally package an already reviewed and owner-signed Luna APK. Never signs or publishes."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

OWNER_CERT = "32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88"
ENTRY = "Luna.apk"
BUFFER = 1024 * 1024
MAX_APK = 512 * BUFFER


def write_verified_zip(apk, expected_hash, output_dir):
    """Call only after verification, then check the exact bytes during and after packaging."""
    output = output_dir / "Luna-App.zip"
    if os.path.lexists(output):
        raise FileExistsError("Luna-App.zip ya existe. No se reemplazó.")
    with tempfile.TemporaryDirectory(prefix=".luna-zip-", dir=output_dir) as work:
        scratch = Path(work) / "pending.zip"
        digest = hashlib.sha256()
        total = 0
        with apk.open("rb") as src, scratch.open("xb") as raw:
            os.fchmod(raw.fileno(), 0o600)
            with zipfile.ZipFile(raw, "w", compression=zipfile.ZIP_STORED) as archive:
                entry = zipfile.ZipInfo(ENTRY)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                with archive.open(entry, "w") as member:
                    while block := src.read(BUFFER):
                        total += len(block)
                        if total > MAX_APK:
                            raise ValueError("El APK supera el límite de 512 MiB.")
                        digest.update(block)
                        member.write(block)
            raw.flush()
            os.fsync(raw.fileno())
        if not total or digest.hexdigest() != expected_hash:
            raise ValueError("El APK cambió durante el empaquetado.")
        with zipfile.ZipFile(scratch) as archive:
            entries = archive.infolist()
            if len(entries) != 1 or entries[0].filename != ENTRY or entries[0].file_size != total:
                raise ValueError("El ZIP debe contener exactamente Luna.apk.")
            with archive.open(entries[0]) as member:
                if hashlib.file_digest(member, "sha256").hexdigest() != expected_hash:
                    raise ValueError("La huella del APK dentro del ZIP no coincide.")
        # Publish only a complete file at the requested destination, without ever replacing one.
        os.link(scratch, output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tools", "baseline", "candidate", "reviewed-unsigned", "output-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("candidate-sha256", "reviewed-unsigned-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--candidate-version", required=True, type=int)
    args = parser.parse_args()
    try:
        output_dir = args.output_dir.resolve(strict=True)
        if not output_dir.is_dir() or os.path.lexists(output_dir / "Luna-App.zip"):
            raise ValueError("Usa una carpeta local existente sin otro Luna-App.zip.")
        candidate = args.candidate.resolve(strict=True)
        verifier = Path(__file__).resolve().with_name("verify-luna-signed-pair.py")
        checked = subprocess.run(
            [sys.executable, "-I", str(verifier), "--tools", str(args.tools),
             "--baseline", str(args.baseline), "--candidate", str(candidate),
             "--candidate-sha256", args.candidate_sha256,
             "--reviewed-unsigned", str(args.reviewed_unsigned),
             "--reviewed-unsigned-sha256", args.reviewed_unsigned_sha256,
             "--candidate-version", str(args.candidate_version),
             "--certificate-sha256", OWNER_CERT],
            check=False,
        )
        if checked.returncode:
            return 1
        output = write_verified_zip(candidate, args.candidate_sha256, output_dir)
        with output.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        print(f"Luna-App.zip verificado: {output.stat().st_size} bytes, SHA-256 {digest}")
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        print(f"Luna-App.zip: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
