#!/usr/bin/env python3
"""Build a reproducible update ZIP from a reviewed, unsigned Luna APK.

No passwords, key files, or devices are used here. The owner signs locally.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile


LIMIT = 20 * 1024 * 1024


def checked_command(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=30).stdout


def zip_entry(name):
    entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    entry.compress_type = zipfile.ZIP_DEFLATED
    entry.external_attr = (0o100644 if name.endswith(".apk") else 0o100755) << 16
    entry.create_system = 3
    return entry


def pack(apk, expected, output, aapt, apksigner, template, identity_name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", identity_name):
        raise ValueError("El nombre de la clave local debe ser un nombre de archivo simple.")
    size = apk.stat().st_size
    if not 1000 <= size <= 30 * 1024 * 1024 or not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("Tamaño o huella del APK fuera del formato admitido.")
    data = apk.read_bytes()
    if len(data) != size or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("El APK no coincide con la huella revisada.")
    package = checked_command(aapt, "dump", "badging", str(apk.absolute()))
    match = re.search(
        r"^package: name='org\.luna\.autonoma' versionCode='([1-9][0-9]{0,8})' "
        r"versionName='([0-9]+\.[0-9]+(?:\.[0-9]+)?)'", package, re.M
    )
    if not match or int(match[1]) < 2:
        raise ValueError("Paquete o versión incompatible con actualizar Luna Autónoma.")
    if not re.search(r"^sdkVersion:'35'$", package, re.M):
        raise ValueError("Se esperaba Android 15 como mínimo.")
    verifier_version = checked_command(apksigner, "version").strip()
    if not re.match(r"[0-9]", verifier_version):
        raise ValueError("No se pudo identificar apksigner.")
    check = subprocess.run((apksigner, "verify", str(apk.absolute())),
                           capture_output=True, timeout=30)
    if check.returncode == 0:
        raise ValueError("El APK de entrada ya está firmado.")
    script = template.read_text(encoding="utf-8")
    fields = {"APK_SHA": expected, "APK_BYTES": str(size), "TARGET_CODE": match[1], "TARGET_NAME": match[2],
              "KEY_BASENAME": identity_name}
    for field, value in fields.items():
        token = f"@{field}@"
        if token not in script:
            raise ValueError(f"Falta el campo {field} de la plantilla.")
        script = script.replace(token, value)
    if re.search(r"@[A-Z_]+@", script):
        raise ValueError("La plantilla conserva campos sin resolver.")
    subprocess.run(("bash", "-n"), input=script, text=True, check=True, timeout=5)
    with tempfile.TemporaryDirectory(prefix=".luna-pack-", dir=output.absolute().parent) as work:
        candidate = Path(work) / "bundle.zip"
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr(zip_entry("actualizar-luna.sh"), script)
            archive.writestr(zip_entry("app-release-unsigned.apk"), data)
        if candidate.stat().st_size >= LIMIT:
            raise ValueError("El ZIP supera el límite de envío; no se publicó.")
        with zipfile.ZipFile(candidate) as archive:
            if archive.testzip() is not None or archive.read("app-release-unsigned.apk") != data:
                raise ValueError("No se pudo verificar el ZIP final.")
        os.link(candidate, output)
    return match[1], match[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("zip", type=Path)
    parser.add_argument("--identity-name", required=True,
                        help="Nombre del archivo local en ~/.ssh, sin enviar la clave")
    parser.add_argument("--aapt", default="aapt")
    parser.add_argument("--apksigner", default="apksigner")
    args = parser.parse_args()
    template = Path(__file__).with_name("actualizar-luna.template.sh")
    try:
        version_code, version = pack(args.apk, args.sha256, args.zip, args.aapt, args.apksigner,
                                     template, args.identity_name)
        print(f"Luna Autónoma {version} ({version_code}): ZIP sin firma definitiva, verificado.")
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        parser.exit(1, f"No se creó el ZIP: {err}\n")


if __name__ == "__main__":
    main()
