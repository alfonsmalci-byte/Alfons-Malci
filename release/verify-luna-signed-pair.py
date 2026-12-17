#!/usr/bin/env python3
"""Read-only comparison of trusted local APK copies. No keys, installation or publishing."""
import argparse
import hashlib
import pathlib
import re
import subprocess
import sys
import zipfile

PACKAGE = "org.luna.autonoma"
ANDROID_API = "35"
MAX_CANDIDATE = 512 * 1024 * 1024
MAX_EXPANDED = 1024 * 1024 * 1024
MAX_ENTRIES = 20000
DIGEST = re.compile(r"[0-9a-f]{64}\Z")

def sdk(tools, *args):
    cmd = [str(tools / args[0]), *map(str, args[1:])]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    if result.returncode:
        raise ValueError(f"{args[0]} rejected the APK ({result.returncode})")
    return result.stdout

def certificate(tools, apk):
    verified = sdk(tools, "apksigner", "verify", "--verbose", "--print-certs",
                   "--min-sdk-version", ANDROID_API, "--max-sdk-version", ANDROID_API, apk)
    if not re.search(r"^Verified using v[23](?:[.]1)? scheme .*: true$", verified, re.M):
        raise ValueError("No verified v2/v3 signature for Android 15")
    signers = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([0-9a-fA-F]+)$", verified, re.M)
    if len(signers) != 1 or not DIGEST.fullmatch(signers[0].lower()):
        raise ValueError("Expected one APK certificate SHA-256")
    return signers[0].lower()

def metadata(tools, apk):
    info = sdk(tools, "aapt", "dump", "badging", apk)
    pkg = re.search(r"^package: name='([^']+)' versionCode='([0-9]+)'", info, re.M)
    if not pkg or pkg[1] != PACKAGE:
        raise ValueError("Unexpected Android package")
    return int(pkg[2]), info

def sha256(apk):
    with apk.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def entry_index(apk):
    entries = apk.infolist()
    if not 0 < len(entries) <= MAX_ENTRIES:
        raise ValueError("Invalid APK entry count")
    result = {entry.filename: entry for entry in entries}
    if len(result) != len(entries):
        raise ValueError("Duplicate APK entry names")
    if sum(entry.file_size for entry in entries) > MAX_EXPANDED:
        raise ValueError("APK expanded content exceeds the preflight limit")
    if any(entry.flag_bits & 1 for entry in entries):
        raise ValueError("Unexpected encrypted ZIP entry")
    return result

def match_reviewed_payload(reviewed, candidate):
    # v2/v3 adds an APK signing block outside ZIP entries. APK content must not change.
    with zipfile.ZipFile(reviewed) as before, zipfile.ZipFile(candidate) as after:
        old, new = entry_index(before), entry_index(after)
        if old.keys() != new.keys():
            raise ValueError("Signed APK changes the reviewed entry set")
        for name, a in old.items():
            b = new[name]
            if (a.file_size, a.compress_type) != (b.file_size, b.compress_type):
                raise ValueError("Signed APK changes reviewed entry metadata")
            with before.open(a) as first, after.open(b) as second:
                while True:
                    left, right = first.read(1024 * 1024), second.read(1024 * 1024)
                    if left != right:
                        raise ValueError("Signed APK changes reviewed entry bytes")
                    if not left:
                        break
    return len(old)

def check_direct_model(apk):
    locator = pathlib.Path(__file__).resolve().parents[1] / "android-cognitive-asset-qa" / "apk_zip_slice.py"
    result = subprocess.run([sys.executable, "-I", str(locator), str(apk)],
                            capture_output=True, text=True, timeout=180, check=False)
    offset = result.stdout.strip()
    if result.returncode or not offset.isascii() or not offset.isdecimal():
        raise ValueError("Signed APK lacks a verified direct GGUF slice")
    if int(offset) <= 0 or int(offset) % 64:
        raise ValueError("Signed APK direct GGUF slice is not 64-byte aligned")
    return int(offset)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=pathlib.Path, required=True)
    parser.add_argument("--baseline", type=pathlib.Path, required=True)
    parser.add_argument("--candidate", type=pathlib.Path, required=True)
    parser.add_argument("--certificate-sha256", required=True)
    parser.add_argument("--candidate-sha256", required=True)
    parser.add_argument("--reviewed-unsigned", type=pathlib.Path, required=True)
    parser.add_argument("--reviewed-unsigned-sha256", required=True)
    parser.add_argument("--candidate-version", type=int, required=True)
    a = parser.parse_args()
    try:
        tools, baseline, candidate = [p.resolve(strict=True) for p in (a.tools, a.baseline, a.candidate)]
        reviewed = a.reviewed_unsigned.resolve(strict=True)
        if not all(DIGEST.fullmatch(d) for d in (a.certificate_sha256, a.candidate_sha256,
                                                 a.reviewed_unsigned_sha256)):
            raise ValueError("Expected reviewed lowercase SHA-256 values")
        if not baseline.is_file() or not candidate.is_file() or baseline.samefile(candidate):
            raise ValueError("Expected distinct baseline and candidate APK files")
        if not 0 < candidate.stat().st_size <= MAX_CANDIDATE:
            raise ValueError("Candidate exceeds the 512 MiB test-lane limit")
        if sha256(candidate) != a.candidate_sha256:
            raise ValueError("Candidate SHA-256 mismatch")
        old, _ = metadata(tools, baseline)
        new, info = metadata(tools, candidate)
        if not old < new == a.candidate_version:
            raise ValueError("Candidate version is not the expected in-place upgrade")
        if "application-debuggable" in info or "native-code: 'arm64-v8a'" not in info.splitlines():
            raise ValueError("Expected a non-debuggable ARM64-only release APK")
        if certificate(tools, baseline) != a.certificate_sha256:
            raise ValueError("Baseline certificate does not match the reviewed certificate")
        if certificate(tools, candidate) != a.certificate_sha256:
            raise ValueError("Candidate certificate does not match the reviewed certificate")
        # Recheck the delivered file independently of the signing helper. Page
        # alignment of native libraries alone does not validate the GGUF slice.
        sdk(tools, "zipalign", "-c", "-P", "16", "64", candidate)
        model_offset = check_direct_model(candidate)
        if not reviewed.is_file() or reviewed.samefile(candidate) or not 0 < reviewed.stat().st_size <= MAX_CANDIDATE:
            raise ValueError("Reviewed build must be a distinct, bounded APK file")
        if sha256(reviewed) != a.reviewed_unsigned_sha256:
            raise ValueError("Reviewed unsigned APK SHA-256 mismatch")
        count = match_reviewed_payload(reviewed, candidate)
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile, RuntimeError) as error:
        print(f"Luna preflight: {error}", file=sys.stderr)
        return 1
    print(f"luna_signed_pair=PASS version={old}->{new} api={ANDROID_API}"
          f" bytes={candidate.stat().st_size} sha256={a.candidate_sha256}"
          f" reviewed_unsigned_sha256={a.reviewed_unsigned_sha256} unchanged_entries={count} direct_gguf_offset={model_offset}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
