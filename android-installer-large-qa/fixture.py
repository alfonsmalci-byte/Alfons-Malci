#!/usr/bin/env python3
"""Isolated test APK, signed catalogue and loopback TLS. Never publishes or uses release trust."""
import hashlib
import http.server
import json
import pathlib
import re
import shutil
import socket
import ssl
import subprocess
import sys
import time
import zipfile

CUT = 20 * 1024 * 1024
BASE = "/alfonsmalci-byte/Alfons-Malci/releases/download/"
APK = BASE + "qa-large-core/Luna.apk"
CAT = BASE + "luna-catalog-v4/luna-catalog-v4."
LUNA_PIN = "32e93418e0026ebf80b5a80dced3cb7a165d47b91a1e19b4b99f38697ae5bc88"

def overlay(root, project):
    from catalog_fixture import apply_overlay, require_sub
    assert project.resolve() != pathlib.Path("android-installer").resolve()
    apply_overlay(project, root, (root / "installer.sha").read_text().strip())
    kt = project / "app/src/main/java/org/luna/installer/TrustedCatalog.kt"
    s = kt.read_text(encoding="utf-8")
    s = require_sub(s, "for (schema in 3 downTo 1)",
                    "for (schema in (if (BuildConfig.DEBUG) 4 else 3) downTo 1)")
    old = "{ offset -> CatalogBoundTransport(ctx, url, release.size).resume(offset) }"
    # Prove Android TLS, private restart and PackageInstaller, not ConnectivityManager
    # handover. The emulator has no egress, and only this exact QA URI gets a test route.
    new = """{ offset ->
                if (BuildConfig.DEBUG && url.host == "127.0.0.1" &&
                    url.port == 8443 && url.scheme == "https") {
                    CatalogHttpsTransport(url, release.size,
                        { !File(ctx.cacheDir, "qa-metered").exists() },
                        { candidate -> candidate.toURL().openConnection(java.net.Proxy.NO_PROXY) as HttpsURLConnection },
                        { candidate, _, _ -> candidate == url }).resume(offset)
                } else CatalogBoundTransport(ctx, url, release.size).resume(offset)
            }"""
    kt.write_text(require_sub(s, old, new), encoding="utf-8")
    pin = project / "app/src/main/java/org/luna/installer/ManifestVerifier.kt"
    cert = (root / "luna.sha").read_text().strip()
    if not re.fullmatch(r"[a-f0-9]{64}", cert) or cert == LUNA_PIN:
        raise RuntimeError("Not a disposable Luna key")
    pin.write_text(require_sub(pin.read_text(encoding="utf-8"), LUNA_PIN, cert), encoding="utf-8")

def payload(root):
    # One stored asset forces actual disk and network I/O past the 96 MiB cutoff.
    block = bytes(range(251)) * 4177
    with zipfile.ZipFile(root / "payload-base.apk", "a", compression=zipfile.ZIP_STORED) as archive:
        with archive.open("assets/qa-fixture.bin", "w") as out:
            for _ in range(100):
                out.write(block)

def catalogue(root):
    size = (root / "Luna.apk").stat().st_size
    real = (root / "core-real.pin").is_file()
    if real:
        assert 480 * 1024**2 < size <= 512 * 1024**2
    else:
        assert 96 * 1024**2 < size < 110 * 1024**2
    with (root / "Luna.apk").open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    def row(id_, title, pkg, code, version, tag, asset, n, digest):
        return dict(id=id_, title=title, packageName=pkg, versionCode=code, versionName=version,
                    apkSha256=digest, apkSize=n, tag=tag, asset=asset)
    entries = [row("luna", "Luna grande QA", "org.luna.autonoma", 6, "1.3.0-cognitive-test" if real else "1.3.0-qa",
                   "qa-large-core", "Luna.apk", size, sha)]
    for id_, title, code, version in (("installer", "Installer", 4, "1.1.2"),
                                      ("files", "Files", 1, "1.0.0"), ("control", "Control", 1, "1.0.0")):
        entries.append(row(id_, title + " metadatos QA", "org.luna." + id_, code, version,
                           "qa-no-artifact", "LUNA-" + title + ".apk", 1024, "a" * 64))
    now = int(time.time())
    data = json.dumps(dict(schema=4, issuedAt=now-60, expiresAt=now+3600, entries=entries),
                      separators=(",", ":")).encode()
    sig = subprocess.run(("openssl", "dgst", "-sha256", "-sign", str(root / "catalog-key.pem")),
                         input=data, capture_output=True, check=True, timeout=15).stdout
    (root / "cat.json").write_bytes(data)
    (root / "cat.sig").write_bytes(sig)
    (root / "catalog-key.pem").unlink()

def serve(root):
    src = root / "Luna.apk"
    size = src.stat().st_size
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path in {CAT+"json", CAT+"sig"}:
                body = (root / ("cat.json" if self.path.endswith("json") else "cat.sig")).read_bytes()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path != APK:
                self.send_error(404)
                return
            header = self.headers.get("Range")
            status = 200
            start = 0
            limit = size
            if header:
                match = re.fullmatch(r"bytes=([0-9]+)-", header)
                if not match or not 1 <= int(match[1]) < size:
                    self.send_error(416)
                    return
                start = int(match[1])
                status = 206
            elif not self.server.interrupted:
                self.server.interrupted = True
                limit = CUT
            self.send_response(status)
            self.send_header("Content-Length", str(size-start))
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{size-1}/{size}")
            self.end_headers()
            print(f"luna_large_response={status}:{start}:{limit}", flush=True)
            with src.open("rb") as body:
                body.seek(start)
                left = limit-start
                while left:
                    block = body.read(min(left, 65536))
                    if not block:
                        raise IOError("Unexpected EOF")
                    self.wfile.write(block)
                    left -= len(block)
                self.wfile.flush()
            if limit != size:
                self.connection.shutdown(socket.SHUT_RDWR)
                self.close_connection = True

    # Serial HTTP fixture, one exact allowed payload and two signed metadata files.
    server = http.server.HTTPServer(("127.0.0.1", 8443), Handler)
    server.interrupted = False
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(root / "tls.pem", root / "tls.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    print("luna_large_tls_ready", flush=True)
    server.serve_forever()

if __name__ == "__main__":
    cmd = sys.argv[1]
    root = pathlib.Path(sys.argv[2])
    if cmd == "overlay":
        overlay(root, pathlib.Path(sys.argv[3]))
    else:
        {"payload": payload, "catalogue": catalogue, "serve": serve}[cmd](root)
