#!/usr/bin/env python3
"""Generate isolated Android SDK fixtures and exercise signed-release static gate."""
import argparse
import hashlib
import json
import os
import pathlib
import re
import secrets
import subprocess
import sys
import time
import zipfile


FIXTURE = "org.luna.installer.fixture"


def invoke(*args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=100, **kwargs).stdout


def apk(sdk, platform, work, name, package, code, version, launcher=False):
    manifest = work / (name + ".xml")
    activity = ('<activity android:name="android.app.Activity" android:exported="true">'
                '<intent-filter><action android:name="android.intent.action.MAIN"/>'
                '<category android:name="android.intent.category.LAUNCHER"/>'
                '</intent-filter></activity>') if launcher else ""
    manifest.write_text(
        f'''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
  package="{package}" android:versionCode="{code}" android:versionName="{version}">
  <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35"/>
  <application android:hasCode="false" android:label="Luna Fixture QA">{activity}</application>
</manifest>''', encoding="utf-8")
    unaligned = work / (name + "-unaligned.apk")
    filename = work / (name + "-unsigned.apk")
    invoke(sdk / "aapt2", "link", "-I", platform, "--manifest", manifest, "-o", unaligned)
    invoke(sdk / "zipalign", "-P", "16", "4", unaligned, filename)
    return filename


def key(work, alias):
    env = dict(os.environ, LUNA_QA_KEY_PASS=secrets.token_hex(24))
    store = work / (alias + ".p12")
    invoke("keytool", "-genkeypair", "-keystore", store, "-storetype", "PKCS12",
           "-storepass:env", "LUNA_QA_KEY_PASS", "-alias", alias, "-keyalg", "RSA",
           "-keysize", "2048", "-validity", "2", "-dname", f"CN={alias} only", env=env)
    return store, alias, env


def sign(sdk, raw, filename, signer):
    store, alias, env = signer
    invoke(sdk / "apksigner", "sign", "--ks", store, "--ks-key-alias", alias, "--ks-pass",
           "env:LUNA_QA_KEY_PASS", "--v1-signing-enabled", "false",
           "--v4-signing-enabled", "false", "--out", filename, raw, env=env)
    return filename


def fingerprint(sdk, path):
    verify = invoke(sdk / "apksigner", "verify", "--print-certs", "--min-sdk-version", "35",
                    "--max-sdk-version", "35", path).decode("utf-8")
    p = re.search(r"^Signer #1 certificate SHA-256 digest:\s*([a-f0-9]{64})$", verify, re.M | re.I)
    if not p:
        raise RuntimeError("no disposable signer fingerprint")
    return p[1].lower()


def bundle(work, name, package_apk, code, version, manifest_key, *, tamper=None):
    raw = package_apk.read_bytes()
    now = int(time.time())
    fields = dict(schema=1, packageName=FIXTURE, versionCode=code, versionName=version,
                  apkSha256=hashlib.sha256(raw).hexdigest(), apkSize=len(raw),
                  issuedAt=now-120, expiresAt=now+3600)
    manifest = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = subprocess.run(("openssl", "dgst", "-sha256", "-sign", str(manifest_key)),
                         input=manifest, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         check=True, timeout=15).stdout
    if tamper == "manifest":
        # Still valid and schema-matching JSON, but not the authenticated bytes.
        manifest += b"\n"
    if tamper == "apk":
        # APK digest fails even if the altered bytes are parseable.
        raw += b"intentionally altered after signing"
    with zipfile.ZipFile(work / name, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("luna-manifest.json", manifest)
        z.writestr("luna-manifest.sig", sig)
        z.writestr("Luna.apk", raw)


def verify_gate(sdk, platform, work, signer, wrong_signer):
    raw = apk(sdk, platform, work, "gate-reference", "org.luna.installer", 7, "0.7",
              launcher=True)
    signed = sign(sdk, raw, work / "gate-signed.apk", signer)
    wrong = sign(sdk, raw, work / "gate-wrong-signer.apk", wrong_signer)
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    pin = fingerprint(sdk, signed)
    gate_script = pathlib.Path(__file__).with_name("verify_installer_apk.py")
    def check(sample, expected_success, *, version=7, reviewed=digest, expected_marker=None):
        proc = subprocess.run([sys.executable, str(gate_script), "--signed", str(sample),
                               "--unsigned", str(raw), "--unsigned-sha256", reviewed,
                               "--signer-fingerprint", pin, "--version-code", str(version),
                               "--version-name", "0.7", "--sdk-bin", str(sdk)],
                              text=True, capture_output=True, timeout=120)
        if expected_success:
            if proc.returncode:
                raise RuntimeError(proc.stderr)
            report = json.loads(proc.stdout)
            assert report["apkSha256"] == hashlib.sha256(sample.read_bytes()).hexdigest()
            assert report["signatureVerifiedAtApi"] == 35
        elif proc.returncode != 2 or (expected_marker and expected_marker not in proc.stderr):
            raise RuntimeError("negative release gate gave unexpected result: " + proc.stderr[:400])
    check(signed, True)
    check(wrong, False, expected_marker="trusted APK signer")
    check(raw, False)
    check(signed, False, version=8, expected_marker="package/version")
    check(signed, False, reviewed="0"*64, expected_marker="digest mismatch")
    print("luna_gate_real_sdk_signed_unsigned_wrong_signer_and_version=PASS", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    parser.add_argument("--platform", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    p = parser.parse_args()
    p.output.mkdir(mode=0o700, exist_ok=False)
    os.umask(0o077)
    payload = key(p.output, "qa-fixture-signer")
    wrong = key(p.output, "qa-wrong-fixture-signer")
    verify_gate(p.sdk, p.platform, p.output, payload, wrong)
    a = apk(p.sdk, p.platform, p.output, "fixture-1", FIXTURE, 1, "1.0")
    b = apk(p.sdk, p.platform, p.output, "fixture-2", FIXTURE, 2, "1.0.1")
    a_signed = sign(p.sdk, a, p.output / "fixture-1.apk", payload)
    b_signed = sign(p.sdk, b, p.output / "fixture-2.apk", payload)
    wrong_signed = sign(p.sdk, b, p.output / "fixture-wrong.apk", wrong)
    manifest_key = p.output / "qa-manifest-signing.pem"
    invoke("openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
           "-out", manifest_key)
    import base64
    pub = invoke("openssl", "pkey", "-in", manifest_key, "-pubout", "-outform", "DER")
    (p.output / "spki.b64").write_bytes(base64.b64encode(pub))
    (p.output / "fingerprint.txt").write_text(fingerprint(p.sdk, a_signed), encoding="utf-8")
    bundle(p.output, "LunaQA01-fresh.zip", a_signed, 1, "1.0", manifest_key)
    bundle(p.output, "LunaQA02-update.zip", b_signed, 2, "1.0.1", manifest_key)
    bundle(p.output, "LunaQA03-manifest.zip", b_signed, 2, "1.0.1", manifest_key,
           tamper="manifest")
    bundle(p.output, "LunaQA04-wrong-cert.zip", wrong_signed, 2, "1.0.1", manifest_key)
    bundle(p.output, "LunaQA05-unsigned.zip", b, 2, "1.0.1", manifest_key)
    bundle(p.output, "LunaQA06-hash.zip", b_signed, 2, "1.0.1", manifest_key, tamper="apk")
    # Keys are disposable, never uploaded. Stop retaining them as soon as possible.
    for path in (payload[0], wrong[0], manifest_key):
        path.unlink()


if __name__ == "__main__":
    main()
