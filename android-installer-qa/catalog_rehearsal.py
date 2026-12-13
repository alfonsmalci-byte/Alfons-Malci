#!/usr/bin/env python3
"""Exercise local-HTTPS authenticated catalog and same-package self-update on Android 15 QA."""
import argparse
import pathlib
import re
import time

from installer_upgrade import activity, expect, installed_version, signing_cert, source_allowed
from ui_rehearsal import APP, SYSTEM_INSTALL, adb, click, find, label, launch, need, snapshot, tap


def package_version_and_cert(sdk, fingerprint, code):
    if installed_version() != code or signing_cert(sdk) != fingerprint:
        raise RuntimeError("Unexpected installed Installer version or certificate")


def mode(fixtures, value):
    path = fixtures / "mode"
    temp = fixtures / "mode.next"
    temp.write_text(value, encoding="utf-8")
    temp.replace(path)


def offer(app_activity):
    launch(app_activity, restart=True)
    click(("Catálogo",), {APP})
    click(("Consultar catálogo",), {APP})
    need(("Catálogo verificado.",), {APP}, prefix=True, timeout=30)
    avail = find(("Descargar e instalar",), {APP}, timeout=6)
    if avail is None:
        sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
        if not sizes:
            raise RuntimeError("No disposable emulator display dimensions")
        width, height = map(int, sizes[-1])
        adb("shell", "input", "swipe", str(width//2), str(height*72//100),
            str(width//2), str(height*41//100), "350")
        avail = need(("Descargar e instalar",), {APP})
    return avail


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=pathlib.Path, required=True)
    parser.add_argument("--fingerprint", required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    a = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on a disposable Android 15 emulator")
    package_version_and_cert(a.sdk, a.fingerprint, 2)
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    # Equivalent to the per-source setting previously granted by the owner.
    # This never accepts the update prompt; we tap native Update explicitly.
    adb("shell", "cmd", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    expect(source_allowed, "Synthetic existing install-source grant not applied")

    app_activity = activity()
    mode(a.fixtures, "bad-signature")
    launch(app_activity)
    click(("Catálogo",), {APP})
    click(("Consultar catálogo",), {APP})
    need(("La firma del catálogo no es válida.",), {APP}, timeout=28)
    if find(("Descargar e instalar",), {APP}, timeout=4) is not None:
        raise RuntimeError("Unauthenticated catalog displayed an enabled APK offer")
    print("luna_catalog_rejected_tampered_signature_before_download=PASS", flush=True)

    mode(a.fixtures, "bad-apk")
    tap(offer(app_activity))
    need(("Descarga rechazada: El tamaño o la huella SHA-256 del APK no coincide.",),
         {APP}, timeout=35)
    if find(("Update",), SYSTEM_INSTALL, timeout=4) is not None:
        raise RuntimeError("Tampered package reached Android consent")
    package_version_and_cert(a.sdk, a.fingerprint, 2)
    print("luna_catalog_rejected_tampered_apk_without_update=PASS", flush=True)

    mode(a.fixtures, "valid")
    tap(offer(app_activity))
    prompt = find(("Update",), SYSTEM_INSTALL, timeout=30)
    if prompt is None:
        click(("Abrir confirmación",), {APP})
        prompt = need(("Update",), SYSTEM_INSTALL)
    package_version_and_cert(a.sdk, a.fingerprint, 2)
    tap(prompt)
    expect(lambda: installed_version() == 3, "User-approved self-update failed to advance code", 32)
    package_version_and_cert(a.sdk, a.fingerprint, 3)
    print("luna_catalog_same_signer_native_self_update_2_to_3=PASS", flush=True)
    done = find(("Done",), SYSTEM_INSTALL, timeout=5)
    if done is not None:
        tap(done)
    launch(activity())
    click(("Historial",), {APP})
    need(("Actualizado · 1.1.1",), {APP}, timeout=30)
    launch(activity(), restart=True)
    click(("Historial",), {APP})
    need(("Actualizado · 1.1.1",), {APP})
    rows = [label(n).strip() for n in snapshot() if n.get("package") == APP]
    if rows.count("Actualizado · 1.1.1") != 1:
        raise RuntimeError("Expected one persisted self-update outcome")
    print("luna_catalog_self_update_result_persisted_after_restarting_installer=PASS", flush=True)


if __name__ == "__main__":
    main()
