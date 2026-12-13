#!/usr/bin/env python3
"""Disposable v2 signed catalog test endpoint for an exact Files APK payload."""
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
V2 = PREFIX + "luna-catalog-v2/luna-catalog-v2"
APK = PREFIX + "qa-luna-files/LUNA-Files.apk"


def overlay(project, directory, installer, files):
    if not re.fullmatch(r"[a-f0-9]{64}", files):
        raise RuntimeError("Bad disposable Files signer SHA-256 pin")
    apply_overlay(project, directory, installer)
    kt = project / "app/src/main/java/org/luna/installer/TrustedCatalog.kt"
    value = kt.read_text(encoding="utf-8")
    value = require_sub(value, 'caf2d3cdab23d77375f801dbd74cb72c30cab9f405a0ade42b4cc70562c52651', files)
    kt.write_text(value, encoding="utf-8")


def contents(directory, good, wrong):
    good_body, bad_body = good.read_bytes(), wrong.read_bytes()
    if not 1000 < len(good_body) < 96*1024*1024 or not 1000 < len(bad_body) < 96*1024*1024:
        raise RuntimeError("Unexpected Files APK size")
    now = int(time.time())
    def catalog(schema, entry):
        return json.dumps({"schema": schema, "issuedAt": now-60, "expiresAt": now+3600, "entries": [entry]},
                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    def file_entry(payload):
        return {"id": "files", "title": "LUNA Files QA", "packageName": "org.luna.files", "versionCode": 1,
                "versionName": "1.0.0", "apkSha256": hashlib.sha256(payload).hexdigest(),
                "apkSize": len(payload), "tag": "qa-luna-files", "asset": "LUNA-Files.apk"}
    legacy = {"id": "installer", "title": "Installer compatibilidad v1 QA", "packageName": "org.luna.installer",
              "versionCode": 4, "versionName": "1.1.2", "apkSha256": hashlib.sha256(good_body).hexdigest(),
              "apkSize": len(good_body), "tag": "qa-legacy-metadata-only", "asset": "LUNA-Installer.apk"}
    cases = {"legacy": catalog(1, legacy), "valid": catalog(2, file_entry(good_body)),
             "wrong-package": catalog(2, {**file_entry(good_body), "packageName": "org.luna.installer"}),
             "wrong-cert": catalog(2, file_entry(bad_body))}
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
                for n in ("legacy", "valid", "wrong-package", "wrong-cert")}
    apks = {"valid": get("right.apk"), "wrong-cert": get("wrong.apk")}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            mode = (directory / "mode").read_text(encoding="utf-8").strip()
            if mode not in {"legacy", "bad-signature", "wrong-package", "wrong-cert", "valid"}:
                self.send_error(503)
                return
            print(f"luna_files_catalog_request={mode}:{self.path.rsplit('/',1)[1]}", flush=True)
            index_kind, signature_kind = "application/json", "application/octet-stream"
            if self.path == V1 + ".json":
                data, kind = payloads["legacy"][0], index_kind
            elif self.path == V1 + ".sig":
                data, kind = payloads["legacy"][1], signature_kind
            elif self.path in {V2 + ".json", V2 + ".sig"} and mode != "legacy":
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
    print("luna_files_catalog_tls_ready", flush=True)
    server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=pathlib.Path)
    parser.add_argument("--fixtures", type=pathlib.Path)
    parser.add_argument("--installer-fingerprint")
    parser.add_argument("--files-fingerprint")
    parser.add_argument("--good", type=pathlib.Path)
    parser.add_argument("--wrong", type=pathlib.Path)
    parser.add_argument("mode", choices=("overlay", "contents", "serve"))
    a = parser.parse_args()
    if a.mode == "overlay":
        overlay(a.project, a.fixtures, a.installer_fingerprint, a.files_fingerprint)
    elif a.mode == "contents":
        contents(a.fixtures, a.good, a.wrong)
    else:
        serve(a.fixtures)


if __name__ == "__main__":
    main()
