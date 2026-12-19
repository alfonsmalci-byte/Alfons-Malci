"""Exercise actual Android UI and SQLite with two disposable model-free QA APKs."""
import re
import sys
import time
from pathlib import Path
from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, send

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


if __name__ == "__main__":
    main(Path(sys.argv[1]))
