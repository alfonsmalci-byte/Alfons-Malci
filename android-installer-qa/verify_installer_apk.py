#!/usr/bin/env python3
"""Read-only static release gate for the standalone LUNA Installer APK."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

LIMIT = 96 * 1024 * 1024
PACKAGE = "org.luna.installer"


def run(*cmd):
    return subprocess.run(cmd, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, timeout=60).stdout


def copy_input(src, dst):
    digest = hashlib.sha256()
    size = 0
    with src.open("rb") as reader, dst.open("xb") as writer:
        while chunk := reader.read(1024 * 1024):
            size += len(chunk)
            if size > LIMIT:
                raise ValueError("APK exceeds the QA size limit")
            writer.write(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def payload(path):
    out = {}
    total = 0
    with zipfile.ZipFile(path) as z:
        if len(z.infolist()) > 8192:
            raise ValueError("APK has too many ZIP entries")
        for entry in z.infolist():
            name = entry.filename
            actual = entry.orig_filename
            p = PurePosixPath(name)
            if (not name or actual != name or "\\" in name or p.is_absolute()
                    or any(x in (".", "..", "") for x in name.rstrip("/").split("/"))
                    or name in out or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.flag_bits & 1):
                raise ValueError("unsafe or duplicate APK ZIP member")
            total += entry.file_size
            if total > 512 * 1024 * 1024:
                raise ValueError("expanded APK exceeds limit")
            sha = hashlib.sha256()
            with z.open(entry) as reader:
                while chunk := reader.read(512 * 1024):
                    sha.update(chunk)
            out[name] = (entry.file_size, entry.compress_type, sha.hexdigest())
    return out


def gate(a):
    expected_sha = a.unsigned_sha256.lower()
    expected_cert = a.signer_fingerprint.lower()
    if not all(re.fullmatch(r"[a-f0-9]{64}", s) for s in (expected_sha, expected_cert)):
        raise ValueError("require independent 64-digit SHA-256 pins")
    with tempfile.TemporaryDirectory(prefix="luna-installer-release-gate-") as workdir:
        work = Path(workdir)
        signed = work / "signed.apk"
        unsigned = work / "unsigned.apk"
        unsigned_sha, _ = copy_input(a.unsigned, unsigned)
        signed_sha, size = copy_input(a.signed, signed)
        if unsigned_sha != expected_sha:
            raise ValueError("reviewed unsigned APK digest mismatch")
        if payload(signed) != payload(unsigned):
            raise ValueError("signed and reviewed unsigned APK ZIP payloads differ")
        run(str(a.sdk_bin / "zipalign"), "-c", "-P", "16", "4", str(signed))
        verify = run(str(a.sdk_bin / "apksigner"), "verify", "--verbose", "--print-certs",
                     "--min-sdk-version", "35", "--max-sdk-version", "35", str(signed))
        certs = re.findall(r"^Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F]{64})$",
                           verify, re.MULTILINE)
        if [x.lower() for x in certs] != [expected_cert]:
            raise ValueError("not exactly one trusted APK signer")
        if not re.search(r"^Verified using v[23](?:\.1)? scheme .*: true$", verify, re.MULTILINE):
            raise ValueError("no modern APK signature verified on API 35")
        dump = run(str(a.sdk_bin / "aapt"), "dump", "badging", str(signed))
        found = re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",
                          dump, re.MULTILINE)
        if not found or found.groups() != (PACKAGE, str(a.version_code), a.version_name):
            raise ValueError("package/version mismatch")
        if "application-debuggable" in dump or "testOnly" in dump:
            raise ValueError("debug/test APK not eligible for delivery")
        manifest = run(str(a.sdk_bin / "aapt"), "dump", "xmltree", str(signed),
                       "AndroidManifest.xml")
        if re.search(r"android:(testOnly|debuggable).*=\(type 0x12\)0xffffffff", manifest):
            raise ValueError("debug/test APK not eligible for delivery")
        if not re.search(r"^launchable-activity:", dump, re.MULTILINE):
            raise ValueError("APK has no launcher activity")
        minimum = re.search(r"^sdkVersion:'(\d+)'$", dump, re.MULTILINE)
        target = re.search(r"^targetSdkVersion:'(\d+)'$", dump, re.MULTILINE)
        if not minimum or int(minimum[1]) > 35 or not target or int(target[1]) < 35:
            raise ValueError("expected an APK that supports and targets Android 15")
        return {"package": PACKAGE, "versionCode": a.version_code, "versionName": a.version_name,
                "apkSha256": signed_sha, "reviewedUnsignedSha256": unsigned_sha,
                "signerFingerprintSha256": expected_cert, "bytes": size,
                "minSdk": int(minimum[1]), "targetSdk": int(target[1]), "signatureVerifiedAtApi": 35}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--signed", type=Path, required=True)
    p.add_argument("--unsigned", type=Path, required=True)
    p.add_argument("--unsigned-sha256", required=True)
    p.add_argument("--signer-fingerprint", required=True)
    p.add_argument("--version-code", type=int, required=True)
    p.add_argument("--version-name", required=True)
    p.add_argument("--sdk-bin", type=Path, required=True)
    args = p.parse_args()
    try:
        print(json.dumps(gate(args), sort_keys=True))
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as err:
        p.exit(2, f"GATE FAILED: {err}\n")


if __name__ == "__main__":
    main()
