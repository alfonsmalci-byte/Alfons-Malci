#!/usr/bin/env python3
"""Exercise the real Android 15 installer replacing LUNA Installer without uninstalling."""
import argparse
import hashlib
import json
import pathlib
import re
import sqlite3
import subprocess
import tempfile
import time
import zipfile

from ui_rehearsal import APP, DOCS, SYSTEM_INSTALL, adb, click, find, label, launch, need, snapshot, tap

SETTINGS = {"com.android.settings", "com.google.android.settings"}
PERMISSION_CONTROLLER = {"com.google.android.permissioncontroller", "com.android.permissioncontroller"}
ROOT = "/sdcard/Download/LunaInstallerUpgradeQA"
UPDATE = "LUNA-Installer-Upgrade-QA.apk"
REASONS = ("Falta el manifiesto autenticado.", "Falta la firma del manifiesto.")


def expect(test, description, timeout=16):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if test():
            return
        time.sleep(0.5)
    raise RuntimeError(description)


def package_dump():
    return adb("shell", "dumpsys", "package", APP)


def installed_version():
    m = re.search(r"\bversionCode=(\d+)", package_dump())
    return int(m[1]) if m else None


def notification_granted():
    return bool(re.search(r"android\.permission\.POST_NOTIFICATIONS: granted=true", package_dump()))


def source_allowed():
    info = adb("shell", "cmd", "appops", "get", APP, "REQUEST_INSTALL_PACKAGES", check=False)
    return bool(re.search(r"\bREQUEST_INSTALL_PACKAGES:\s*allow\b", info))


def signing_cert(sdk):
    paths = adb("shell", "pm", "path", APP).strip().splitlines()
    if len(paths) != 1 or not paths[0].startswith("package:/data/app/"):
        raise RuntimeError("Installer must be one real Android-installed package")
    with tempfile.TemporaryDirectory(prefix="luna-qa-installed-") as work:
        file = pathlib.Path(work) / "base.apk"
        adb("pull", paths[0].removeprefix("package:"), str(file))
        response = subprocess.run((str(sdk / "apksigner"), "verify", "--print-certs",
                                   "--min-sdk-version", "35", "--max-sdk-version", "35", str(file)),
                                  check=True, capture_output=True, text=True, timeout=30).stdout
        match = re.findall(r"^Signer #[0-9]+ certificate SHA-256 digest:\s*([a-f0-9]{64})$",
                           response, re.I | re.M)
        if len(match) != 1:
            raise RuntimeError("Unexpected count of installed Installer certificates")
        return match[0].lower()


def activity():
    s = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
            "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
            "-p", APP).strip().splitlines()[-1]
    if not s.startswith(APP + "/"):
        raise RuntimeError("LUNA Installer has no launchable Activity")
    return s


def docs_bundle(filename):
    candidate = find((filename,), DOCS, timeout=5)
    if candidate is None:
        click(("Show roots", "Open navigation drawer"), DOCS)
        label_of_device = adb("shell", "getprop", "ro.product.model").strip()
        root = find((label_of_device, "Internal storage", "This device"), DOCS, timeout=5)
        if root is None:
            adb("shell", "input", "keyevent", "4")
            click(("More options",), DOCS)
            click(("Show internal storage",), DOCS)
            click(("Show roots", "Open navigation drawer"), DOCS)
            root = need((label_of_device, "Internal storage", "This device"), DOCS)
        tap(root)
        click(("Download", "Downloads"), DOCS)
        click(("LunaInstallerUpgradeQA",), DOCS)
        candidate = need((filename,), DOCS)
    tap(candidate)


def seed_ui(app_activity):
    launch(app_activity)
    click(("Notificaciones",), {APP})
    if not notification_granted():
        click(("Permitir notificaciones",), {APP})
        click(("Allow",), PERMISSION_CONTROLLER)
    expect(notification_granted, "POST_NOTIFICATIONS was not granted by the Android dialog")

    click(("Configuración",), {APP})
    if not source_allowed():
        click(("Permitir instalación en Android",), {APP})
        click(("Allow from this source",), SETTINGS)
        expect(source_allowed, "Android's install-source setting did not take effect")
        adb("shell", "input", "keyevent", "4")
    click(("Configuración",), {APP})
    click(("Activar consultas diarias",), {APP})
    need(("Activada.",), {APP}, prefix=True)

    for i, why in enumerate(REASONS):
        name = f"LunaQA-history-{i}.zip"
        with tempfile.TemporaryDirectory(prefix="luna-upgrade-history-") as work:
            file = pathlib.Path(work) / name
            with zipfile.ZipFile(file, "x") as archive:
                if i == 0:
                    archive.writestr("not-a-manifest.txt", "Synthetic QA history; never an APK.")
                else:
                    archive.writestr("luna-manifest.json", "{}")
            adb("push", str(file), f"{ROOT}/{name}")
        click(("Instalaciones",), {APP})
        click(("Abrir paquete verificado",), {APP})
        docs_bundle(name)
        need(("Paquete rechazado: " + why,), {APP})
    print("luna_installer_1_1_seeded_android_permissions_schedule_and_two_real_history_rows=PASS",
          flush=True)


