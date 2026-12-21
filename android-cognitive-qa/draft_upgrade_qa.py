#!/usr/bin/env python3
"""Same-signer update of a disposable lab build: real Android, synthetic data only."""
import pathlib
import sys
import time

from core_rehearsal import (APP, adb, edit, installed_activity, label, offline,
                            read_history, require_no_model_copy, restart)
from explicit_comparison_rehearsal import guest, turn


def version():
    return adb("shell", "dumpsys", "package", APP).split("versionCode=", 1)[1].split()[0]


def main(previous_apk, updated_apk, previous_code="7", updated_code="8"):
    guest()
    offline()
    # This package belongs only to the same disposable isolated CI guest.
    # Start a new independent phase, not a downgrade of an owner's phone.
    known = read_history()
    if not known or not any(row[2] == "Calcula 24 + 6" for row in known):
        raise AssertionError("Expected the earlier synthetic draft-recovery phase")
    if version() != updated_code:
        raise AssertionError("Unexpected installed candidate version")
    adb("uninstall", APP)
    adb("install", str(previous_apk), timeout=80)
    if version() != previous_code:
        raise AssertionError("Unexpected previous version before update")
    activity = installed_activity()
    restart(activity)
    if read_history():
        raise AssertionError("The independent pre-update lab chat is not empty")
    turn(activity, "Me llamo Irene", "Entendido, Irene.", ("Tú eres Irene y yo soy Luna.",))
    turn(activity, "calcula 6+7", "= 13", ())
    rows = read_history()
    if len(rows) != 2:
        raise AssertionError("Two exact synthetic pre-update rows required")
    adb("install", "-r", str(updated_apk), timeout=80)
    if version() != updated_code:
        raise AssertionError("Expected an in-place update to candidate")
    activity = installed_activity()
    restart(activity)
    if read_history()!=rows or label(edit()).strip() not in ("", "Escribe a Luna"):
        raise AssertionError("Upgrade changed old history or restored a nonexistent draft")
    turn(activity, "Sabes mi nombre", "Me dijiste que te llamas Irene.", ("Yo soy Luna.",))
    final = read_history()
    if final[:-1] != rows:
        raise AssertionError("First response after upgrade changed the old history")
    require_no_model_copy()
    guest()
    offline()
    print("LUNA_DRAFT_SAME_SIGNER_UPDATE_EXACT_HISTORY_PROFILE_PASS", flush=True)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        raise SystemExit("Pass old and new APKs, optionally old and new version codes.")
    main(pathlib.Path(sys.argv[1]).resolve(strict=True),
         pathlib.Path(sys.argv[2]).resolve(strict=True), *sys.argv[3:])
