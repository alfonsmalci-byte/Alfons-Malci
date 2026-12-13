#!/usr/bin/env python3
"""Android 15 real loopback-catalog → Installer → Files consent and history rehearsal."""
import argparse
import pathlib
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from ui_rehearsal import APP, SYSTEM_INSTALL, adb, click, find, label, launch, need, snapshot, tap
from installer_upgrade import activity, expect, installed_version, signing_cert, source_allowed

FILES = "org.luna.files"


def files_version():
    result = adb("shell", "dumpsys", "package", FILES)
    m = re.search(r"\bversionCode=(\d+)", result)
    return int(m[1]) if m else None


def files_signer(sdk):
    paths = adb("shell", "pm", "path", FILES).strip().splitlines()
    if len(paths) != 1 or not paths[0].startswith("package:/data/app/"):
        raise RuntimeError("Files must be one real Android-installed package")
    with tempfile.TemporaryDirectory(prefix="luna-qa-installed-files-") as work:
        file = pathlib.Path(work) / "base.apk"
        adb("pull", paths[0].removeprefix("package:"), str(file))
        response = subprocess.run((str(sdk / "apksigner"), "verify", "--print-certs",
                                   "--min-sdk-version", "35", "--max-sdk-version", "35", str(file)),
                                  check=True, capture_output=True, text=True, timeout=30).stdout
        match = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest:\s*([a-f0-9]{64})$",
                           response, re.I | re.M)
        if len(match) != 1:
            raise RuntimeError("Unexpected count of installed Files certificates")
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

def no_offer_and_no_install():
    if find(("Descargar e instalar",), {APP}, timeout=4) is not None or files_version() is not None:
        raise RuntimeError("Untrusted catalog exposed a Files offer or installed it")
    if find(("Install",), SYSTEM_INSTALL, timeout=3) is not None:
        raise RuntimeError("Untrusted catalog reached native Android consent")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=pathlib.Path, required=True)
    parser.add_argument("--installer-fingerprint", required=True)
    parser.add_argument("--files-fingerprint", required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    a = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the isolated Android 15 emulator")
    if installed_version() != 3 or signing_cert(a.sdk) != a.installer_fingerprint or files_version() is not None:
        raise RuntimeError("Unexpected v1.1.1 QA Installer identity or any preinstalled Files")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    # Equivalent to the prior Android source permission, never consent to a package.
    adb("shell", "cmd", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    expect(source_allowed, "Synthetic existing Installer source grant could not be applied")

    app = activity()
    mode(a.fixtures, "legacy")
    fresh_catalog(app)
    get_offer("Installer compatibilidad v1 QA")
    if find(("LUNA Files QA",), {APP}, timeout=4) is not None:
        raise RuntimeError("Legacy schema1 fallback unexpectedly exposed Files")
    print("luna_files_catalog_v2_404_valid_v1_fallback_keeps_old_installer=PASS", flush=True)

    mode(a.fixtures, "bad-signature")
    fresh_catalog(app)
    need(("La firma del catálogo no es válida.",), {APP}, timeout=30)
    no_offer_and_no_install()
    print("luna_files_catalog_bad_v2_signature_cannot_fallback_or_offer_install=PASS", flush=True)

    mode(a.fixtures, "wrong-package")
    fresh_catalog(app)
    need(("La entrada del catálogo no coincide con la política de seguridad.",), {APP}, timeout=30)
    no_offer_and_no_install()
    print("luna_files_catalog_authentic_wrong_package_rejected=PASS", flush=True)

    mode(a.fixtures, "wrong-cert")
    fresh_catalog(app)
    tap(get_offer("LUNA Files QA"))
    need(("Descarga rechazada: El identificador, versión o certificado del APK no coincide.",),
         {APP}, timeout=50)
    if find(("Install",), SYSTEM_INSTALL, timeout=4) is not None or files_version() is not None:
        raise RuntimeError("APK with valid digest but wrong APK certificate reached native installation")
    print("luna_files_catalog_authentic_metadata_wrong_certificate_rejected=PASS", flush=True)

    mode(a.fixtures, "valid")
    fresh_catalog(app)
    tap(get_offer("LUNA Files QA"))
    prompt = find(("Install",), SYSTEM_INSTALL, timeout=34)
    if prompt is None:
        click(("Abrir confirmación",), {APP})
        prompt = need(("Install",), SYSTEM_INSTALL, timeout=25)
    if files_version() is not None:
        raise RuntimeError("Files installed before genuine user consent")
    tap(prompt)
    expect(lambda: files_version() == 1, "Native Installer did not install Files code 1", 40)
    if files_signer(a.sdk) != a.files_fingerprint:
        raise RuntimeError("Actual installed Files APK did not use authorized disposable certificate")
    if installed_version() != 3 or signing_cert(a.sdk) != a.installer_fingerprint:
        raise RuntimeError("Existing Installer package or sign identity changed")
    print("luna_files_signed_native_install_from_catalog_keeps_installer_identity=PASS", flush=True)
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    launch(app)
    click(("Historial",), {APP})
    find_history_entry("Instalado · 1.0.0")
    launch(app, restart=True)
    click(("Historial",), {APP})
    find_history_entry("Instalado · 1.0.0")
    rows = [label(n).strip() for n in snapshot() if n.get("package") == APP]
    if rows.count("Instalado · 1.0.0") != 1:
        raise RuntimeError("Expected one persisted genuine Files installation outcome")
    print("luna_files_catalog_installation_history_persists_after_installer_restart=PASS", flush=True)


if __name__ == "__main__":
    main()
