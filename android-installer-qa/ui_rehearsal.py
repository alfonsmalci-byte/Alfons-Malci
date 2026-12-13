#!/usr/bin/env python3
"""System picker + genuine PackageInstaller consent QA. Emulator only."""
import argparse
import pathlib
import re
import sqlite3
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

APP = "org.luna.installer"
TARGET = APP + ".fixture"
UI = "/data/local/tmp/luna-installer-qa.xml"
SHARED = "/sdcard/Download/LunaControlQA"
DOCS = {"com.google.android.documentsui", "com.android.documentsui"}
SYSTEM_INSTALL = {"com.android.packageinstaller", "com.google.android.packageinstaller",
                  "com.android.permissioncontroller", "com.google.android.permissioncontroller",
                  "com.google.android.gms"}
CASES = ("LunaQA01-fresh.zip", "LunaQA02-update.zip", "LunaQA03-manifest.zip",
         "LunaQA04-wrong-cert.zip", "LunaQA05-unsigned.zip", "LunaQA06-hash.zip")


def adb(*args, check=True, timeout=30):
    p = subprocess.run(("adb", *args), check=False, capture_output=True,
                       text=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f"adb {args[0]}: {p.stderr.strip()} {p.stdout.strip()}")
    return p.stdout


def snapshot():
    if "dumped" not in adb("shell", "uiautomator", "dump", UI, check=False).lower():
        return []
    try:
        return list(ET.fromstring(adb("exec-out", "cat", UI)).iter("node"))
    except ET.ParseError:
        return []


def label(n):
    return n.get("text") or n.get("content-desc") or ""


def find(labels, packages, *, timeout=10, prefix=False):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for node in snapshot():
            if node.get("package") not in packages or node.get("enabled") == "false":
                continue
            t = label(node).strip().casefold()
            if any(t.startswith(s.casefold()) if prefix else t == s.casefold() for s in labels):
                return node
        time.sleep(0.35)
    return None


def limited_snapshot():
    return sorted({(n.get("package"), label(n)[:120]) for n in snapshot() if label(n)})[:45]


def need(labels, packages, *, timeout=24, prefix=False):
    n = find(labels, packages, timeout=timeout, prefix=prefix)
    if n is None:
        raise RuntimeError(f"Missing control {labels!r}; synthetic UI: {limited_snapshot()}")
    return n


