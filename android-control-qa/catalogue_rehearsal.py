#!/usr/bin/env python3
"""Android 15 real loopback-catalog → Installer → Control consent and history rehearsal."""
import argparse
import pathlib
import re
import subprocess
import sqlite3
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from ui_rehearsal import APP, SYSTEM_INSTALL, adb, click, find, label, launch, need, snapshot, tap
from installer_upgrade import activity, expect, installed_version, signing_cert, source_allowed

CONTROL = "org.luna.control"


def control_version():
    result = adb("shell", "dumpsys", "package", CONTROL)
    m = re.search(r"\bversionCode=(\d+)", result)
    return int(m[1]) if m else None


def control_signer(sdk):
    paths = adb("shell", "pm", "path", CONTROL).strip().splitlines()
    if len(paths) != 1 or not paths[0].startswith("package:/data/app/"):
        raise RuntimeError("Control must be one real Android-installed package")
    with tempfile.TemporaryDirectory(prefix="luna-qa-installed-control-") as work:
        file = pathlib.Path(work) / "base.apk"
        adb("pull", paths[0].removeprefix("package:"), str(file))
        response = subprocess.run((str(sdk / "apksigner"), "verify", "--print-certs",
                                   "--min-sdk-version", "35", "--max-sdk-version", "35", str(file)),
                                  check=True, capture_output=True, text=True, timeout=30).stdout
        match = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest:\s*([a-f0-9]{64})$",
                           response, re.I | re.M)
        if len(match) != 1:
            raise RuntimeError("Unexpected count of installed Control certificates")
        return match[0].lower()


def mode(fixture, value):
    out = fixture / "mode"
    tmp = fixture / "mode.next"
    tmp.write_text(value, encoding="utf-8")
    tmp.replace(out)


def fresh_catalog(app_activity):
    launch(app_activity, restart=True)
    click(("Catálogo",), {APP})
    click(("Consultar catálogo",), {APP})


