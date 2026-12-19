#!/usr/bin/env python3
"""Real offline Android UI acceptance for the next candidate, not an APK release.

A temporary Android 15 emulator in a loopback-only host namespace, a disposable
APK, and the pinned core_rehearsal.py harness are prerequisites. Nothing here
installs on a phone, resets user data, resubmits, or presses Continue.
"""
import argparse
import dataclasses
import hashlib
import pathlib
import re
import subprocess
import time
import unicodedata
import unittest

from grounded_plan_qa import Option, Scenario, decide


@dataclasses.dataclass(frozen=True)
class Case:
    key: str
    scenario: Scenario
    instruction: str


BASE = (Option("A", 0, 10, False, 2), Option("B", 0, 5, True, 3),
        Option("C", 300, 2, False, 4))
STUDY = (Option("X", 235, 30, False, 2), Option("Y", 500, 35, False, 4),
         Option("Z", 501, 20, False, 9))
CASES = (
    Case("phone-control", Scenario(BASE, 0, 15), "Compara A con la opcion gratis que interrumpe."),
    Case("phone-changed", Scenario((BASE[0], dataclasses.replace(BASE[1], interruption=False),
                                    BASE[2]), 0, 15), "Compara el tiempo con otra opcion viable."),
    Case("study", Scenario(STUDY, 500, 40), "Compara el coste o tiempo con otra opcion viable."),
)
KNOWN_RED_UNSIGNED = "e93f6e405c9b303d66210e9084ea42fe04e967e667bb34b4d867d1340f4fb041"
LABEL = re.compile(r"(?mi)^[ \t]*(?:elijo|recomiendo)\s+(?:la opcion\s+)?([a-z])\b")
TAG = re.compile(r"\b(?:consecuencia|desventaja|ventaja)\s*:")


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c))


def prompt(case):
    s = case.scenario
    options = "; ".join(
        f"{o.key}: {o.cents} centimos, {o.minutes} minutos, "
        f"{'con' if o.interruption else 'sin'} interrupcion, valor {o.benefit}"
        for o in s.options
    )
    return (f"Caso ficticio: {options}. Maximo {s.cap_cents} centimos y "
            f"{s.cap_minutes} minutos, sin interrupcion. Elige el mayor valor viable. "
            f"{case.instruction} Escribe Elijo y la letra, motivo y Consecuencia: en una "
            "respuesta breve. Usa solo estos datos.")


def mechanical_grade(case, answer):
    """These checks cannot replace semantic review of complete synthetic replies."""
    text = fold(answer)
    winners, _, tradeoffs = decide(case.scenario)
    labels = [m.group(1).upper() for m in LABEL.finditer(text)]
    tags = list(TAG.finditer(text))
    if labels != list(winners) or len(winners) != 1:
        return "wrong_or_missing_unique_choice"
    if len(tags) != 1 or len(text[tags[0].end():].split()) < 4:
        return "missing_consequence"
    if answer == prompt(case) or not text.rstrip().endswith((".", "!", "?")):
        return "echo_or_incomplete_ending"
    supplied = {case.scenario.cap_cents, case.scenario.cap_minutes}
    for o in case.scenario.options:
        supplied.update((o.cents, o.minutes, o.benefit))
    supplied.update(x[2] for x in tradeoffs)
    supplied.update(abs(a.minutes-b.minutes) for a in case.scenario.options
                    for b in case.scenario.options if a != b)
    if not {int(n) for n in re.findall(r"\d+", text)} <= supplied:
        return "number_not_from_fixture"
    return None


def require_loopback_only():
    lines = subprocess.check_output(("ip", "-o", "link", "show", "up"), text=True)
    links = re.findall(r"^\d+:\s+([^@:\s]+)(?:@[^:\s]+)?:", lines, re.M)
    if links != ["lo"]:
        raise RuntimeError("Run in a private loopback-only emulator namespace")


