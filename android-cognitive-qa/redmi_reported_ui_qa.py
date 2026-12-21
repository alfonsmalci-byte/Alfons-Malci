#!/usr/bin/env python3
"""The exact Unicode cases and confirmed profile in the unmodified chat UI."""
import argparse
import time

from core_rehearsal import (APP, adb, click, edit, installed_activity, label,
                            offline, read_history, require_no_model_copy, restart)
from explicit_comparison_rehearsal import guest, turn


def trace_count():
    lines = adb("logcat", "-d", "-v", "raw", "-s", "LunaQaRetry:I", "*:S").splitlines()
    return sum(line.strip().startswith("native=1 ") for line in lines)


def fixed_input(activity, fixture, prompt, verify_reply):
    guest()
    previous = read_history()
    if label(edit()).strip() not in ("", "Escribe a Luna"):
        raise AssertionError("Previous draft unexpectedly nonempty")
    answer = adb("shell", "am", "instrument", "-w", "-e", "fixture", fixture,
                 "org.luna.qainput/.ComposeProbe", timeout=20)
    if "LUNA_FIXED_UNICODE_INPUT_OK" not in answer or label(edit()) != prompt:
        raise AssertionError("Exact fixed Unicode input did not reach the native composer")
    native = trace_count()
    started = time.monotonic()
    click(("Enviar",), {APP})
    while time.monotonic() - started < 20:
        now = read_history()
        if now != previous:
            if len(now) != len(previous) + 1 or now[:-1] != previous or now[-1][2] != prompt:
                raise AssertionError("Wrong saved request or changed previous chat")
            if not verify_reply(now[-1][3]):
                raise AssertionError("Incorrect response in the fixed tool/profile fixture: " + fixture)
            if trace_count() != native:
                raise AssertionError("Deterministic tool or profile unexpectedly used native inference")
            elapsed = time.monotonic() - started
            break
        time.sleep(0.35)
    else:
        raise AssertionError("Fixed fixture did not persist a reply: " + fixture)
    restart(activity)
    if read_history() != now:
        raise AssertionError("Unicode response or previous chat changed on reopen")
    print(f"LUNA_FIXED_ANDROID_UI_PASS fixture={fixture} observed_seconds={elapsed:.2f}", flush=True)


def luna_self_reply(s):
    return s.strip() == "Soy Luna, tu asistente de IA local en Android."


def owner_reply(s):
    return s.strip() == "Me dijiste que te llamas Irene. Yo soy Luna."


def profile_overview_reply(s):
    return s.strip() == ("Tengo guardado que te llamas Irene. Para consultar otros datos que hayas "
                         "confirmado, abre Opciones → Datos privados confirmados.")


def profile_overview_without_name(s):
    return s.strip() == ("Todavía no tengo tu nombre guardado. Para consultar otros datos que hayas "
                         "confirmado, abre Opciones → Datos privados confirmados.")


def main(check_profile_overview=False):
    # Keep relationship assertions independent of capitalization accidents in the fixture.
    assert luna_self_reply("Soy Luna, tu asistente de IA local en Android.")
    assert not luna_self_reply("Soy Irene, tu asistente de IA local en Android.")
    assert owner_reply("Me dijiste que te llamas Irene. Yo soy Luna.")
    assert not owner_reply("Me dijiste que te llamas Luna. Yo soy Irene.")
    guest()
    offline()
    activity = installed_activity()
    restart(activity)
    fixed_input(activity, "precedence", "17+35×2", lambda s: s.strip() == "= 87")
    fixed_input(activity, "colloquial_precedence", "¿Quando hase: 17+35×2?",
                lambda s: s.strip() == "= 87")
    fixed_input(activity, "colloquial_division", "¿Puedes decirme quanto hase 10×4÷2?",
                lambda s: s.strip() == "= 20")
    fixed_input(activity, "root", "√9", lambda s: s.strip() == "= 3")
    fixed_input(activity, "root_decimal", "√999998000001,000062",
                lambda s: s.strip() == "≈ 999999")
    if check_profile_overview:
        fixed_input(activity, "profile_overview", "¿Qué sabes de mí?", profile_overview_without_name)
    turn(activity, "Me llamo Irene", "Entendido, Irene.", ("Tú eres Irene y yo soy Luna.",))
    fixed_input(activity, "luna", "¿Cómo te llamas?", luna_self_reply)
    fixed_input(activity, "owner", "¿Y yo cómo me llamo?", owner_reply)
    if check_profile_overview:
        fixed_input(activity, "profile_overview", "¿Qué sabes de mí?", profile_overview_reply)
        fixed_input(activity, "profile_overview_variant", "y que más sabes de my?", profile_overview_reply)
    require_no_model_copy()
    offline()
    print("LUNA_REPORTED_REGRESSIONS_ANDROID_UI_PASS", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-profile-overview", action="store_true")
    main(parser.parse_args().check_profile_overview)
