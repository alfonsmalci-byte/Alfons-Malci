#!/usr/bin/env python3
"""Exercise signed sample catalogs with the existing Installer UI; no external endpoint."""
import argparse
import hashlib
import http.server
import json
import pathlib
import re
import shutil
import socket
import ssl
import threading
import subprocess
import time

PREFIX = "/alfonsmalci-byte/Alfons-Malci/releases/download/"
APK_URL = PREFIX + "qa-installer-bridge/LUNA-Installer.apk"
RECOVERY_URL = PREFIX + "qa-installer-recovery/LUNA-Installer.apk"
CORE_URL = PREFIX + "qa-bridge-core-132/Luna.apk"
CUT = 20 * 1024**2
LEGACY_LIMIT = 96 * 1024**2
CORE_LIMIT = 512 * 1024**2
ACTUAL_PIN = "b4583044dc7372b2adfa504ac1ce87b6c03dfa0741628cbeb93a2ae369baf9e0"


def overlay(fixture, baseline, candidate, pin):
    from catalog_fixture import apply_overlay, require_sub

    apply_overlay(baseline, fixture, pin)
    if not re.fullmatch(r"[a-f0-9]{64}", pin):
        raise RuntimeError("Not a disposable fingerprint")
    kt = candidate / "app/src/main/java/org/luna/installer/TrustedCatalog.kt"
    s = kt.read_text(encoding="utf-8")
    for old, new in [
        ("https://github.com/alfonsmalci-byte/Alfons-Malci/releases/",
         "https://127.0.0.1:8443/alfonsmalci-byte/Alfons-Malci/releases/"),
        ('host == "github.com" ->', 'host == "127.0.0.1" ->'),
        ("url.port != -1", "url.port != 8443"),
        (ACTUAL_PIN, pin),
    ]:
        s = require_sub(s, old, new)
    kt.write_text(s, encoding="utf-8")
    before = baseline / "app/src/debug"
    after = candidate / "app/src/debug"
    for name in ("AndroidManifest.xml", "res/raw/luna_catalog_qa_ca.pem", "res/xml/luna_catalog_qa_network.xml"):
        src, dst = before / name, after / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and name != "AndroidManifest.xml":
            raise RuntimeError("Unexpected existing TLS debug fixture")
        shutil.copyfile(src, dst)


def core_offer(fixture):
    """Build the v4-only test row from the actual fixture, not declared metadata.

    The caller must independently verify package, version and signer with
    verify_signed_pair.py before staging the disposable file.
    """
    apk = fixture / "Luna.apk"
    if apk.is_symlink() or not apk.is_file():
        raise ValueError("Missing disposable Luna APK")
    with apk.open("rb") as stream:
        size = apk.stat().st_size
        if not LEGACY_LIMIT < size <= CORE_LIMIT:
            raise ValueError("APK must exceed the v3 limit and fit the v4 Luna limit")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(id="luna", title="Luna Autónoma QA", packageName="org.luna.autonoma",
                versionCode=8, versionName="1.3.2", apkSize=size, asset="Luna.apk",
                tag="qa-bridge-core-132", apkSha256=digest)


