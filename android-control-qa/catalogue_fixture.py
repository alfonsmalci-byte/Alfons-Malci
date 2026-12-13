#!/usr/bin/env python3
"""Disposable v3 signed catalog test endpoint for an exact Control APK payload."""
import argparse
import hashlib
import http.server
import json
import pathlib
import re
import ssl
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from catalog_fixture import apply_overlay, require_sub

PREFIX = "/alfonsmalci-byte/Alfons-Malci/releases/download/"
V1 = PREFIX + "luna-catalog-v1/luna-catalog-v1"
V3 = PREFIX + "luna-catalog-v3/luna-catalog-v3"
APK = PREFIX + "qa-luna-control/LUNA-Control.apk"


def overlay(project, directory, installer, control):
    if not re.fullmatch(r"[a-f0-9]{64}", control):
        raise RuntimeError("Bad disposable Control signer SHA-256 pin")
    apply_overlay(project, directory, installer)
    kt = project / "app/src/main/java/org/luna/installer/TrustedCatalog.kt"
    value = kt.read_text(encoding="utf-8")
    value = require_sub(value, 'f39616e153527a65d445184ee28c129d8801147721b66cd054a32bb4558b9060', control)
    kt.write_text(value, encoding="utf-8")


def control_overlay(project, fingerprint):
    if not re.fullmatch(r"[a-f0-9]{64}", fingerprint):
        raise RuntimeError("Bad disposable Installer certificate")
    original = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"
    matching = []
    for path in (project / "app/src/main").rglob("*.kt"):
        source = path.read_text(encoding="utf-8")
        if original in source:
            matching.append((path, source))
    if len(matching) != 1:
        raise RuntimeError("Expected one pinned Installer history certificate in Control source")
    path, source = matching[0]
    path.write_text(require_sub(source, original, fingerprint), encoding="utf-8")
    settings = project / "settings.gradle.kts"
    source = settings.read_text(encoding="utf-8")
    if "mavenCentral()" in source:
        settings.write_text(source.replace("mavenCentral()",
                            'maven { url = uri("https://maven-central.storage-download.googleapis.com/maven2/") }'),
                            encoding="utf-8")


def contents(directory, good, wrong):
    good_body, bad_body = good.read_bytes(), wrong.read_bytes()
    if not 1000 < len(good_body) < 96*1024*1024 or not 1000 < len(bad_body) < 96*1024*1024:
        raise RuntimeError("Unexpected Control APK size")
    now = int(time.time())
    def catalog(schema, entry):
        return json.dumps({"schema": schema, "issuedAt": now-60, "expiresAt": now+3600, "entries": [entry]},
                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    def file_entry(payload):
        return {"id": "control", "title": "LUNA Control QA", "packageName": "org.luna.control", "versionCode": 1,
                "versionName": "1.0.0", "apkSha256": hashlib.sha256(payload).hexdigest(),
                "apkSize": len(payload), "tag": "qa-luna-control", "asset": "LUNA-Control.apk"}
    legacy = {"id": "installer", "title": "Installer compatibilidad v1 QA", "packageName": "org.luna.installer",
              "versionCode": 4, "versionName": "1.1.2", "apkSha256": hashlib.sha256(good_body).hexdigest(),
              "apkSize": len(good_body), "tag": "qa-legacy-metadata-only", "asset": "LUNA-Installer.apk"}
    cases = {"legacy": catalog(1, legacy), "valid": catalog(3, file_entry(good_body)),
             "wrong-package": catalog(3, {**file_entry(good_body), "packageName": "org.luna.installer"}),
             "wrong-cert": catalog(3, file_entry(bad_body)), "wrong-hash": catalog(3, file_entry(good_body))}
    key = directory / "catalog-key.pem"
    for name, body in cases.items():
        sig = subprocess.run(("openssl", "dgst", "-sha256", "-sign", str(key)), check=True,
                             input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15).stdout
        (directory / (name + ".json")).write_bytes(body)
        (directory / (name + ".sig")).write_bytes(sig)
    key.unlink()
    (directory / "right.apk").write_bytes(good_body)
    (directory / "wrong.apk").write_bytes(bad_body)
    (directory / "mode").write_text("legacy", encoding="utf-8")


def serve(directory):
    def get(name):
        return (directory / name).read_bytes()
    payloads = {n: (get(n + ".json"), get(n + ".sig"))
                for n in ("legacy", "valid", "wrong-package", "wrong-cert", "wrong-hash")}
    apks = {"valid": get("right.apk"), "wrong-cert": get("wrong.apk"),
            "wrong-hash": get("right.apk")[:-1] + bytes((get("right.apk")[-1] ^ 1,))}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            mode = (directory / "mode").read_text(encoding="utf-8").strip()
            if mode not in {"legacy", "bad-signature", "wrong-package", "wrong-cert", "wrong-hash", "valid"}:
                self.send_error(503)
                return
            print(f"luna_control_catalog_request={mode}:{self.path.rsplit('/',1)[1]}", flush=True)
            index_kind, signature_kind = "application/json", "application/octet-stream"
            if self.path == V1 + ".json":
                data, kind = payloads["legacy"][0], index_kind
            elif self.path == V1 + ".sig":
                data, kind = payloads["legacy"][1], signature_kind
            elif self.path in {V3 + ".json", V3 + ".sig"} and mode != "legacy":
                json_body, signature = payloads["valid" if mode == "bad-signature" else mode]
                if mode == "bad-signature":
                    signature = signature[:-1] + bytes((signature[-1] ^ 1,))
                if self.path.endswith(".json"):
                    data, kind = json_body, index_kind
                else:
                    data, kind = signature, signature_kind
            elif self.path == APK and mode in apks:
                data, kind = apks[mode], "application/vnd.android.package-archive"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, fmt, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Handler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(directory / "tls.pem", directory / "tls.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    print("luna_control_catalog_tls_ready", flush=True)
    server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=pathlib.Path)
    parser.add_argument("--fixtures", type=pathlib.Path)
    parser.add_argument("--installer-fingerprint")
    parser.add_argument("--control-fingerprint")
    parser.add_argument("--good", type=pathlib.Path)
    parser.add_argument("--wrong", type=pathlib.Path)
    parser.add_argument("mode", choices=("overlay", "control-overlay", "contents", "serve"))
    a = parser.parse_args()
    if a.mode == "overlay":
        overlay(a.project, a.fixtures, a.installer_fingerprint, a.control_fingerprint)
    elif a.mode == "control-overlay":
        control_overlay(a.project, a.installer_fingerprint)
    elif a.mode == "contents":
        contents(a.fixtures, a.good, a.wrong)
    else:
        serve(a.fixtures)


if __name__ == "__main__":
    main()
