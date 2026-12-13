#!/usr/bin/env python3
"""Disposable loopback TLS and catalog fixtures. No production trust or signer."""
import argparse
import hashlib
import http.server
import json
import pathlib
import re
import ssl
import subprocess
import time
import xml.etree.ElementTree as ET

ORIGIN = "https://127.0.0.1:8443"
BASE_PATH = "/alfonsmalci-byte/Alfons-Malci/releases/download/"
INDEX = BASE_PATH + "luna-catalog-v1/luna-catalog-v1.json"
SIG = BASE_PATH + "luna-catalog-v1/luna-catalog-v1.sig"
APK = BASE_PATH + "qa-installer-1.1.1/LUNA-Installer.apk"
ANDROID = "http://schemas.android.com/apk/res/android"


def run(*args, **kwargs):
    return subprocess.run(tuple(map(str, args)), check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=60, **kwargs).stdout


def require_sub(text, old, new, count=1):
    if text.count(old) != count:
        raise RuntimeError(f"Unexpected reviewed source for QA overlay: {old}")
    return text.replace(old, new)


def apply_overlay(project, fixture, fingerprint):
    if not re.fullmatch(r"[a-f0-9]{64}", fingerprint):
        raise RuntimeError("Bad disposable signer SHA-256 pin")
    kt = project / "app/src/main/java/org/luna/installer/TrustedCatalog.kt"
    source = kt.read_text(encoding="utf-8")
    source = require_sub(source, "https://github.com/alfonsmalci-byte/Alfons-Malci/releases/",
                         ORIGIN + "/alfonsmalci-byte/Alfons-Malci/releases/")
    source = require_sub(source, 'host == "github.com" ->',
                         'host == "127.0.0.1" ->')
    source = require_sub(source, "url.port != -1", "url.port != 8443")
    source = require_sub(source, 'b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0',
                         fingerprint)
    kt.write_text(source, encoding="utf-8")

    libs = project / "settings.gradle.kts"
    content = libs.read_text(encoding="utf-8")
    libs.write_text(require_sub(content, "mavenCentral()",
                                'maven { url = uri("https://maven-central.storage-download.googleapis.com/maven2/") }',
                                2), encoding="utf-8")

    fixture.mkdir(mode=0o700, exist_ok=True)
    ca_pair = fixture / "ca.key", fixture / "ca.pem"
    tls_pair = fixture / "tls.key", fixture / "tls.pem"
    req = fixture / "tls.csr"
    ext = fixture / "tls.ext"
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
        "-subj", "/CN=Luna Installer local QA CA", "-keyout", ca_pair[0], "-out", ca_pair[1],
        "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign")
    run("openssl", "req", "-new", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=127.0.0.1",
        "-keyout", tls_pair[0], "-out", req)
    ext.write_text("subjectAltName=IP:127.0.0.1\nextendedKeyUsage=serverAuth"
                   "\nkeyUsage=digitalSignature,keyEncipherment\nbasicConstraints=critical,CA:FALSE\n",
                   encoding="utf-8")
    run("openssl", "x509", "-req", "-in", req, "-CA", ca_pair[1], "-CAkey", ca_pair[0],
        "-CAcreateserial", "-out", tls_pair[1], "-days", "2", "-extfile", ext)
    ca_pair[0].unlink()
    req.unlink()
    ext.unlink()

    test_dir = project / "app/src/debug"
    raw = test_dir / "res/raw"
    xml = test_dir / "res/xml"
    raw.mkdir(parents=True, exist_ok=True)
    xml.mkdir(parents=True, exist_ok=True)
    (raw / "luna_catalog_qa_ca.pem").write_bytes(ca_pair[1].read_bytes())
    (xml / "luna_catalog_qa_network.xml").write_text(
        """<network-security-config><debug-overrides><trust-anchors>
<certificates src="@raw/luna_catalog_qa_ca"/>
</trust-anchors></debug-overrides></network-security-config>
""", encoding="utf-8")
    manifest = test_dir / "AndroidManifest.xml"
    ET.register_namespace("android", ANDROID)
    doc = ET.parse(manifest)
    application = doc.getroot().find("application")
    if application is None:
        application = ET.SubElement(doc.getroot(), "application")
    if "{" + ANDROID + "}networkSecurityConfig" in application.attrib:
        raise RuntimeError("Unexpected pre-existing debug network-security config")
    application.attrib["{" + ANDROID + "}networkSecurityConfig"] = "@xml/luna_catalog_qa_network"
    doc.write(manifest, encoding="utf-8", xml_declaration=True)

    k = fixture / "catalog-key.pem"
    run("openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", k)
    pub = run("openssl", "pkey", "-in", k, "-pubout", "-outform", "DER")
    import base64
    (fixture / "spki.b64").write_bytes(base64.b64encode(pub))


