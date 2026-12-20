#!/usr/bin/env python3
"""Exercise the explicit comparator through the stock UI on a disposable Android 15 emulator."""
import pathlib
import re
import sys
import time

from core_rehearsal import (APP, adb, installed_activity, offline, qa_root, read_history,
                            require_no_model_copy, restart, send)


def guest():
    if (adb("shell", "getprop", "ro.kernel.qemu").strip() != "1"
            or adb("shell", "getprop", "ro.build.version.sdk").strip() != "35"):
        raise RuntimeError("Expected disposable Android 15 emulator")
    names = re.findall(r"^\d+:\s+([^@:\s]+)(?:@[^:\s]+)?:", qa_root("ip -o link show up"), re.M)
    if names != ["lo"]:
        raise RuntimeError("Expected only the guest loopback interface")


def turn(activity, request, must_prefix, must_contain, *, forbidden=()):
    guest()
    previous = read_history()
    started = send(request)
    deadline = started + 30
    while time.monotonic() < deadline:
        now = read_history()
        if now != previous:
            if len(now) != len(previous) + 1 or now[:-1] != previous or now[-1][2] != request:
                raise AssertionError("Expected exactly one new row after one send")
            reply = now[-1][3]
            if (not reply.startswith(must_prefix) or any(t not in reply for t in must_contain)
                    or any(t in reply for t in forbidden)):
                raise AssertionError(f"Unverified synthetic decision: {reply!r}")
            break
        time.sleep(1)
    else:
        raise AssertionError("No complete response persisted from the one submission")
    restart(activity)
    if read_history() != now:
        raise AssertionError("Response or preexisting turns changed on reopen")
    require_no_model_copy()


def main(apk, *, cash_flow=False):
    guest()
    offline()
    if f"package:{APP}" in adb("shell", "pm", "list", "packages", APP):
        raise AssertionError("Refusing to overwrite an installed package")
    adb("install", str(apk), timeout=180)
    activity = installed_activity()
    restart(activity)
    if read_history():
        raise AssertionError("Need a clean synthetic chat")

    explicit = ("/comparar valor: 500 centimos, 40 min, sin interrupcion; "
                "X: 235 centimos, 30 min, no interrumpe, valor 2; "
                "Y: 500 centimos, 35 min, no interrumpe, valor 4; "
                "Z: 501 centimos, 20 min, no interrumpe, valor 9")
    turn(activity, explicit, "Elijo Y:",
         ("265 céntimos más frente a X", "5 min más frente a X",
          "Z: coste por encima del límite."))
    turn(activity, explicit.replace("Y: 500", "Y: 501"), "Elijo X:",
         ("Y: coste por encima del límite.", "Z: coste por encima del límite."))
    turn(activity, explicit.replace("Y: 500", "Y: ?"), "Elijo X:", ("Y: coste sin indicar.",))
    turn(activity, explicit.replace("500 centimos", "5 euros"), "No pude comparar", ("céntimos",))
    wording = ("Compara estas opciones. Presupuesto maximo de 5 euros y 40 minutos, "
               "sin interrupciones. Elige la de mayor valor: "
               "X cuesta 2,35 euros, tarda 30 minutos, no interrumpe y tiene valor 2; "
               "Y cuesta 5 euros, tarda 35 minutos, no interrumpe y tiene valor 4; "
               "Z cuesta 5.01 euros, tarda 20 minutos, no interrumpe y tiene valor 9.")
    turn(activity, wording, "Elijo Y:", ("265 céntimos más frente a X", "5 min más frente a X"))
    turn(activity, wording.replace("Y cuesta 5 euros", "Y cuesta 1.200 euros"),
         "No pude comparar con precisión", ("presupuesto en euros",))
    if cash_flow:
        ledger = ("/saldo limite: 1500 centimos; base: -10000,+11000,-11000 centimos; "
                  "A: +9000 centimos, comision 600 centimos, 0 dias; "
                  "B: +10100 centimos, comision 1200 centimos, 3 dias")
        turn(activity, ledger, "Movimientos comunes:",
             ("A: pérdida de 16,00 € (supera el límite)",
              "B: pérdida de 11,00 € (dentro del límite)", "Elijo B", "esperar 3 días más que A"))
        turn(activity, ledger.replace("1200 centimos", "? centimos"), "Movimientos comunes:",
             ("la comisión es como máximo 16,00 €", "No hay una elección definitiva"),
             forbidden=("Elijo",))
        turn(activity, ledger.replace("1200 centimos", "1601 centimos"), "Movimientos comunes:",
             ("B: pérdida de 15,01 € (supera el límite)", "Ninguna opción cumple"),
             forbidden=("Elijo",))
        print("LUNA_EXACT_CASH_FLOW_ONE_SEND_PERSISTED_PASS", flush=True)
    # A plain existing tool must still work without preparing a model.
    turn(activity, "calcula 6+7", "= 13", ())
    guest()
    offline()
    print("LUNA_EXPLICIT_COMPARISON_UI_ONE_SEND_PERSISTED_PASS", flush=True)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]).resolve(strict=True), cash_flow=True)
