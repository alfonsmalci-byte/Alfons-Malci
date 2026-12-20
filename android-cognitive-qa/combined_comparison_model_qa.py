#!/usr/bin/env python3
"""Verify tool, local model, and confirmed profile separation on disposable Android."""
import pathlib
import re
import sys

from core_rehearsal import (APP, FIRST, SECOND, adb, infer, installed_activity, need,
                            offline, read_history, require_no_model_copy, restart, semantic, words)
from explicit_comparison_rehearsal import guest, main as comparison, turn


TRACE = re.compile(r"(?:empty=1|guard=1 context=(?:true|false) repeat=(?:true|false) "
                   r"loop=(?:true|false) copy=(?:true|false) generic=(?:true|false) "
                   r"recent=\d+ retained=\d+ chars=\d+|"
                   r"native=1 name=[01] color=[01] object=[01] setting=[01] input_tokens=\d+)")


def trace_since(previous, phase):
    lines = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S").splitlines()
    events = [line.strip() for line in lines if TRACE.fullmatch(line.strip())]
    if len(events) < previous:
        raise AssertionError("QA retry trace rotated unexpectedly")
    new = events[previous:]
    print(f"luna_qa_retry_phase={phase} events={new!r}", flush=True)
    if phase != "baseline" and not any(line.startswith("native=1 ") for line in new):
        raise AssertionError("No native prompt trace for the synthetic inference")
    return len(events)


def main(apk):
    comparison(apk, cash_flow=True)
    guest()
    activity = installed_activity()
    previous = read_history()
    if len(previous) != 10:
        raise AssertionError("Expected ten tool/control turns, including three cash-flow cases")
    need(("Modelo incluido · sin Internet",), {APP}, prefix=True, timeout=30)
    seen = trace_since(0, "baseline")
    first = infer(FIRST, 190, diagnose=True)
    seen = trace_since(seen, "first")
    if len(first) != len(previous) + 1 or first[:-1] != previous:
        raise AssertionError("First neural answer changed deterministic tool history")
    restart(activity)
    if read_history() != first:
        raise AssertionError("First neural turn did not survive reopen")
    second = infer(SECOND, 190, diagnose=True)
    trace_since(seen, "followup")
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
    # The model's story character is not an explicit declaration by the owner.
    turn(activity, "Ok sabes como me llamo yo", "Todavía no tengo tu nombre guardado.", (),
         forbidden=("Elira",))
    turn(activity, "Me llamo Marta", "Entendido, Marta.", ("Tú eres Marta y yo soy Luna.",), forbidden=("Elira",))
    turn(activity, "Sabes mi nombre", "Me dijiste que te llamas Marta.", ("Yo soy Luna.",),
         forbidden=("Elira",))
    final = read_history()
    if len(final) != 15 or final[:len(second)] != second:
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
