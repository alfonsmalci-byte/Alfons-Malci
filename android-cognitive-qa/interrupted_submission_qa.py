#!/usr/bin/env python3
"""Compare durable history and the submitted draft across a disposable Android process stop."""
import time

from core_rehearsal import (APP, adb, edit, installed_activity, label, launch, need,
                            offline, read_history, require_no_model_copy, restart, send)
from explicit_comparison_rehearsal import guest


PROMPT = ("Redacta un aviso nuevo en dos frases sobre un taller de ceramica. "
          "Di que sera en la biblioteca municipal el jueves a las 16:30.")


def count_events():
    text = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S")
    lines = [line.strip() for line in text.splitlines()]
    return (sum(x.startswith("native=1 ") for x in lines),
            sum(x.startswith("phase=decode_done ") for x in lines))


def main():
    guest()
    offline()
    activity = installed_activity()
    restart(activity)
    previous = read_history()
    if not previous or any(row[2] == PROMPT for row in previous):
        raise AssertionError("Expected earlier synthetic history without the interruption case")
    before = count_events()
    send(PROMPT)
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline and count_events()[0] == before[0]:
        time.sleep(0.20)
    if count_events() != (before[0]+1,before[1]):
        raise AssertionError("No uncompleted native generation observed for interruption")
    old_pid = adb("shell","pidof",APP).strip()
    if not old_pid:
        raise AssertionError("Expected a live Luna process")
    adb("shell","am","force-stop",APP)
    events = count_events()
    if adb("shell","pidof",APP).strip():
        raise AssertionError("The Android process did not stop")
    stopped = read_history()
    if events[1] != before[1] or stopped != previous:
        raise AssertionError("The chosen interruption did not precede response commit; no draft-loss verdict")
    launch(activity)
    need(("Enviar",), {APP}, timeout=30)
    reopened = read_history()
    restored = label(edit()).strip() == PROMPT
    new_pid = adb("shell","pidof",APP).strip()
    if not new_pid or new_pid == old_pid or reopened != previous:
        raise AssertionError("Expected a new process and exact preserved completed history")
    time.sleep(1.0)
    if count_events() != events or read_history() != previous:
        raise AssertionError("The interrupted request was automatically submitted")
    print(f"LUNA_PROCESS_STOP_OBSERVED history_unchanged=true auto_resubmitted=false draft_retained={restored}",flush=True)
    require_no_model_copy()
    offline()
    if not restored:
        raise AssertionError("A submitted draft was lost across process death")
    print("LUNA_PROCESS_STOP_DRAFT_RECOVERY_PASS",flush=True)


if __name__ == "__main__":
    main()
