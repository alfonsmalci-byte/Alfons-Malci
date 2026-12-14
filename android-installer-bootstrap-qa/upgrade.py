#!/usr/bin/env python3
"""Exercise exact Installer 1.1.2 to 1.1.3 QA via Android consent on isolated emulator."""
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-installer-qa"))
from installer_upgrade import (
    argparse, APP, SYSTEM_INSTALL, ROOT, UPDATE, adb, activity, click, expect,
    expect_ui_history, find, installed_version, launch, launch_from_files,
    narrow_display, need, notification_granted, report_history_digest, seed_ui,
    signing_cert, source_allowed, sqlite_history, tap, work_schedule,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--updated", type=pathlib.Path, required=True)
    parser.add_argument("--base-cert", required=True)
    parser.add_argument("--sdk", type=pathlib.Path, required=True)
    a = parser.parse_args()
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Only runs on a disposable Android 15 emulator")
    if installed_version() != 4 or signing_cert(a.sdk) != a.base_cert:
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
    if installed_version() != 4 or signing_cert(a.sdk) != a.base_cert:
        raise RuntimeError("Package/signer changed before genuine Android approval")
    click(("Update",), SYSTEM_INSTALL)
    expect(lambda: installed_version() == 5, "Native Android Update did not install code 5", 28)
    if signing_cert(a.sdk) != a.base_cert:
        raise RuntimeError("Installed certificate changed; this was not the same-app update")
    print("luna_installer_native_update_same_package_and_cert_4_to_5=PASS", flush=True)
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
