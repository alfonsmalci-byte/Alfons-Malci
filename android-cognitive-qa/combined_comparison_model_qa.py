#!/usr/bin/env python3
"""Verify tool, local model, and confirmed profile separation on disposable Android."""
import pathlib
import re
import sys
import time

from core_rehearsal import (APP, FIRST, SECOND, adb, infer, installed_activity, need,
                            offline, read_history, require_no_model_copy, restart, semantic, words)
from explicit_comparison_rehearsal import guest, main as comparison, turn


TRACE = re.compile(r"(?:empty=1|guard=1 context=(?:true|false) repeat=(?:true|false) "
                   r"loop=(?:true|false) copy=(?:true|false) generic=(?:true|false) "
                   r"recent=\d+ retained=\d+ chars=\d+ narrative=(?:true|false)|"
                   r"native=1 name=[01] color=[01] object=[01] setting=[01] input_tokens=\d+|"
                   r"phase=(?:prefill_done|decode_done) elapsed_ms=\d+ tokens=\d+)")


def trace_since(previous, phase, *, require_native=True):
    lines = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S").splitlines()
    events = [line.strip() for line in lines if TRACE.fullmatch(line.strip())]
    if len(events) < previous:
        raise AssertionError("QA retry trace rotated unexpectedly")
    new = events[previous:]
    print(f"luna_qa_retry_phase={phase} events={new!r}", flush=True)
    if require_native and phase != "baseline" and not any(line.startswith("native=1 ") for line in new):
        raise AssertionError("No native prompt trace for the synthetic inference")
    return len(events)


def raw_counts():
    events = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S").splitlines()
    return (sum(x.strip().startswith("native=1 ") for x in events),
            sum(x.strip().startswith("phase=decode_done ") for x in events))


def resumed_package():
    lines = adb("shell", "dumpsys", "activity", "activities").splitlines()
    for line in lines:
        if "topResumedActivity=" in line:
            hit = re.search(r"\\bu[0-9]+ ([A-Za-z0-9_.]+)/", line)
            if hit:
                return hit.group(1)
    return None


def home_during_inference(activity, counts):
    end = time.monotonic() + 40
    while time.monotonic() < end and raw_counts()[0] <= counts[0]:
        time.sleep(0.20)
    if raw_counts() != (counts[0] + 1, counts[1]):
        raise AssertionError("Did not observe a single native inference before Home")
    pid = adb("shell", "pidof", APP).strip()
    if not pid or resumed_package() != APP:
        raise AssertionError("Luna was not the foreground app during real inference")
    home = adb("shell", "cmd", "package", "resolve-activity", "--brief", "-a",
               "android.intent.action.MAIN", "-c", "android.intent.category.HOME").strip()
    last_line = home.splitlines()[-1] if home else ""
    if not re.fullmatch(r"[A-Za-z0-9_.]+/[A-Za-z0-9_.$]+", last_line):
        raise AssertionError("Could not identify the emulator's HOME activity")
    package = last_line.split("/", 1)[0]
    adb("shell", "input", "keyevent", "KEYCODE_HOME")
    end = time.monotonic() + 5
    while time.monotonic() < end and resumed_package() != package:
        time.sleep(0.15)
    if resumed_package() != package or raw_counts()[1] != counts[1]:
        raise AssertionError("HOME did not become foreground before generation ended")
    time.sleep(0.6)
    adb("shell", "am", "start", "-W", "-n", activity)
    if resumed_package() != APP or adb("shell", "pidof", APP).strip() != pid:
        raise AssertionError("A normal return did not bring the same Luna process forward")
    print("LUNA_HOME_RETURN_DURING_NATIVE_INFERENCE_OBSERVED", flush=True)


def infer_with_trace(prompt, previous, phase, history, *, after_send=None):
    try:
        rows = infer(prompt, 190, diagnose=True, rejection_prior=history, after_send=after_send)
    except Exception:
        try:
            trace_since(previous, phase + "_failed", require_native=False)
        except Exception:
            # Do not log raw adb output or replace the original inference exception.
            print(f"luna_qa_retry_phase={phase}_failed collection=unavailable", flush=True)
        raise
    return rows, trace_since(previous, phase)