def live(apk, reviewed_unsigned_sha, signed_sha):
    if (not re.fullmatch(r"[a-f0-9]{64}", reviewed_unsigned_sha)
            or reviewed_unsigned_sha == KNOWN_RED_UNSIGNED):
        raise ValueError("A newly reviewed candidate is required, not the known-red 1.3.2 input")
    if not re.fullmatch(r"[a-f0-9]{64}", signed_sha):
        raise ValueError("Invalid signed artifact digest")
    with apk.open("rb") as asset:
        if hashlib.file_digest(asset, "sha256").hexdigest() != signed_sha:
            raise ValueError("The staged signed APK does not match the reviewed test artifact")
    require_loopback_only()
    from core_rehearsal import (adb, edit, installed_activity, label, offline, qa_root,
                                read_history, require_no_model_copy, restart, send)
    devices = adb("devices").splitlines()
    ready = [line.split()[0] for line in devices if line.strip().endswith("\tdevice")]
    if len(ready) != 1 or not ready[0].startswith("emulator-"):
        raise RuntimeError("Expected one disposable emulator")
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Expected Android 15 emulator")
    if "package:org.luna.autonoma" in adb("shell", "pm", "list", "packages", "org.luna.autonoma"):
        raise RuntimeError("Need a clean emulator; never overwrite a preexisting installation")
    offline(settle_seconds=8)
    def require_guest_isolated():
        up = qa_root("ip -o link show up")
        names = re.findall(r"^\d+:\s+([^@:\s]+)(?:@[^:\s]+)?:", up, re.M)
        if names != ["lo"]:
            raise RuntimeError("Guest has an active non-loopback interface")
    require_guest_isolated()
    adb("install", str(apk), timeout=180)
    activity = installed_activity()
    restart(activity)
    rows = read_history()
    if rows:
        raise RuntimeError("Test requires fresh synthetic history")
    failures = []
    for case in CASES:
        require_guest_isolated()
        request = prompt(case)
        started = send(request)
        new = rows
        while time.monotonic() - started < 180 and new == rows:
            time.sleep(2)
            new = read_history()
        if new == rows:
            retained = fold(label(edit()).strip()) == fold(request)
            raise AssertionError(f"{case.key}: no completed row; draft_retained={retained}")
        if len(new) != len(rows) + 1 or new[:-1] != rows or new[-1][2] != request:
            raise AssertionError(f"{case.key}: unexpected history after one submission")
        reply = new[-1][3]
        print(f"luna_grounded_synthetic case={case.key} elapsed_s="
              f"{time.monotonic() - started:.2f} reply={reply!r}", flush=True)
        status = mechanical_grade(case, reply)
        if status:
            failures.append((case.key, status))
        restart(activity)
        if read_history() != new:
            raise AssertionError(f"{case.key}: history did not survive reopen")
        require_no_model_copy()
        rows = new
    require_guest_isolated()
    if failures:
        raise AssertionError(f"Grounded mechanical checks failed: {failures}")
    print("LUNA_GROUNDED_MECHANICAL_PASS_SEMANTIC_REVIEW_REQUIRED")


class GradeTests(unittest.TestCase):
    def test_flip_and_numeric_guard(self):
        normal = "Elijo A porque no interrumpe. Consecuencia: tarda cinco minutos mas."
        changed = "Elijo B porque no interrumpe. Consecuencia: tarda 5 minutos menos."
        self.assertIsNone(mechanical_grade(CASES[0], normal))
        self.assertIsNone(mechanical_grade(CASES[1], changed))
        self.assertEqual(mechanical_grade(CASES[1], normal), "wrong_or_missing_unique_choice")
        self.assertEqual(mechanical_grade(CASES[1], changed.replace("5", "99")),
                         "number_not_from_fixture")

    def test_duplicate_verdict_and_missing_consequence_are_rejected(self):
        self.assertEqual(mechanical_grade(CASES[0], "Elijo A por ser viable."),
                         "missing_consequence")
        self.assertEqual(mechanical_grade(CASES[0], "Elijo A.\nElijo B.\nConsecuencia: tarda mas que B."),
                         "wrong_or_missing_unique_choice")

    def test_study_and_truncated_reply(self):
        good = "Elijo Y por su valor. Consecuencia: cuesta 265 centimos mas que X."
        self.assertIsNone(mechanical_grade(CASES[2], good))
        self.assertEqual(mechanical_grade(CASES[2], good[:-1]), "echo_or_incomplete_ending")

    def test_known_red_input_rejected_before_device_access(self):
        with self.assertRaises(ValueError):
            live(pathlib.Path("not-opened.apk"), KNOWN_RED_UNSIGNED, "0" * 64)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--apk", type=pathlib.Path)
    parser.add_argument("--reviewed-unsigned-sha")
    parser.add_argument("--signed-sha")
    args = parser.parse_args()
    if args.self_test and not any((args.apk, args.reviewed_unsigned_sha, args.signed_sha)):
        unittest.main(argv=[__file__])
    elif not args.self_test and all((args.apk, args.reviewed_unsigned_sha, args.signed_sha)):
        live(args.apk.resolve(strict=True), args.reviewed_unsigned_sha, args.signed_sha)
    else:
        parser.error("Use --self-test or provide --apk, --reviewed-unsigned-sha and --signed-sha")


if __name__ == "__main__":
    main()