def expect_ui_history(app_activity):
    # Reopen to clear the last global rejection banner; then count only history
    # bodies that contain the reason, not the top-level feedback message.
    launch(app_activity, restart=True)
    click(("Historial",), {APP})
    seen = set()
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise RuntimeError("Cannot determine disposable emulator display size")
    w, h = map(int, sizes[-1])
    for step in range(3):
        words = [label(n).strip() for n in snapshot() if n.get("package") == APP]
        detail_nodes = [x for x in words if not x.startswith("Paquete rechazado:")]
        for why in REASONS:
            count = sum(why in value for value in detail_nodes)
            if count > 1:
                raise RuntimeError("Duplicate synthetic history detail: " + why)
            if count == 1:
                seen.add(why)
        if seen == set(REASONS):
            return
        if step < 2:
            adb("shell", "input", "swipe", str(w//2), str(h*78//100), str(w//2), str(h*51//100), "350")
    raise RuntimeError("Could not expose both synthetic history cards; bounded UI: " + repr(words[:32]))


def report_history_digest(phase, rows):
    if rows is None:
        print(f"luna_installer_sqlite_{phase}=NOT_ACCESSIBLE", flush=True)
        return
    canonical = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    print(f"luna_installer_sqlite_{phase}=two_synthetic_rows:{len(rows)} "
          f"logical_sha256:{hashlib.sha256(canonical).hexdigest()}", flush=True)


def sqlite_rows(relative, query):
    # Supplemental, read-only snapshot of our disposable app only, on a
    # verified emulator. Stock release artifacts are not made debuggable for QA.
    result = None
    with tempfile.TemporaryDirectory(prefix="luna-qa-private-sqlite-") as work:
        local = pathlib.Path(work) / pathlib.Path(relative).name
        for suffix in ("", "-wal"):
            p = subprocess.run(("adb", "exec-out", "su", "0", "cat",
                                "/data/user/0/org.luna.installer/" + relative + suffix),
                               capture_output=True, timeout=15)
            if p.returncode == 0 and p.stdout and (suffix or p.stdout.startswith(b"SQLite format 3\0")):
                pathlib.Path(str(local) + suffix).write_bytes(p.stdout)
        if local.exists():
            try:
                with sqlite3.connect(local.as_uri() + "?mode=ro", uri=True) as db:
                    result = db.execute(query).fetchall()
            except sqlite3.Error:
                pass
    return result


def sqlite_history():
    return sqlite_rows("databases/installer_history.sqlite",
                       "SELECT _id,state,msg FROM events WHERE state='Paquete rechazado' ORDER BY _id")


def work_schedule():
    query = ("SELECT w.interval_duration FROM WorkSpec w JOIN WorkName n ON n.work_spec_id=w.id "
             "WHERE n.name='luna-installer-catalog' AND w.state IN (0,1,4)")
    for path in ("no_backup/androidx.work.workdb", "databases/androidx.work.workdb"):
        rows = sqlite_rows(path, query)
        if rows is not None:
            return rows
    return None


def launch_from_files(file):
    docs = next((p for p in sorted(DOCS) if adb("shell", "pm", "path", p, check=False)
                 .startswith("package:")), "")
    if not docs:
        raise RuntimeError("No system Files/DocumentsUI on this emulator")
    # Set only the emulator's Files permission. The Installer's own source
    # permission was set by ordinary Settings UI and must survive the update.
    adb("shell", "cmd", "appops", "set", docs, "REQUEST_INSTALL_PACKAGES", "allow")
    adb("shell", "am", "force-stop", docs)
    adb("shell", "am", "start", "-W", "-n", docs + "/com.android.documentsui.files.FilesActivity",
        "-a", "android.intent.action.VIEW", "-d", "content://com.android.externalstorage.documents/root/primary")
    d = find(("Download", "Downloads"), {docs}, timeout=7)
    if d is None:
        click(("Show roots", "Open navigation drawer"), {docs})
        click(("Downloads",), {docs})
    else:
        tap(d)
    click(("LunaInstallerUpgradeQA",), {docs})
    click((file,), {docs})


def narrow_display(app_activity):
    saved = {}
    for command in ("size", "density"):
        state = adb("shell", "wm", command)
        override = re.search(r"\bOverride (?:size|density):\s*(\S+)", state)
        saved[command] = override[1] if override else "reset"
    try:
        # Synthetic 320dp-wide emulator panel, never the owner's device.
        adb("shell", "wm", "size", "640x1280")
        adb("shell", "wm", "density", "320")
        launch(app_activity, restart=True)
        for tab, expected in (("Actualizaciones", "Buscar actualización"),
                              ("Notificaciones", "Android permite avisos")):
            node = need((tab,), {APP})
            rect = re.findall(r"\d+", node.get("bounds", ""))
            if len(rect) != 4 or int(rect[2]) > 640 or int(rect[3]) > 1280:
                raise RuntimeError(f"{tab} does not expose a visible adaptive-flow control")
            tap(node)
            need((expected,), {APP}, prefix=True)
        print("luna_installer_narrow_320dp_adaptive_tabs_open_correct_sections=PASS", flush=True)
    finally:
        for command, restore in saved.items():
            adb("shell", "wm", command, restore)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--updated", type=pathlib.Path, required=True)
    parser.add_argument("--base-cert", required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    a = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on a disposable Android 15 emulator")
    if installed_version() != 2 or signing_cert(a.sdk) != a.base_cert:
        raise RuntimeError("Exact signer/version of installed baseline differs")
    adb("shell", "input", "keyevent", "82")
    for scale in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", "settings", "put", "global", scale, "0")
    adb("shell", "mkdir", "-p", ROOT)
    before = activity()
    seed_ui(before)
    initial_rows = sqlite_history()
    report_history_digest("before_update", initial_rows)
    initial_schedule = work_schedule()
    expect_ui_history(before)
    if initial_rows is not None and len(initial_rows) != 2:
        raise RuntimeError("Synthetic SQLite should have exactly two real UI history records")
    if initial_schedule is not None and initial_schedule != [(86_400_000,)]:
        raise RuntimeError("Expected one daily WorkManager schedule before update")

    adb("push", str(a.updated), f"{ROOT}/{UPDATE}")
    launch_from_files(UPDATE)
    need(("Update",), SYSTEM_INSTALL)
    if installed_version() != 2 or signing_cert(a.sdk) != a.base_cert:
        raise RuntimeError("Package/signer changed before genuine Android approval")
    click(("Update",), SYSTEM_INSTALL)
    expect(lambda: installed_version() == 3, "Native Android Update did not install code 3", 28)
    if signing_cert(a.sdk) != a.base_cert:
        raise RuntimeError("Installed certificate changed; this was not the same-app update")
    print("luna_installer_native_update_same_package_and_cert_2_to_3=PASS", flush=True)
    rows_after_package_replacement = sqlite_history()
    report_history_digest("after_package_replacement", rows_after_package_replacement)
    if initial_rows is not None and rows_after_package_replacement != initial_rows:
        raise RuntimeError("Synthetic private SQLite rows did not survive native package replacement")
    done = find(("Done",), SYSTEM_INSTALL, timeout=4)
    if done is not None:
        tap(done)

    after = activity()
    launch(after, restart=True)
    if not notification_granted() or not source_allowed():
        raise RuntimeError("Notification grant or install-source appop was reset across the update")
    print("luna_installer_kept_notification_and_install_source_permissions=PASS", flush=True)
    click(("Configuración",), {APP})
    need(("Activada.",), {APP}, prefix=True)
    print("luna_installer_kept_periodic_work_preference=PASS", flush=True)
    expect_ui_history(after)
    print("luna_installer_kept_exact_two_history_rows_after_restart_ui=PASS", flush=True)

    rows = sqlite_history()
    report_history_digest("after_activity_restart", rows)
    if initial_rows is not None and rows != initial_rows:
        raise RuntimeError("Previously read private SQLite rows changed or are missing")
    if initial_rows is not None:
        print("luna_installer_private_sqlite_same_row_ids_and_contents=PASS", flush=True)
    else:
        print("luna_installer_private_sqlite_bytes_not_accessible; UI row equality verified", flush=True)
    schedule = work_schedule()
    if initial_schedule is not None and schedule != initial_schedule:
        raise RuntimeError("Daily WorkManager work disappeared after update and relaunch")
    if initial_schedule is not None:
        print("luna_installer_kept_exact_daily_workmanager_schedule=PASS", flush=True)
    narrow_display(after)


if __name__ == "__main__":
    main()
