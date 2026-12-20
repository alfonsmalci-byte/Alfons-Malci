#!/usr/bin/env python3
"""Verify the bundled local model still works after comparison turns, on disposable Android."""
import pathlib
import sys

from core_rehearsal import (APP, FIRST, SECOND, infer, installed_activity, need,
                            offline, read_history, require_no_model_copy, restart, semantic)
from explicit_comparison_rehearsal import guest, main as comparison


def main(apk):
    comparison(apk)
    guest()
    activity = installed_activity()
    previous = read_history()
    if len(previous) != 7:
        raise AssertionError("Expected the seven completed comparison/control turns")
    need(("Modelo incluido · sin Internet",), {APP}, prefix=True, timeout=30)
    first = infer(FIRST, 190, diagnose=True)
    if len(first) != len(previous) + 1 or first[:-1] != previous:
        raise AssertionError("First neural answer changed deterministic tool history")
    restart(activity)
    if read_history() != first:
        raise AssertionError("First neural turn did not survive reopen")
    second = infer(SECOND, 190, diagnose=True)
    if len(second) != len(first) + 1 or second[:-1] != first:
        raise AssertionError("Second neural answer changed earlier turns")
    verdict = semantic(second[-2:])
    if not all(verdict.values()):
        print(f"luna_chat_semantic={verdict!r}", flush=True)
        raise AssertionError("Model did not retain the requested synthetic name, color and context")
    restart(activity)
    if read_history() != second:
        raise AssertionError("Combined history did not survive reopen")
    require_no_model_copy()
    guest()
    offline()
    print("LUNA_COMPARISON_AND_BUNDLED_MODEL_SAME_CHAT_PASS", flush=True)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True))
