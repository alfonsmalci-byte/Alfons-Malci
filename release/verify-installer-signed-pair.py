#!/usr/bin/env python3
"""Verify the exact Installer 1.1.3 signing handoff. No private keys or network."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zipfile

PKG = "org.luna.installer"
PIN = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"
UNSIGNED_SHA = "e0c3719afbce5bdc882cbe6c3d42ceec1dc9f248d6834e68e2dd6554b42b6a37"
UNSIGNED_BYTES = 19185633
MIN_SDK = "30"
MAX_APK = 96 * 1024 * 1024
MAX_EXPANDED = 256 * 1024 * 1024
MAX_ENTRIES = 10000
CHUNK = 1024 * 1024

def command(tools, *argv):
    result = subprocess.run([str(tools / argv[0]), *map(str,argv[1:])],
                            check=False, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise ValueError(f"{argv[0]} rejected the APK")
    return result.stdout

def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def index(archive):
    items = archive.infolist()
    if not 0 < len(items) <= MAX_ENTRIES:
        raise ValueError("Invalid APK entry count")
    result = {x.filename:x for x in items}
    if len(result) != len(items) or any(x.flag_bits & 1 for x in items):
        raise ValueError("Duplicate or encrypted APK entry")
    if sum(x.file_size for x in items) > MAX_EXPANDED:
        raise ValueError("APK expanded content exceeds limit")
    return result

def same_payload(reviewed, candidate):
    with zipfile.ZipFile(reviewed) as before, zipfile.ZipFile(candidate) as after:
        old,new = index(before),index(after)
        if tuple(old) != tuple(new):
            raise ValueError("Signing changed the APK entry set or order")
        for name,a in old.items():
            b = new[name]
            if (a.file_size,a.compress_type) != (b.file_size,b.compress_type):
                raise ValueError("Signing changed APK entry metadata")
            with before.open(a) as left, after.open(b) as right:
                while True:
                    data = left.read(CHUNK)
                    if data != right.read(CHUNK):
                        raise ValueError("Signing changed APK payload")
                    if not data:
                        break
    return len(old)

def sig(tools, apk, api):
    out = command(tools, "apksigner", "verify", "--verbose", "--print-certs",
                  "--min-sdk-version",api,"--max-sdk-version",api,apk)
    if not re.search(r"^Verified using v[23](?:[.]1)? scheme .*: true$",out,re.M):
        raise ValueError("No matching verified v2/v3 signature")
    cert = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest: ([0-9a-fA-F]+)$",out,re.M)
    if len(cert)!=1 or not re.fullmatch(r"[a-fA-F0-9]{64}", cert[0]):
        raise ValueError("Expected one APK certificate")
    return cert[0].lower()

def verify_pair(tools, reviewed, signed):
    if not reviewed.is_file() or not signed.is_file() or reviewed.samefile(signed):
        raise ValueError("Use distinct reviewed and signed APK files")
    if reviewed.stat().st_size != UNSIGNED_BYTES or file_sha(reviewed)!=UNSIGNED_SHA:
        raise ValueError("Reviewed unsigned APK does not match the preflight build")
    size = signed.stat().st_size
    if not 0 < size <= MAX_APK:
        raise ValueError("Bridge exceeds the maximum for installed Installer 1.1.2")
    signed_sha=file_sha(signed)
    info = command(tools,"aapt","dump","badging",signed)
    if (not re.search(r"^package: name='org[.]luna[.]installer' versionCode='5' versionName='1[.]1[.]3'(?: |$)",info,re.M)
        or f"sdkVersion:'{MIN_SDK}'" not in info.splitlines()
        or "targetSdkVersion:'35'" not in info.splitlines()
        or re.search(r"^application-debuggable(?:\s|$)",info,re.M)):
        raise ValueError("Expected the same package, Installer 1.1.3/code 5, API 30–35 and non-debuggable")
    for api in (MIN_SDK,"35"):
        if sig(tools,signed,api)!=PIN:
            raise ValueError("Signer does not match installed Installer 1.1.2")
    command(tools,"zipalign","-c","-P","16","4",signed)
    count=same_payload(reviewed,signed)
    if signed.stat().st_size!=size or file_sha(signed)!=signed_sha or file_sha(reviewed)!=UNSIGNED_SHA:
        raise ValueError("APK changed while being checked")
    return size,signed_sha,count

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tools",type=Path,required=True)
    p.add_argument("--reviewed-unsigned",type=Path,required=True)
    p.add_argument("--signed-installer",type=Path,required=True)
    a=p.parse_args()
    try:
        size,sha,count=verify_pair(a.tools.resolve(strict=True),a.reviewed_unsigned.resolve(strict=True),
                                  a.signed_installer.resolve(strict=True))
    except (OSError,ValueError,RuntimeError,zipfile.BadZipFile,subprocess.SubprocessError) as err:
        print("Installer preflight: "+str(err),file=sys.stderr)
        return 1
    print(f"luna_installer_pair=PASS package={PKG} code=4->5 bytes={size} sha256={sha} unchanged_entries={count}")
    return 0

if __name__=="__main__":
    sys.exit(main())