def prepare(fixture, actual=False):
    apk = (fixture / "LUNA-Installer.apk").read_bytes()
    if not 1000 < len(apk) < 96*1024*1024:
        raise RuntimeError("Bridge test APK is outside v3 bounds")

    def row(ident, title, package, code, name, size, asset, tag, digest="1"*64):
        return dict(id=ident, title=title, packageName=package, versionCode=code, versionName=name,
                    apkSize=size, asset=asset, tag=tag, apkSha256=digest)

    common = [
        row("installer", "LUNA Installer Puente QA", "org.luna.installer", 5, "1.1.3-bridge-qa", len(apk),
            "LUNA-Installer.apk", "qa-installer-bridge", hashlib.sha256(apk).hexdigest()),
        row("files", "LUNA Files QA", "org.luna.files", 1, "1.0.0", 18204873,
            "LUNA-Files.apk", "qa-files-metadata-only"),
        row("control", "LUNA Control QA", "org.luna.control", 1, "1.0.0", 19078256,
            "LUNA-Control.apk", "qa-control-metadata-only"),
    ]
    metadata_only = row("luna", "Luna Autónoma QA", "org.luna.autonoma", 6, "1.3.0-cognitive-test", 513445678,
                        "Luna.apk", "qa-luna-metadata-only")
    if actual:
        metadata_only = core_offer(fixture)
    recovery = (fixture / "recovery.apk").read_bytes()
    if not 1000 < len(recovery) < 96*1024*1024:
        raise RuntimeError("Recovery test APK is outside v3 bounds")
    v6 = row("installer", "LUNA Installer Recuperación QA", "org.luna.installer", 6, "1.1.4-recovery-qa",
             len(recovery), "LUNA-Installer.apk", "qa-installer-recovery", hashlib.sha256(recovery).hexdigest())
    recovery_common = [v6] + common[1:]
    now = int(time.time())
    key = fixture / "catalog-key.pem"
    for schema, name, rows in [(3, "v3", common), (4, "v4", common + [metadata_only]),
                              (3, "recover-v3", recovery_common),
                              (4, "recover-v4", recovery_common + [metadata_only])]:
        payload = json.dumps(dict(schema=schema, issuedAt=now-120, expiresAt=now+3600, entries=rows),
                             ensure_ascii=False, separators=(",", ":")).encode()
        sig = subprocess.run(("openssl", "dgst", "-sha256", "-sign", str(key)), check=True, input=payload,
                             capture_output=True, timeout=15).stdout
        (fixture / f"{name}.json").write_bytes(payload)
        (fixture / f"{name}.sig").write_bytes(sig)
    key.unlink()
    (fixture / "mode").write_text("v4-present", encoding="utf-8")
    if actual:
        (fixture / "actual-core").write_text("1.3.2\n", encoding="utf-8")


