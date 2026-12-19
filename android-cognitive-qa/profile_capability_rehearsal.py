"""Exercise offline upgrade, profile and chats-only restore on disposable QA APKs."""
import re
import subprocess
import sys
import time
from pathlib import Path
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, send

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "android-autonoma" / "tests"))
from export_preflight_android_qa import FILENAME, PASS, downloads, expect_picker, export, start
from history_restore_android_qa import shell
from restore_picker_android_qa import open_picker, supply_password, tap_row, wait_text

UNKNOWN = "Todavía no tengo tu nombre guardado."
KNOWN = "Me dijiste que te llamas Elira. Yo soy Luna."


def turn(text, contains):
    old = read_history()
    send(text)
    for _ in range(25):
        rows = read_history()
        if len(rows) == len(old) + 1:
            if rows[:-1] != old or rows[-1][2] != text or contains not in rows[-1][3]:
                raise AssertionError("incorrect response or changed historical turn")
            return rows[-1][3]
        time.sleep(1)
    raise AssertionError("no response persisted")


def uid():
    value = re.search(r"(?m)^\s*userId=(\d+)", adb("shell", "dumpsys", "package", APP))
    if not value:
        value = re.search(r"(?m)^\s*appId=(\d+)", adb("shell", "dumpsys", "package", APP))
    if not value:
        raise AssertionError("missing installed app UID")
    return value[1]


def export_synthetic_history(observed):
    if shell("find /sdcard/Download -name '" + FILENAME + "'"):
        raise AssertionError("emulator fixture unexpectedly already has an archive")
    shell("wm", "size", "900x1600")
    shell("wm", "density", "280")
    start()
    export()
    expect_picker()
    downloads()
    tap_row(wait_text("Save", seconds=20, match="exact"))
    wait_text("Copia cifrada guardada.", seconds=35)
    archive = subprocess.run(
        ["adb", "exec-out", "cat", "/sdcard/Download/" + FILENAME],
        check=True, capture_output=True, timeout=20,
    ).stdout
    if not archive.startswith(b"LUNAAUT\x01") or len(archive) <= 64 or b"Elira" in archive:
        raise AssertionError("synthetic chats were not safely exported")
    if read_history() != observed:
        raise AssertionError("export changed the historical turns")


def restore_synthetic_history(fresh, observed):
    open_picker()
    try:
        selected = wait_text(FILENAME, seconds=5, match="exact")
    except AssertionError:
        downloads()
        selected = wait_text(FILENAME, seconds=20, match="exact")
    tap_row(selected)
    supply_password(PASS)
    wait_text(f"Añadidos: {len(observed)} · Ya guardados: 0", seconds=35)
    rows = read_history()
    if rows[:len(fresh)] != fresh or [row[1:] for row in rows[len(fresh):]] != [row[1:] for row in observed]:
        raise AssertionError("restored archive lost chat text, order, or stable turn IDs")


def main(root):
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1" or
            adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("expected disposable Android 15 emulator")
    offline()
    adb("install", str(root / "4.apk"), timeout=90)
    activity = installed_activity()
    restart(activity)
    turn("Me llamo Elira", "Tú eres Elira")
    initial = read_history()
    before = uid()
    adb("install", "-r", str(root / "5.apk"), timeout=90)
    restart(activity)
    if uid() != before or read_history() != initial:
        raise AssertionError("upgrade changed UID or historical rows")
    turn("Ok sabes como me llamo yo", KNOWN)
    turn("Y yo como me llamo", KNOWN)
    turn("Me puedes decir como te llames", "Soy Luna")
    answer = turn("Y que mas puedes haser", "cálculos")
    for fragment in ("PDF con texto", "No hay un modelo local preparado", "No hago búsquedas automáticas"):
        if fragment not in answer:
            raise AssertionError("capability report did not match test configuration")
    exact = read_history()
    restart(activity)
    if read_history() != exact:
        raise AssertionError("history changed after restart")
    turn("Sabes mi nombre", KNOWN)
    offline()
    print("LUNA_PROFILE_UPGRADE_AND_OFFLINE_RESTART_PASS", flush=True)

    # Use a real export with the historical user name included as chat evidence.
    archived = read_history()
    if not any(row[2] == "Me llamo Elira" for row in archived):
        raise AssertionError("fixture does not contain a historical name declaration")
    export_synthetic_history(archived)

    # Clear only synthetic data in the disposable QA emulator confirmed above.
    if "Success" not in adb("shell", "pm", "clear", APP):
        raise AssertionError("failed to reset synthetic profile fixture")
    restart(activity)
    if read_history():
        raise AssertionError("fresh fixture unexpectedly has history")
    turn("Ok sabes como me llamo yo", UNKNOWN)
    turn("Sabes mi nombre", UNKNOWN)
    offline()
    print("LUNA_PROFILE_UNKNOWN_DOES_NOT_GUESS_PASS", flush=True)

    # The fresh profile is still unknown after old chat rows return. Keep both
    # fresh control turns and check precisely the imported rows that follow them.
    fresh = read_history()
    restore_synthetic_history(fresh, archived)
    restored = read_history()
    restart(activity)
    if read_history() != restored:
        raise AssertionError("restored archive did not persist across app restart")
    turn("Ok sabes como me llamo yo", UNKNOWN)
    offline()
    print("LUNA_CHAT_ONLY_RESTORE_DOES_NOT_PROMOTE_PROFILE_PASS", flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