def one_swipe():
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise RuntimeError("No disposable emulator display dimensions")
    width, height = map(int, sizes[-1])
    adb("shell", "input", "swipe", str(width//2), str(height*74//100),
        str(width//2), str(height*42//100), "350")


def get_offer(title):
    need(("Catálogo verificado.",), {APP}, prefix=True, timeout=30)
    observed_title = False
    for attempt in range(3):
        observed_title |= find((title,), {APP}, timeout=4) is not None
        go = find(("Descargar e instalar",), {APP}, timeout=4) if observed_title else None
        if go is not None:
            return go
        if attempt < 2:
            one_swipe()
    raise RuntimeError("Could not expose signed offer and enabled install action: " + title)


def find_history_entry(title):
    for attempt in range(3):
        node = find((title,), {APP}, timeout=6)
        if node is not None:
            return
        if attempt < 2:
            one_swipe()
    need((title,), {APP}, timeout=8)

def control_text_contains(fragment):
    return any(fragment in label(n) for n in snapshot() if n.get("package") == CONTROL)


def control_rows(query):
    relative = "databases/control_evidence.sqlite"
    with tempfile.TemporaryDirectory(prefix="control-evidence-readonly-") as work:
        local = pathlib.Path(work) / "control_evidence.sqlite"
        for suffix in ("", "-wal"):
            p = subprocess.run(("adb", "exec-out", "run-as", CONTROL, "cat", relative + suffix),
                               capture_output=True, timeout=15)
            if p.returncode == 0 and p.stdout and (suffix or p.stdout.startswith(b"SQLite format 3\0")):
                pathlib.Path(str(local) + suffix).write_bytes(p.stdout)
        if not local.exists():
            return []
        with sqlite3.connect(local.as_uri() + "?mode=ro", uri=True) as db:
            return db.execute(query).fetchall()


def control_history_success():
    rows = control_rows("SELECT id,source,title,detail FROM events WHERE kind='installation'")
    if len(rows) != 1:
        raise RuntimeError("Expected one genuine installation result in Control SQLite")
    ident, source, title, detail = rows[0]
    if (not re.fullmatch(r"Installer:installer-[1-9][0-9]*", ident) or source != "Installer" or title != "Instalación completada"
            or not detail.startswith("LUNA Control") or "Android confirmó el paquete instalado" not in detail):
        raise RuntimeError("Unexpected synthetic Control SQLite evidence: " + repr(rows))
    return rows[0]


def no_offer_and_no_install():
    if find(("Descargar e instalar",), {APP}, timeout=4) is not None or control_version() is not None:
        raise RuntimeError("Untrusted catalog exposed a Control offer or installed it")
    if find(("Install",), SYSTEM_INSTALL, timeout=3) is not None:
        raise RuntimeError("Untrusted catalog reached native Android consent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=pathlib.Path, required=True)
    parser.add_argument("--installer-fingerprint", required=True)
    parser.add_argument("--control-fingerprint", required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    parser.add_argument("--wrong-client-apk", type=pathlib.Path, required=True)
    parser.add_argument("--provider-only", action="store_true")
    a = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the isolated Android 15 emulator")
    if installed_version() != 4 or signing_cert(a.sdk) != a.installer_fingerprint or control_version() is not None:
        raise RuntimeError("Unexpected v1.1.2 QA Installer identity or any preinstalled Control")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    # Equivalent to the prior Android source permission, never consent to a package.
    adb("shell", "cmd", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    expect(source_allowed, "Synthetic existing Installer source grant could not be applied")

    app = activity()
    if not a.provider_only:
        mode(a.fixtures, "bad-signature")
        fresh_catalog(app)
        need(("La firma del catálogo no es válida.",), {APP}, timeout=30)
        no_offer_and_no_install()
        print("luna_control_catalog_bad_v3_signature_cannot_fallback_or_offer_install=PASS", flush=True)

        mode(a.fixtures, "wrong-package")
        fresh_catalog(app)
        need(("La entrada del catálogo no coincide con la política de seguridad.",), {APP}, timeout=30)
        no_offer_and_no_install()
        print("luna_control_catalog_authentic_wrong_package_rejected=PASS", flush=True)

        mode(a.fixtures, "wrong-cert")
        fresh_catalog(app)
        tap(get_offer("LUNA Control QA"))
        need(("Descarga rechazada: El identificador, versión o certificado del APK no coincide.",),
             {APP}, timeout=50)
        if find(("Install",), SYSTEM_INSTALL, timeout=4) is not None or control_version() is not None:
            raise RuntimeError("APK with valid digest but wrong APK certificate reached native installation")
        print("luna_control_catalog_authentic_metadata_wrong_certificate_rejected=PASS", flush=True)

        mode(a.fixtures, "wrong-hash")
        fresh_catalog(app)
        tap(get_offer("LUNA Control QA"))
        need(("Descarga rechazada: El tamaño o la huella SHA-256 del APK no coincide.",), {APP}, timeout=50)
        if find(("Install",), SYSTEM_INSTALL, timeout=4) is not None or control_version() is not None:
            raise RuntimeError("APK with changed exact-size bytes reached native installation")
        print("luna_control_catalog_authenticated_same_size_wrong_digest_rejected=PASS", flush=True)

    mode(a.fixtures, "valid")
    fresh_catalog(app)
    tap(get_offer("LUNA Control QA"))
    prompt = find(("Install",), SYSTEM_INSTALL, timeout=34)
    if prompt is None:
        click(("Abrir confirmación",), {APP})
        prompt = need(("Install",), SYSTEM_INSTALL, timeout=25)
    if control_version() is not None:
        raise RuntimeError("Control installed before genuine user consent")
    tap(prompt)
    expect(lambda: control_version() == 1, "Native Installer did not install Control code 1", 40)
    if control_signer(a.sdk) != a.control_fingerprint:
        raise RuntimeError("Actual installed Control APK did not use authorized disposable certificate")
    if installed_version() != 4 or signing_cert(a.sdk) != a.installer_fingerprint:
        raise RuntimeError("Existing Installer package or sign identity changed")
    print("luna_control_signed_native_install_from_catalog_keeps_installer_identity=PASS", flush=True)
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    from installer_upgrade import notification_granted
    def completion_notice():
        report = adb("shell", "dumpsys", "notification", "--noredact")
        return ("Instalación finalizada" in report and
                bool(re.search(r"NotificationRecord[^\n]*pkg=org\.luna\.installer(?: |\))", report))
                and notification_granted())

    expect(completion_notice, "Android notification manager lacks real Installer completion notice", 30)
    print("luna_control_catalog_android_completion_notification=PASS", flush=True)

    launch(app, restart=True)
    click(("Historial",), {APP})
    find_history_entry("Instalado · 1.0.0")
    print("luna_control_catalog_install_history_persists_after_installer_restart=PASS", flush=True)

    denied = subprocess.run(("adb", "shell", "content", "query", "--uri",
                             "content://org.luna.installer.controlhistory/events", "--user", "0"),
                            capture_output=True, text=True, timeout=25)
    denial = denied.stdout + denied.stderr
    if "SecurityException" not in denial or "Row:" in denial:
        raise RuntimeError("Unauthorized caller did not trigger a no-data SecurityException")
    print("luna_control_provider_rejects_unauthorized_client_without_rows=PASS", flush=True)

    activity_info = adb("shell", "cmd", "package", "resolve-activity", "--brief", CONTROL)
    control_activity = next(x for x in activity_info.splitlines() if x.startswith(CONTROL + "/"))
    adb("shell", "am", "start", "-W", "-n", control_activity)
    click(("Leer historial de Installer",), {CONTROL})
    click(("Actividad",), {CONTROL})
    click(("Installer",), {CONTROL})
    need(("Instalación completada",), {CONTROL}, prefix=True, timeout=22)
    control_row = control_history_success()
    print("luna_control_reads_authentic_redacted_installer_history=PASS", flush=True)
    adb("shell", "am", "force-stop", CONTROL)
    adb("shell", "am", "start", "-W", "-n", control_activity)
    click(("Actividad",), {CONTROL})
    need(("Instalación completada",), {CONTROL}, prefix=True, timeout=22)
    if control_history_success() != control_row:
        raise RuntimeError("Imported row not preserved across real process restart")
    print("luna_control_reads_authentic_installer_outcome_and_keeps_after_restart=PASS", flush=True)

    # Replace only the synthetic Control client after the positive proof; never touch Installer.
    adb("uninstall", CONTROL)
    adb("install", "--no-incremental", str(a.wrong_client_apk))
    if control_version() != 1 or control_signer(a.sdk) == a.control_fingerprint:
        raise RuntimeError("The negative client must have the same package and a different actual signer")
    adb("shell", "am", "start", "-W", "-n", control_activity)
    click(("Leer historial de Installer",), {CONTROL})
    expect(lambda: any("Installer no autorizó el certificado de Control." in detail for (detail,) in
                       control_rows("SELECT detail FROM sources WHERE name='Installer'")),
           "Same package wrong-signature client did not record explicit provider rejection", 30)
    click(("Actividad",), {CONTROL})
    if find(("Instalación completada",), {CONTROL}, prefix=True, timeout=4):
        raise RuntimeError("Same package, different certificate obtained protected history")
    if installed_version() != 4 or signing_cert(a.sdk) != a.installer_fingerprint:
        raise RuntimeError("Installer identity unexpectedly changed during negative client test")
    print("luna_control_provider_rejects_same_package_with_wrong_signer=PASS", flush=True)


if __name__ == "__main__":
    main()
