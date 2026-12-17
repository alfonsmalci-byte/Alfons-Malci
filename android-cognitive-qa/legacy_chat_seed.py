"""Write the older release's synthetic history through the native Android chat."""
import json
from pathlib import Path
import sys
import time

from core_rehearsal import APP, adb, installed_activity, offline, read_history, restart, send


def main():
    if adb("shell","getprop","ro.kernel.qemu").strip()!="1" or adb("shell","getprop","ro.build.version.sdk").strip()!="35":
        raise RuntimeError("Synthetic seed requires Android 15 emulated")
    if "versionCode=4 " not in adb("shell","dumpsys","package",APP):
        raise RuntimeError("Expected versionCode 4 from the reviewed historical APK")
    offline()
    activity=installed_activity()
    restart(activity)
    rows=read_history()
    if rows:
        raise RuntimeError("Old APK is not a clean synthetic install")
    for prompt, expected in (("/fecha", "Hoy es "), ("/calcular 3+7", "10")):
        send(prompt)
        end=time.monotonic()+35
        while time.monotonic()<end:
            actual=read_history()
            if len(actual)>len(rows):
                break
            time.sleep(0.35)
        else:
            raise RuntimeError("Legacy tool did not finish")
        if len(actual)!=len(rows)+1 or actual[:-1]!=rows or actual[-1][2]!=prompt or expected not in actual[-1][3]:
            raise RuntimeError("Legacy tool wrote an unexpected result")
        rows=actual
    restart(activity)
    if read_history()!=rows:
        raise RuntimeError("Legacy synthetic chats did not persist before update")
    Path(sys.argv[1]).write_text(json.dumps(rows),encoding="utf-8")
    print("luna_signed_release_legacy_fixture_seeded=PASS",flush=True)


if __name__=="__main__":
    main()