def serve(fixture):
    actual = (fixture / "actual-core").is_file()
    core = fixture / "Luna.apk"
    size = core.stat().st_size if actual else 0
    cut_lock = threading.Lock()
    interrupted = False

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            mode = (fixture / "mode").read_text(encoding="utf-8").strip()
            leaf = self.path.rsplit("/", 1)[-1]
            print(f"luna_bridge_request={mode}:{leaf}", flush=True)
            if self.path == CORE_URL and mode == "v4-present" and actual:
                self.send_core()
                return
            data = None
            if self.path == APK_URL and mode == "v4-present":
                data = (fixture / "LUNA-Installer.apk").read_bytes()
            if self.path == RECOVERY_URL and mode == "recover":
                data = (fixture / "recovery.apk").read_bytes()
            for schema in (3, 4):
                if schema == 4 and mode == "v4-missing":
                    continue
                tag = f"luna-catalog-v{schema}"
                for ext in ("json", "sig"):
                    if self.path == PREFIX + f"{tag}/{tag}.{ext}":
                        if schema == 4 and ext == "sig" and mode == "v4-incomplete":
                            break
                        # Both v4 payloads are correctly signed, but GitHub can
                        # temporarily expose assets from two different releases.
                        mixed_signature = schema == 4 and ext == "sig" and mode == "v4-mixed-pair"
                        prefix = "recover-" if mode == "recover" or mixed_signature else ""
                        data = (fixture / f"{prefix}v{schema}.{ext}").read_bytes()
                        if schema == 4 and ext == "sig" and mode == "v4-invalid":
                            data = data[:-1] + bytes([data[-1] ^ 1])
            if data is None:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def send_core(self):
            nonlocal interrupted
            header = self.headers.get("Range")
            start, end, status = 0, size, 200
            if header is not None:
                match = re.fullmatch(r"bytes=([0-9]{1,10})-", header)
                if not match or not 1 <= int(match[1]) < size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                start, status = int(match[1]), 206
            else:
                with cut_lock:
                    if not interrupted:
                        interrupted = True
                        end = CUT
            self.send_response(status)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(size-start))
            if status == 206:
                self.send_header("Content-Range", f"bytes {start}-{size-1}/{size}")
            self.end_headers()
            print(f"luna_bridge_bytes={status}:{start}:{end}:{size}", flush=True)
            with core.open("rb") as source:
                source.seek(start)
                remaining = end-start
                while remaining:
                    data = source.read(min(remaining, 65536))
                    if not data:
                        raise IOError("Unexpected EOF of disposable APK")
                    self.wfile.write(data)
                    remaining -= len(data)
            if end != size:
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_RDWR)
                self.close_connection = True

        def log_message(self, fmt, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8443), Handler)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(fixture / "tls.pem", fixture / "tls.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    print("luna_bridge_tls_ready", flush=True)
    server.serve_forever()


def verify(fixture, sdk):
    from catalogue_rehearsal import fresh_catalog, get_offer, mode, one_swipe
    from installer_upgrade import (
        APP, ROOT, SYSTEM_INSTALL, activity, adb, expect, find, installed_version, need,
        notification_granted, seed_ui, signing_cert, source_allowed, sqlite_history, tap, work_schedule,
    )

    from ui_rehearsal import snapshot, label, limited_snapshot

    def approve_update(before_code, expected_code):
        def buttons():
            return [n for n in snapshot() if n.get("package") in SYSTEM_INSTALL
                    and label(n).strip().casefold() == "update"
                    and n.get("enabled") == "true" and n.get("clickable") == "true"]

        # Require the enabled native action in two consecutive accessibility trees.
        # This avoids tapping a text-only match or a button while the dialog settles.
        previous = None
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            options = buttons()
            if len(options) == 1:
                node = options[0]
                current = tuple(node.get(k) for k in ("package", "resource-id", "bounds"))
                if current == previous:
                    break
                previous = current
            else:
                previous = None
            time.sleep(0.35)
        else:
            raise RuntimeError("No stable clickable Android Update: " + repr(limited_snapshot()))
        if installed_version() != before_code:
            raise RuntimeError("Version changed before the native consent action")
        print(f"luna_bridge_native_consent={before_code}->{expected_code}:{current}", flush=True)
        tap(node)
        try:
            expect(lambda: installed_version() == expected_code, "Native update version did not advance", 60)
        except RuntimeError as err:
            android = adb("logcat", "-d", "-t", "2000", "-s", "PackageInstaller:V", "PackageInstallerSession:V",
                          "PackageManager:V", "InstallStart:V", "InstallInstalling:V", check=False)
            lines = [line for line in android.splitlines()
                     if re.search(r"org\.luna\.installer|INSTALL_FAILED|failure|session|confirm", line, re.I)]
            print("\n".join(lines[-30:]), flush=True)
            raise RuntimeError(f"Native update code {before_code}->{expected_code}, got {installed_version()}: "
                               + repr(limited_snapshot())) from err

    def exact_installed(name):
        paths = adb("shell", "pm", "path", APP).splitlines()
        if len(paths) != 1 or not re.fullmatch(r"package:/data/app/[A-Za-z0-9._~/=-]+/base[.]apk", paths[0]):
            raise RuntimeError("Expected one APK on the disposable emulator")
        if adb("shell", "sha256sum", paths[0][len("package:"):]).split()[0] != hashlib.sha256((fixture / name).read_bytes()).hexdigest():
            raise RuntimeError("The installed APK differs from the verified release fixture")
        print(f"luna_bridge_exact_installed={name}", flush=True)

    pin = (fixture / "installer-cert.txt").read_text().strip()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"
            or installed_version() != 4 or signing_cert(sdk) != pin):
        raise RuntimeError("Not the disposable signed Android 15 baseline")
    exact_installed("base.apk")
    adb("shell", "input", "keyevent", "82")
    for setting in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", setting, "0")
    adb("shell", "mkdir", "-p", ROOT)
    before = activity()
    seed_ui(before)
    rows = sqlite_history()
    if rows is None or len(rows) != 2 or work_schedule() != [(86_400_000,)]:
        raise RuntimeError("Expected the two seeded rows and the exact schedule before updating")

    log = fixture / "server.log"
    marker = "luna_bridge_request="
    def requests():
        return [s[len(marker):] for s in log.read_text().splitlines() if s.startswith(marker)]
    def require_since(count, expected):
        got = requests()[count:]
        if got != expected:
            raise RuntimeError(f"Unexpected sequence: {got!r} != {expected!r}")

    def check_offers(names):
        need(("Catálogo verificado.",), {APP}, prefix=True, timeout=30)
        unseen = set(names)
        for turn in range(5):
            for name in tuple(unseen):
                if find((name,), {APP}, timeout=1) is not None:
                    unseen.remove(name)
            if not unseen:
                return
            if turn < 4:
                one_swipe()
        raise RuntimeError("Missing authenticated catalog rows: " + repr(sorted(unseen)))

    v3 = ["luna-catalog-v3.json", "luna-catalog-v3.sig"]
    v4 = ["luna-catalog-v4.json", "luna-catalog-v4.sig"]
    companion = ["LUNA Files QA", "LUNA Control QA"]
    start = len(requests())
    fresh_catalog(before)
    tap(get_offer("LUNA Installer Puente QA"))
    need(("Update",), SYSTEM_INSTALL, timeout=40)
    require_since(start, ["v4-present:"+leaf for leaf in v3 + ["LUNA-Installer.apk"]])
    if installed_version() != 4:
        raise RuntimeError("Bridge installed before native confirmation")
    approve_update(4, 5)
    exact_installed("LUNA-Installer.apk")
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    if signing_cert(sdk) != pin or sqlite_history() != rows or not notification_granted() or not source_allowed():
        raise RuntimeError("Identity, private history or grants changed across the catalog update")
    print("luna_catalog_v3_native_consent_bridge_update=PASS", flush=True)

    for fixture_mode, sequence, names in [
        ("v4-missing", [v4[0]] + v3, companion),
        ("v4-present", v4, companion + ["Luna Autónoma QA"]),
        ("v4-invalid", v4, "La firma del catálogo no es válida."),
        ("v4-incomplete", v4, "Falta un archivo de la publicación oficial."),
        ("v4-mixed-pair", v4, "La firma del catálogo no es válida."),
        ("v4-present", v4, companion + ["Luna Autónoma QA"]),
    ]:
        mode(fixture, fixture_mode)
        start = len(requests())
        fresh_catalog(activity())
        if isinstance(names, str):
            need((names,), {APP}, prefix=True, timeout=30)
            if find(("Descargar e instalar",), {APP}, timeout=3) is not None:
                raise RuntimeError("Incomplete or invalid v4 exposed an offer")
        else:
            check_offers(names)
        require_since(start, [fixture_mode+":"+leaf for leaf in sequence])
    if sqlite_history() != rows or work_schedule() != [(86_400_000,)]:
        raise RuntimeError("Synthetic history or daily schedule lost after restart")
    print("luna_catalog_v4_absence_fallback_complete_companions_invalid_fail_closed=PASS", flush=True)

    if (fixture / "actual-core").is_file():
        from verify_actual_core import verify_actual_core
        verify_actual_core(fixture, sdk)
        if sqlite_history() != rows or not notification_granted() or not source_allowed():
            raise RuntimeError("Installer history or permissions changed after the Luna update")
        return

    # Serve a valid higher-code v3-only recovery through v4 while the bridge is
    # installed. Recovery needs a valid v4; an invalid v4 never silently falls back.
    mode(fixture, "recover")
    start = len(requests())
    fresh_catalog(activity())
    tap(get_offer("LUNA Installer Recuperación QA"))
    need(("Update",), SYSTEM_INSTALL, timeout=40)
    require_since(start, ["recover:"+leaf for leaf in v4 + ["LUNA-Installer.apk"]])
    if installed_version() != 5:
        raise RuntimeError("Recovery installed before native confirmation")
    approve_update(5, 6)
    exact_installed("recovery.apk")
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    if (signing_cert(sdk) != pin or sqlite_history() != rows or not notification_granted()
            or not source_allowed() or work_schedule() != [(86_400_000,)]):
        raise RuntimeError("Recovery changed identity, private history, preferences or permissions")

    start = len(requests())
    fresh_catalog(activity())
    check_offers(companion)
    require_since(start, ["recover:"+leaf for leaf in v3])
    print("luna_catalog_recovery_higher_code_same_signer_v3_behavior_preserved_state=PASS", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=("overlay", "prepare", "serve", "verify"))
    p.add_argument("fixture", type=pathlib.Path)
    p.add_argument("values", nargs="*")
    a = p.parse_args()
    if a.step == "overlay" and len(a.values) == 3:
        overlay(a.fixture, pathlib.Path(a.values[0]), pathlib.Path(a.values[1]), a.values[2])
    elif a.step == "prepare" and a.values in ([], ["actual-core"]):
        prepare(a.fixture, actual=bool(a.values))
    elif a.step == "serve" and not a.values:
        serve(a.fixture)
    elif a.step == "verify" and len(a.values) == 1:
        verify(a.fixture, pathlib.Path(a.values[0]))
    else:
        p.error("unexpected step argument count")