def bump(project):
    conf = project / "app/build.gradle.kts"
    text = conf.read_text(encoding="utf-8")
    text = require_sub(text, 'versionCode = 2', 'versionCode = 3')
    text = require_sub(text, 'versionName = "1.1.0"', 'versionName = "1.1.1"')
    conf.write_text(text, encoding="utf-8")


def prepare_content(fixture, apk):
    body = apk.read_bytes()
    size = len(body)
    if not 1000 < size < 96*1024*1024:
        raise RuntimeError("Unexpected QA APK size")
    now = int(time.time())
    release = {
        "schema": 1, "issuedAt": now - 60, "expiresAt": now + 3600, "entries": [{
            "id": "installer", "title": "LUNA Installer QA", "packageName": "org.luna.installer",
            "versionCode": 3, "versionName": "1.1.1", "apkSha256": hashlib.sha256(body).hexdigest(),
            "apkSize": size, "tag": "qa-installer-1.1.1", "asset": "LUNA-Installer.apk",
        }],
    }
    manifest = json.dumps(release, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sig = subprocess.run(("openssl", "dgst", "-sha256", "-sign", str(fixture / "catalog-key.pem")),
                         input=manifest, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         check=True, timeout=15).stdout
    (fixture / "catalog-key.pem").unlink()
    (fixture / "catalog.json").write_bytes(manifest)
    (fixture / "catalog.sig").write_bytes(sig)
    (fixture / "payload.apk").write_bytes(body)
    (fixture / "mode").write_text("bad-signature", encoding="utf-8")


def serve(fixture):
    catalog = (fixture / "catalog.json").read_bytes()
    sig = (fixture / "catalog.sig").read_bytes()
    payload = (fixture / "payload.apk").read_bytes()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            mode = (fixture / "mode").read_text(encoding="utf-8").strip()
            if mode not in {"bad-signature", "bad-apk", "valid"}:
                self.send_error(503)
                return
            allowed = {
                INDEX: (catalog, "application/json"),
                SIG: ((sig[:-1] + bytes((sig[-1] ^ 1,))) if mode == "bad-signature" else sig,
                      "application/octet-stream"),
                APK: ((payload[:-1] + bytes((payload[-1] ^ 1,))) if mode == "bad-apk" else payload,
                      "application/vnd.android.package-archive"),
            }
            response = allowed.get(self.path)
            if response is None:
                self.send_error(404)
                return
            data, kind = response
            print(f"luna_catalog_qa_https_request={mode}:{self.path.rsplit('/',1)[1]}", flush=True)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, fmt, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Handler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(fixture / "tls.pem", fixture / "tls.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    print("luna_catalog_qa_tls_ready", flush=True)
    server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=pathlib.Path)
    parser.add_argument("--fixtures", type=pathlib.Path)
    parser.add_argument("--fingerprint")
    parser.add_argument("--apk", type=pathlib.Path)
    parser.add_argument("mode", choices=("overlay", "bump", "contents", "serve"))
    a = parser.parse_args()
    if a.mode == "overlay":
        apply_overlay(a.project, a.fixtures, a.fingerprint)
    elif a.mode == "bump":
        bump(a.project)
    elif a.mode == "contents":
        prepare_content(a.fixtures, a.apk)
    else:
        serve(a.fixtures)


if __name__ == "__main__":
    main()