def tap(node):
    rect = re.findall(r"\d+", node.get("bounds", ""))
    if len(rect) != 4:
        raise RuntimeError("No clickable bounds for node " + label(node))
    l, t, r, b = map(int, rect)
    if r <= l or b <= t:
        raise RuntimeError("Invisible node " + label(node))
    adb("shell", "input", "tap", str((l+r)//2), str((t+b)//2))


def click(labels, packages, *, timeout=24):
    tap(need(labels, packages, timeout=timeout))


def version():
    dump = adb("shell", "dumpsys", "package", TARGET)
    match = re.search(r"\bversionCode=(\d+)", dump)
    return int(match[1]) if match else None


def expect_version(wanted, timeout=28):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if version() == wanted:
            return
        time.sleep(0.4)
    raise RuntimeError(f"Package manager reports {version()}, expected {wanted}")


def launch(activity, *, restart=False):
    if restart:
        adb("shell", "am", "force-stop", APP)
    adb("shell", "am", "start", "-W", "-n", activity)


def visible_file(name):
    candidate = find((name,), DOCS, timeout=4)
    if candidate is not None:
        return candidate
    # In a short picker viewport the thumbnail of a ZIP may be visible while
    # its actual filename is offscreen. Never tap Preview in place of selecting it.
    list_icon = find(("List view",), DOCS, timeout=3)
    if list_icon is not None:
        tap(list_icon)
        candidate = find((name,), DOCS, timeout=4)
        if candidate is not None:
            return candidate
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise RuntimeError("Cannot determine disposable emulator display size")
    w, h = map(int, sizes[-1])
    for y_from, y_to in ((73, 43), (76, 44), (43, 76), (43, 76)):
        adb("shell", "input", "swipe", str(w//2), str(h*y_from//100),
            str(w//2), str(h*y_to//100), "350")
        candidate = find((name,), DOCS, timeout=4)
        if candidate is not None:
            return candidate
    return need((name,), DOCS, timeout=5)


def open_zip(name, activity):
    launch(activity)
    click(("Instalaciones",), {APP})
    click(("Abrir paquete verificado",), {APP})
    candidate = find((name,), DOCS, timeout=4)
    if candidate is None:
        inside_qa = find(("Files in LunaControlQA",), DOCS, timeout=3)
        if inside_qa is not None:
            tap(visible_file(name))
            return
        if not find(("LunaControlQA",), DOCS, timeout=3):
            click(("Show roots", "Open navigation drawer"), DOCS)
            product = adb("shell", "getprop", "ro.product.model").strip()
            root = find((product, "Internal storage", "This device"), DOCS, timeout=5)
            if root is None:
                adb("shell", "input", "keyevent", "4")
                click(("More options",), DOCS)
                click(("Show internal storage",), DOCS)
                click(("Show roots", "Open navigation drawer"), DOCS)
                root = need((product, "Internal storage", "This device"), DOCS)
            tap(root)
            click(("Download", "Downloads"), DOCS)
        click(("LunaControlQA",), DOCS)
        candidate = visible_file(name)
    tap(candidate)


def reject(name, activity, *, reason=None):
    before = version()
    open_zip(name, activity)
    msg = label(need(("Paquete rechazado:",), {APP}, timeout=36, prefix=True))
    if reason is not None and not any(x.casefold() in msg.casefold() for x in reason):
        raise RuntimeError(f"Unexpected rejection reason: {msg}")
    if version() != before:
        raise RuntimeError("Rejected ZIP unexpectedly changed the installed package")
    if find(("Instalar con Android",), {APP}, timeout=2) is not None:
        raise RuntimeError("Rejected ZIP still exposes an enabled install control")
    print("luna_reject_" + name + "=PASS", flush=True)


def platform_confirmation():
    # The scrollable candidate card extends below the emulator viewport.
    # Wait for the verified card before moving its content, as a user would.
    need(("Versión verificada.",), {APP}, timeout=40, prefix=True)
    button = find(("Instalar con Android",), {APP}, timeout=4)
    if button is None:
        sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
        if not sizes:
            raise RuntimeError("Cannot determine disposable emulator display size")
        w, h = map(int, sizes[-1])
        for _ in range(3):
            adb("shell", "input", "swipe", str(w//2), str(h*83//100),
                str(w//2), str(h*49//100), "450")
            button = find(("Instalar con Android",), {APP}, timeout=4)
            if button is not None:
                break
    tap(button if button is not None else need(("Instalar con Android",), {APP}, timeout=4))
    prompt = find(("Install", "Update"), SYSTEM_INSTALL, timeout=12)
    if prompt is None:
        click(("Abrir confirmación",), {APP})
        prompt = need(("Install", "Update"), SYSTEM_INSTALL)
    return prompt


def history(activity, *outcomes):
    for restart in (False, True):
        # Wait for the OS callback once before killing the app. A force-stop may
        # discard pending result broadcasts on Android, which is not an ordinary relaunch.
        launch(activity, restart=restart)
        click(("Historial",), {APP}, timeout=20)
        for result in outcomes:
            need((result,), {APP})
    visible = [label(n).strip().casefold() for n in snapshot() if n.get("package") == APP]
    if any(visible.count(result.casefold()) != 1 for result in outcomes):
        raise RuntimeError("Expected exactly one visible persisted row for each outcome: " + repr(outcomes))
    print("luna_history_after_force_stop=" + ",".join(outcomes), flush=True)


def installed_signer(sdk):
    paths = adb("shell", "pm", "path", TARGET).strip().splitlines()
    if len(paths) != 1 or not paths[0].startswith("package:/data/app/"):
        raise RuntimeError("Expected a single, genuinely installed fixture APK")
    with tempfile.TemporaryDirectory(prefix="luna-qa-installed-") as work:
        local = pathlib.Path(work) / "base.apk"
        adb("pull", paths[0].removeprefix("package:"), str(local))
        verify = subprocess.run((str(sdk / "apksigner"), "verify", "--print-certs",
                                 "--min-sdk-version", "35", "--max-sdk-version", "35", str(local)),
                                text=True, capture_output=True, check=True, timeout=30).stdout
        match = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest:\s*([a-f0-9]{64})$",
                           verify, re.I | re.M)
        if len(match) != 1:
            raise RuntimeError("Unexpected installed APK cert count")
        return match[0].lower()


def history_probe(phase):
    # Test APK is debuggable, and this invocation is already guarded by emulator/API.
    # Copy synthetic SQLite and any WAL into a private temporary directory; read only
    # state, message and code. Never print recovery tokens, signer data or other app records.
    selected = None
    with tempfile.TemporaryDirectory(prefix="luna-notice-qa-") as work:
        base = pathlib.Path(work) / "installer_history.sqlite"
        for suffix in ("", "-wal"):
            p = subprocess.run(("adb", "exec-out", "run-as", APP, "cat",
                                "databases/installer_history.sqlite" + suffix),
                               capture_output=True, timeout=20)
            if p.returncode == 0:
                pathlib.Path(str(base) + suffix).write_bytes(p.stdout)
        if base.exists():
            try:
                with sqlite3.connect(base.as_uri() + "?mode=ro", uri=True) as db:
                    selected = db.execute(
                        "SELECT code,state,msg FROM events WHERE code=2 ORDER BY _id DESC LIMIT 1").fetchone()
            except sqlite3.Error:
                pass
    print(f"luna_notice_history_{phase}={selected!r}", flush=True)


def notification_probe(*, diagnostic):
    expected_version_title = "Actualizado · 1.0.1"
    end = time.monotonic() + 16
    while time.monotonic() < end:
        notices = adb("shell", "dumpsys", "notification", "--noredact")
        active_title = "Instalación finalizada" in notices
        active_pkg = bool(re.search(r"NotificationRecord[^\n]*pkg=org\.luna\.installer(?: |\))", notices))
        if active_pkg and active_title:
            print("luna_completion_notification=PASS", flush=True)
            return True
        time.sleep(0.5)
    summary = {
        "original_regex_package": active_pkg, "original_title": active_title,
        "package_record_count": sum(1 for line in notices.splitlines()
                                    if "NotificationRecord" in line and f"pkg={APP}" in line),
        "channel_present": "luna_install" in notices,
        "expected_diagnostic_version_text": expected_version_title in notices,
        "permission_granted": bool(re.search(
            r"android\.permission\.POST_NOTIFICATIONS: granted=true",
            adb("shell", "dumpsys", "package", APP))),
        "post_notification_appop": adb("shell", "cmd", "appops", "get", APP, "POST_NOTIFICATION",
                                       check=False).strip().splitlines()[:1],
    }
    print(f"luna_notice_dumpsys_summary={summary!r}", flush=True)
    adb("shell", "cmd", "statusbar", "expand-notifications", check=False)
    try:
        # The exact expected Spanish title or body is a human-visible UI check.
        shade = find(("Instalación finalizada", expected_version_title),
                     {"com.android.systemui", "com.google.android.systemui"}, timeout=12)
        print(f"luna_notice_shade_seen={shade is not None}", flush=True)
        if shade is not None:
            print("luna_completion_notification=PASS (Android notification shade)", flush=True)
            return True
    finally:
        adb("shell", "cmd", "statusbar", "collapse", check=False)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=pathlib.Path, required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    parser.add_argument("--smoke-release", action="store_true")
    parser.add_argument("--notification-diagnosis", action="store_true")
    args = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on the isolated API 35 emulator")
    if version() is not None:
        raise RuntimeError("Disposable fixture unexpectedly preinstalled")
    resolve = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
                  "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", APP)
    activity = resolve.strip().splitlines()[-1]
    if not activity.startswith(APP + "/"):
        raise RuntimeError("Unrecognized APK or non-launchable activity")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    adb("shell", "mkdir", "-p", SHARED)
    if args.smoke_release:
        adb("push", str(args.fixtures / CASES[0]), f"{SHARED}/{CASES[0]}")
        launch(activity)
        for tab in ("Instalaciones", "Actualizaciones", "Notificaciones", "Historial", "Configuración", "Inicio"):
            click((tab,), {APP})
        reject(CASES[0], activity)
        if version() is not None:
            raise RuntimeError("Release-mode build accepted the disposable QA fixture")
        print("luna_release_opens_tabs_and_refuses_debug_trust=PASS", flush=True)
        return
    # Equivalent to an already-approved installment source setting on a clean disposable emulator.
    # This never presses OK on the system install/update UI and is not used on any phone.
    adb("shell", "cmd", "appops", "set", APP, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "pm", "grant", APP, "android.permission.POST_NOTIFICATIONS")
    for name in CASES:
        adb("push", str(args.fixtures / name), f"{SHARED}/{name}")

    if not args.notification_diagnosis:
        open_zip(CASES[0], activity)
        prompt = platform_confirmation()
        if version() is not None or label(prompt).strip().casefold() != "install":
            raise RuntimeError("Expected first-install confirmation and no installed target")
        click(("Cancel",), SYSTEM_INSTALL)
        expect_version(None)
        history(activity, "Cancelado · 1.0")

    open_zip(CASES[0], activity)
    prompt = platform_confirmation()
    if version() is not None or label(prompt).strip().casefold() != "install":
        raise RuntimeError("Confirmation was not a genuine first install")
    tap(prompt)
    expect_version(1)
    pinned = (args.fixtures / "fingerprint.txt").read_text(encoding="utf-8").strip()
    if installed_signer(args.sdk) != pinned:
        raise RuntimeError("First installed APK signer differs from the disposable pinned cert")
    done = find(("Done",), SYSTEM_INSTALL, timeout=4)
    if done is not None:
        tap(done)
    history(activity, "Instalado · 1.0")
    print("luna_install_via_packageinstaller_user_consent=PASS", flush=True)

    open_zip(CASES[1], activity)
    prompt = platform_confirmation()
    if version() != 1 or label(prompt).strip().casefold() != "update":
        raise RuntimeError("Expected existing v1 until user accepts native update")
    tap(prompt)
    expect_version(2)
    if installed_signer(args.sdk) != pinned:
        raise RuntimeError("Installed APK changed signer after update")
    print("luna_preserved_installed_apk_signer=PASS", flush=True)
    history_probe("before_done")
    done = find(("Done",), SYSTEM_INSTALL, timeout=4)
    if done is not None:
        tap(done)
    history_probe("after_done")
    notified = notification_probe(diagnostic=args.notification_diagnosis)
    history_probe("after_notice_poll")
    history(activity, "Actualizado · 1.0.1", "Instalado · 1.0")
    history_probe("after_history_restart")
    print("luna_update_via_packageinstaller_user_consent=PASS", flush=True)
    if not notified:
        raise RuntimeError("No matching completion alert after both dumpsys and the Android shade")
    if args.notification_diagnosis:
        return

    expected_failures = {
        CASES[2]: ("Firma del manifiesto no válida.",),
        CASES[3]: ("El identificador, versión o certificado del APK no coincide.",),
        CASES[4]: ("Android no reconoce el APK o su firma.",
                   "El identificador, versión o certificado del APK no coincide."),
        CASES[5]: ("La huella SHA-256 del APK no coincide.",),
    }
    for name, reasons in expected_failures.items():
        reject(name, activity, reason=reasons)

    for name in (CASES[1], CASES[0]):
        reject(name, activity, reason=("Ya está instalada esa versión o una posterior",))
    if version() != 2 or installed_signer(args.sdk) != pinned:
        raise RuntimeError("Ineligible candidate changed installed package/version/cert")


if __name__ == "__main__":
    main()