def main(apk):
    comparison(apk, cash_flow=True)
    guest()
    activity = installed_activity()
    previous = read_history()
    if len(previous) != 10:
        raise AssertionError("Expected ten tool/control turns, including three cash-flow cases")
    need(("Modelo incluido · sin Internet",), {APP}, prefix=True, timeout=30)
    seen = trace_since(0, "baseline")
    starting_counts = raw_counts()
    first, seen = infer_with_trace(FIRST, seen, "first", previous,
                                   after_send=lambda: home_during_inference(activity, starting_counts))
    if len(first) != len(previous) + 1 or first[:-1] != previous:
        raise AssertionError("First neural answer changed deterministic tool history")
    restart(activity)
    if read_history() != first:
        raise AssertionError("First neural turn did not survive reopen")
    print("LUNA_BACKGROUND_RETURN_ONE_REPLY_HISTORY_REOPEN_PASS", flush=True)
    second, seen = infer_with_trace(SECOND, seen, "followup", first)
    if len(second) != len(first) + 1 or second[:-1] != first:
        raise AssertionError("Second neural answer changed earlier turns")
    verdict = semantic(second[-2:])
    delivered = words(second[-1][3])
    bits = {field: token in delivered for field, token in
            (("name", "elira"), ("color", "azul"), ("object", "linterna"), ("setting", "rio"))}
    print(f"luna_chat_fact_presence={bits!r}", flush=True)
    print(f"luna_chat_semantic={verdict!r}", flush=True)
    # Check provenance even when generation fails semantic acceptance. The
    # final combined gate still rejects such a build.
    model_passed = all(verdict.values())
    restart(activity)
    if read_history() != second:
        raise AssertionError("Combined history did not survive reopen")
    if model_passed:
        # A fresh action in a paraphrased follow-up is required, not just
        # reusing three names from either the input or the stored scene.
        action = "Sigue con esa escena. Narra en una frase y en pasado cómo Elira llegó al otro lado del río usando la linterna."
        extended, _ = infer_with_trace(action, seen, "action", second)
        if len(extended) != len(second) + 1 or extended[:-1] != second:
            raise AssertionError("Action follow-up changed the prior chat")
        answer = extended[-1][3]
        if (not re.search(r"\bElira\s+(?:por fin\s+|finalmente\s+)?(?:cruzó|atravesó)\b", answer, re.I)
                or not {"rio", "linterna"} <= words(answer)
                or "narra en una frase" in answer.lower()
                or words(answer) == words(second[-1][3])):
            raise AssertionError("Paraphrased follow-up did not advance the action")
        restart(activity)
        if read_history() != extended:
            raise AssertionError("New action did not survive reopen")
        require_no_model_copy()
        guest()
        offline()
        print("LUNA_ACTION_FOLLOWUP_REOPEN_PASS", flush=True)
    accepted_history = extended if model_passed else second
    # The model's story character is not an explicit declaration by the owner.
    turn(activity, "Ok sabes como me llamo yo", "Todavía no tengo tu nombre guardado.", (),
         forbidden=("Elira",))
    turn(activity, "Me llamo Marta", "Entendido, Marta.", ("Tú eres Marta y yo soy Luna.",), forbidden=("Elira",))
    turn(activity, "Sabes mi nombre", "Me dijiste que te llamas Marta.", ("Yo soy Luna.",),
         forbidden=("Elira",))
    final = read_history()
    if len(final) != len(accepted_history) + 3 or final[:-3] != accepted_history:
        raise AssertionError("Confirmed profile changed previous chat or did not record its three turns")
    require_no_model_copy()
    guest()
    offline()
    print("LUNA_CONFIRMED_PROFILE_NOT_INFERRED_FROM_FICTION_PASS", flush=True)
    if not model_passed:
        raise AssertionError("Model did not retain the requested synthetic name, color and context")
    print("LUNA_CASH_FLOW_BUNDLED_CHAT_PROFILE_SAME_APK_PASS", flush=True)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
